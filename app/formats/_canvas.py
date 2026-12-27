"""Spoločné skladanie formátov bez AI (21.12.2026): obraz aj zvuk vyrobí prehliadač (Chromium, ktorý appka už má).

Každý formát je JS súbor v app/formats/js/<meno>.js, ktorý nad spoločnou knižnicou _lib.js definuje:
  setup(DATA)   -> {frames, fps, title?, ...}  (môže aj počítať fyziku dopredu)
  frame(i)      -> nakreslí snímku i na plátno CV (1080x1920)
  sound()       -> Promise s WAV (base64), celý zvuk videa (hudba + efekty), vyrobený cez OfflineAudioContext
Python pošle snímky do ffmpeg, pridá zvuk a zjednotí hlasitosť na −11 LUFS (ako konkurencia).
Na Macu netreba nič doinštalovať: žiadny numpy, cairo ani fyzikálna knižnica.
"""
import base64
import json
import os
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).parent / "js"
LUFS = -11


def _ffmpeg():
    try:
        from .. import media
        return media.ffmpeg() or "ffmpeg"
    except Exception:
        return "ffmpeg"


def _venc():
    try:
        from .. import media
        return media.h264(19)
    except Exception:
        return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "19"]


def page_html(name, data):
    lib = (HERE / "_lib.js").read_text(encoding="utf-8")
    js = (HERE / f"{name}.js").read_text(encoding="utf-8")
    return ("<!doctype html><html><head><meta charset='utf-8'><style>html,body{margin:0;background:#000}</style></head><body>"
            "<canvas id='cv' width='1080' height='1920'></canvas><script>const DATA=" + json.dumps(data, ensure_ascii=False) + ";\n"
            + lib + "\n" + js + "\nsetTimeout(async()=>{try{window.INFO=await setup(DATA);window.READY=true}catch(e){window.FAIL=String(e&&e.message||e)}},0);</script></body></html>")


def render(name, data, out, stills=None, log=print):
    """Vyrobí video formátu `name` do `out` (.mp4). stills=[sekundy] -> namiesto videa uloží len JPG náhľady (na kontrolu).
    Vráti INFO zo setup() (názov, popis, dĺžka...)."""
    from playwright.sync_api import sync_playwright
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    from . import _render_lock   # spoločný zámok rámca: na Macu sa skladá vždy len jedno video naraz
    with _render_lock, tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        exe = os.environ.get("SM_CHROMIUM")
        args = ["--disable-accelerated-2d-canvas", "--autoplay-policy=no-user-gesture-required"]
        b = pw.chromium.launch(executable_path=exe, args=args) if exe else pw.chromium.launch(args=args)
        try:
            pg = b.new_page(viewport={"width": 540, "height": 960})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            html = Path(tmp) / "p.html"
            html.write_text(page_html(name, data), encoding="utf-8")
            pg.goto(html.as_uri())
            pg.wait_for_function("window.READY===true || !!window.FAIL", timeout=600000)
            fail = pg.evaluate("window.FAIL || ''")
            if fail:
                raise RuntimeError(name + ": " + fail[:300])
            if errs:
                raise RuntimeError("formát " + name + ": " + errs[0][:300])
            info = pg.evaluate("window.INFO")
            fps = int(info.get("fps", 30))
            n = int(info["frames"])
            grab = "(i)=>{frame(i);return CV.toDataURL('image/jpeg',0.92)}"
            if stills is not None:
                for s in stills:
                    d = pg.evaluate(grab, min(n - 1, int(s * fps)))
                    Path(f"{out.with_suffix('')}-{s}.jpg").write_bytes(base64.b64decode(d.split(",", 1)[1]))
                return info
            vid = Path(tmp) / "v.mp4"
            ff = subprocess.Popen([_ffmpeg(), "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-"]
                                  + _venc() + ["-pix_fmt", "yuv420p", str(vid)], stdin=subprocess.PIPE, start_new_session=True)
            try:
                for i in range(n):
                    d = pg.evaluate(grab, i)
                    ff.stdin.write(base64.b64decode(d.split(",", 1)[1]))
                    if log and i % 300 == 0:
                        log(f"{name}: snímka {i}/{n}")
            finally:
                ff.stdin.close()
                ff.wait()
            if ff.returncode:
                raise RuntimeError("ffmpeg nezložil video")
            wav = Path(tmp) / "a.wav"
            wav.write_bytes(base64.b64decode(pg.evaluate("sound()")))
        finally:
            b.close()
        r = subprocess.run([_ffmpeg(), "-v", "error", "-y", "-i", str(vid), "-i", str(wav), "-c:v", "copy",
                            "-af", f"acompressor=threshold=-26dB:ratio=4:attack=5:release=120:makeup=4,loudnorm=I={LUFS}:TP=-1:LRA=9",
                            "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if r.returncode:
            raise RuntimeError("ffmpeg zvuk: " + r.stderr[-300:])
    info["path"] = str(out)
    info["duration"] = round(n / fps, 2)
    return info
