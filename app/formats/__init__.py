"""Brainrot formáty (21.12.2026): každý formát je modul app/formats/<meno>.py (+ voliteľne priečinok app/formats/<meno>/ so stránkou).

Formát musí mať:
    make(idea, out, ctx) -> dict   idea = riadok z tabuľky ideas (dict), out = cesta k mp4, ctx = {"project": dict, "voice": str, "tempo": float}
        vráti {"ok": bool, "why": [..], "title": str, "description": str, "hashtags": str, "voiceover": str}
Voliteľne:
    ideas(project, n) -> [str]     nové nápady (názvy), keď sa minú
    SEED = [str, ...]              prvé nápady bez AI

Spoločné pomôcky pre formáty sú tu: voice() hlas Kokoro, render() plátno cez Playwright, finish() zvuk (hudba, efekty, hlasitosť)."""
import base64
import importlib
import json
import mimetypes
import os
import subprocess
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).parent
_render_lock = threading.Lock()   # skladá sa vždy len jedno video naraz (Mac sa nesmie sekať)


def names():
    return sorted(p.stem for p in HERE.glob("*.py") if not p.stem.startswith("_"))


def get(name):
    if not name or name not in names():
        return None
    return importlib.import_module(f"{__name__}.{name}")


def voice(text, out_wav, voice_name="am_michael", tempo=1.3):
    """Lokálny hlas Kokoro (zadarmo), zrýchlený bez zmeny výšky (tempo). Vráti (cesta, slová s časmi)."""
    from .. import media, voices
    raw = Path(str(out_wav) + ".raw.mp3")
    voices._local_tts(text, voice_name, raw, rate=1.0, lang="en")
    words = json.loads(Path(str(raw) + ".words.json").read_text())
    media._run_ff([media.ffmpeg(), "-y", "-i", str(raw), "-af", f"atempo={tempo:.3f}", "-ar", "44100", str(out_wav)])
    words = [{"w": w["w"], "s": round(w["s"] / tempo, 3), "e": round(w["e"] / tempo, 3)} for w in words]
    Path(str(out_wav) + ".words.json").write_text(json.dumps(words, ensure_ascii=False))
    for p in (raw, Path(str(raw) + ".words.json")):
        try:
            p.unlink()
        except Exception:
            pass
    return Path(out_wav), words


def render(asset_dir, data, out, total, audio=None, fps=30, page="index.html", size=(1080, 1920)):
    """Zloží video zo stránky v asset_dir. Stránka dostane window.DATA, musí nastaviť window.READY a mať
    window.TOTAL_FRAMES (voliteľne) a window.renderFrame(i) -> JPEG data URL. Snímky idú rovno do ffmpeg."""
    from playwright.sync_api import sync_playwright
    from .. import media
    asset_dir = Path(asset_dir)
    n = int(total * fps)
    cmd = [media.ffmpeg(), "-y", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-"]
    if audio:
        cmd += ["-i", str(audio), "-map", "0:v", "-map", "1:a", "-af", "apad", "-c:a", "aac", "-b:a", "160k"]
    cmd += ["-t", f"{total:.2f}", *media.h264(20), "-pix_fmt", "yuv420p", "-r", str(fps), "-movflags", "+faststart", str(out)]
    blob = json.dumps(data, ensure_ascii=False)

    def serve(route):
        p = asset_dir / route.request.url.split("://", 1)[1].split("/", 1)[1].split("?")[0]
        if p.name == "data.json":
            return route.fulfill(body=blob, content_type="application/json")
        if not p.is_file():
            return route.fulfill(status=404, body="")
        route.fulfill(body=p.read_bytes(), content_type=mimetypes.guess_type(p.name)[0] or "application/octet-stream")

    with _render_lock, sync_playwright() as pw:
        exe = os.environ.get("SM_CHROMIUM")
        args = ["--ignore-gpu-blocklist", "--enable-webgl", "--use-angle=default"]
        b = pw.chromium.launch(executable_path=exe, args=args) if exe else pw.chromium.launch(args=args)
        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
        try:
            pg = b.new_page(viewport={"width": 400, "height": 400})
            pg.route("http://fmt.local/**", serve)
            pg.goto(f"http://fmt.local/{page}")
            pg.wait_for_function("window.READY === true", timeout=120000)
            for i in range(n):
                d = pg.evaluate(f"renderFrame({i})")
                ff.stdin.write(base64.b64decode(d.split(",", 1)[1]))
        finally:
            b.close()
            ff.stdin.close()
            ff.wait()
    if not Path(out).exists() or ff.returncode:
        raise RuntimeError("Video sa nepodarilo zložiť")
    return Path(out)


def finish(out, voice_path, cuts=None, seed=0):
    """Hudba + efekty + hlasitosť ako ostatné videá appky."""
    from .. import audio
    try:
        audio.finish(out, voice_path, cuts or [], seed, True)
    except Exception as e:
        print("brainrot zvuk:", e)
