"""Spoločné náradie pre moje formáty (guličky, piesok, would you rather): render snímok z prehliadača,
lokálny hlas Kokoro, syntéza zvuku a zlúčenie s hlasitosťou ~ −11 LUFS. Všetko zadarmo, bez AI."""
import json
import os
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

KIT = Path(__file__).with_name("_kitfiles")   # spoločné súbory (three.js, syntéza zvuku)
FPS = 30
HOST = "http://fmt.local/"


def ffmpeg():
    from .. import media
    return media.ffmpeg()


def _launch(pw, webgl=False):
    from ..anim import CANVAS_ARGS
    exe = os.environ.get("SM_CHROMIUM")
    args = [] if webgl else list(CANVAS_ARGS)
    if webgl and sys.platform.startswith("linux"):   # v cloude bez grafickej karty
        args += ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]
    return pw.chromium.launch(executable_path=exe, args=args) if exe else pw.chromium.launch(args=args)


class Page:
    """Prehliadač so stránkou formátu. Súbory z assets/ sú dostupné na http://fmt.local/<súbor>."""

    def __init__(self, fmt_dir, body_js, data, webgl=False, module=False, extra=()):
        dirs = [Path(fmt_dir), KIT]
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self.b = _launch(self._pw, webgl)
        self.pg = self.b.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        self.err = []
        self.pg.on("pageerror", lambda e: self.err.append(str(e)))

        def serve(route):
            name = route.request.url[len(HOST):].split("?")[0]
            if name == "index.html":
                return route.fulfill(body=self._html, content_type="text/html; charset=utf-8")
            for d in dirs:
                p = d / name
                if "/" not in name and p.is_file():
                    return route.fulfill(path=str(p), content_type="text/javascript; charset=utf-8" if p.suffix == ".js" else None)
            return route.fulfill(status=404, body="")
        self.pg.route(HOST + "**", serve)
        libs = "".join(f'<script src="{HOST}{x}"></script>' for x in extra)
        typ = ' type="module"' if module else ""
        self._html = (f'<!doctype html><html><head><meta charset="utf-8"></head><body style="margin:0;background:#000"><canvas id="c" width="1080" height="1920"></canvas>'
                      f"<script>window.DATA={json.dumps(data, ensure_ascii=False)};</script>{libs}"
                      f'<script{typ} src="{HOST}{body_js}"></script></body></html>')
        self.pg.goto(HOST + "index.html")
        self.pg.wait_for_function("window.READY===true", timeout=180000)

    def ev(self, js, arg=None):
        return self.pg.evaluate(js, arg)

    def film(self, n, out):
        """Natočí n snímok (window.renderFrame(i) vráti JPEG dataURL) do videa bez zvuku."""
        import base64
        p = subprocess.Popen([ffmpeg(), "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                              "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", str(out)],
                             stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        try:
            for i in range(n):
                d = self.pg.evaluate("i=>window.renderFrame(i)", i)
                p.stdin.write(base64.b64decode(d.split(",", 1)[1]))
            p.stdin.close()
            if p.wait() != 0:
                raise RuntimeError("ffmpeg: " + p.stderr.read().decode()[-300:])
        finally:
            if p.poll() is None:
                p.kill()
        if self.err:
            raise RuntimeError("Chyba na stránke: " + self.err[0][:300])

    def close(self):
        try:
            self.b.close()
        finally:
            self._pw.stop()


def say(lines, voice="am_michael", speed=1.12, tmp=None):
    """Lokálny hlas Kokoro pre zoznam viet. Vráti [(cesta k wav, dĺžka s)] alebo [] keď hlas nie je nainštalovaný."""
    from .. import voices
    if not lines or not voices.local_ready():
        return []
    tmp = Path(tmp or tempfile.mkdtemp())
    src = tmp / "vety.json"
    src.write_text(json.dumps(list(lines), ensure_ascii=False), encoding="utf-8")
    lang = "en-gb" if voice.startswith("b") else "en-us"
    subprocess.run([str(voices._local_py()), str(Path(voices.__file__).with_name("tts_local.py")), str(voices.LOCAL_DIR), voice, lang,
                    f"{speed:.2f}", str(src), str(tmp)], check=True, capture_output=True, timeout=600 + 20 * len(lines))
    out = []
    for i in range(len(lines)):
        p = tmp / f"{i}.wav"
        with wave.open(str(p)) as w:
            out.append((str(p), w.getnframes() / w.getframerate()))
    return out


def synth(spec, wav_out):
    """Hudba + efekty + hlas podľa spec (JSON) cez assets/synth.py v Pythone hlasu (má numpy)."""
    from .. import voices
    py = str(voices._local_py()) if voices._local_py().exists() else sys.executable
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(spec, f)
    try:
        r = subprocess.run([py, str(KIT / "synth.py"), f.name, str(wav_out)], capture_output=True, text=True, timeout=900)
        if r.returncode != 0:
            raise RuntimeError("Zvuk: " + (r.stderr or r.stdout)[-400:])
    finally:
        os.unlink(f.name)


def mux(video, wav, out, lufs=-11):
    """Spojí obraz a zvuk, hlasitosť presne na lufs (2 prechody loudnorm: hlasné ako top Shorts), špičky do −1 dB."""
    r = subprocess.run([ffmpeg(), "-hide_banner", "-i", str(wav), "-af", f"loudnorm=I={lufs}:TP=-1.0:LRA=11:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    af = f"loudnorm=I={lufs}:TP=-1.0:LRA=11"
    try:
        m = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
        af += (f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
               f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    except Exception:
        pass
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", str(video), "-i", str(wav), "-map", "0:v", "-map", "1:a",
                    "-af", af + ",aresample=44100", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", str(out)], check=True, capture_output=True)
