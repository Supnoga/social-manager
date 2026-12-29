"""Pomocník k Macu: 3D snímky na bezplatnej grafike Google Colab (29.12.2026).

Mac ostáva hlavný. Google sa použije, len keď Mac práve vykresľuje iné 3D video. Čo Google nestihne alebo nedá, dorobí Mac.
Ide to cez oficiálny nástroj Googlu (google-colab-cli), žiada sa len bezplatná grafika T4 a po každom videu sa hneď vráti. Nič sa nekupuje.
Účet: jeden Google účet bez našich YouTube kanálov (pravidlá Colabu automatický beh zadarmo výslovne neriešia); viac účtov Colab zakazuje.
Prihlásenie povolí Oliver raz na stránke /api/kino3d/google; prístup ostáva v Kľúčenke Macu, appka ho nevidí.
Nastavenie kino3d: {"google": true}. Predvolene vypnuté.
"""
import io
import json
import os
import re
import shutil
import subprocess
import tarfile
import threading
import time
import uuid
from pathlib import Path

from . import db

DIR = Path(__file__).parent / "stage3d"
HOME = db.DATA_DIR / "colab"
CLI = HOME / "v" / "bin" / "colab"
PART = 120          # snímok na jedno stiahnutie: keď Google skončí skôr, ostane aspoň hotová časť
REST = 2 * 3600     # po odmietnutí dať pokoj, neskúšať dookola
_busy = threading.Lock()
_log = threading.Lock()
STATE = {"last": "", "frames": 0, "until": 0.0}
LOGIN = {"proc": None, "url": "", "error": "", "ok": False}


def on():
    return bool((db.get_setting("kino3d", {}) or {}).get("google")) and CLI.exists() and (HOME / "povolene").exists()


def _python():
    """Python 3.12+ pre nástroj Googlu: systémový, alebo ten, na ktorom beží Blender (na Macu iný nemusí byť)."""
    own = (db.get_setting("kino3d", {}) or {}).get("python")
    for e in ("python3.13", "/opt/homebrew/bin/python3.13", "/usr/local/bin/python3.13", "/Library/Frameworks/Python.framework/Versions/3.13/bin/python3.13", "python3.12",
              own, db.DATA_DIR / "blender" / "bin" / "python"):
        exe = shutil.which(str(e)) if e else None
        if not exe:
            continue
        r = subprocess.run([exe, "-c", "import sys, venv, ensurepip; print(sys._base_executable if sys.version_info >= (3, 12) else '')"], capture_output=True, text=True, timeout=60)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    return None


def install():
    if CLI.exists():
        return True
    exe = _python()
    if not exe:
        return False
    subprocess.run([exe, "-m", "venv", str(HOME / "v")], check=True, timeout=300)
    subprocess.run([str(HOME / "v" / "bin" / "python"), "-m", "pip", "install", "-q", "google-colab-cli==0.8.1"], check=True, timeout=1200)
    return CLI.exists()


def _cmd(*a):
    return [str(CLI), "--config", str(HOME / "sessions.json"), *map(str, a)]


def _run(*a, timeout=300):
    """Jeden príkaz nástroja. Vstup je zavretý, takže sa nikdy nezasekne na prihlásení."""
    r = subprocess.run(_cmd(*a), capture_output=True, text=True, errors="ignore", timeout=timeout, stdin=subprocess.DEVNULL)
    if r.returncode:
        raise RuntimeError(((r.stderr or "") + (r.stdout or "")).strip()[-300:] or "neznáma chyba")
    return r.stdout


def unpack(tar, out, want):
    """Z balíka vezme len očakávané obrázky. Zapisuje cez dočasný súbor, aby polovičná snímka nevyzerala ako hotová."""
    names = {f"f{i:04d}.jpg" for i in want}
    n = 0
    with tarfile.open(fileobj=io.BytesIO(Path(tar).read_bytes())) as a:
        for m in a:
            if m.name not in names or not m.isfile() or m.size > 5_000_000:
                continue
            b = a.extractfile(m).read()
            if b[:2] != b"\xff\xd8" or b[-2:] != b"\xff\xd9" or (out / m.name).exists():
                continue
            tmp = out / (m.name + ".part")
            tmp.write_bytes(b)
            tmp.replace(out / m.name)
            n += 1
    return n


def render(d, out, n):
    """Vykreslí chýbajúce snímky filmu d/film.json do out. Vráti počet hotových; nikdy nevyhodí chybu, zvyšok dorobí Mac."""
    if not on() or time.time() < STATE["until"] or not _busy.acquire(blocking=False):
        return 0
    name, got, t0, made = "sm3d-" + uuid.uuid4().hex[:6], 0, time.time(), False
    job = HOME / f"{name}.py"
    try:
        out.mkdir(parents=True, exist_ok=True)
        todo = [i for i in range(n) if not (out / f"f{i:04d}.jpg").exists()]
        if len(todo) < PART:   # kvôli pár snímkam sa príprava neoplatí
            return 0
        _run("stop", "--all")   # čo ostalo po vypnutí appky uprostred práce (len vlastné, sú v sessions.json appky)
        made = True   # aj po vypršaní času mohla grafika vzniknúť, preto sa vždy vracia
        _run("new", "-s", name, "--gpu", "T4", timeout=400)
        job.write_text("import os; os.makedirs('/content/sm3d', exist_ok=True)", encoding="utf-8")
        _run("exec", "-s", name, "-f", job, "--timeout", 120, timeout=400)
        for f in (DIR / "stage.py", DIR / "things.json", d / "film.json"):
            _run("upload", "-s", name, f, "content/sm3d/" + f.name)
        code = (DIR / "colab_job.py").read_text(encoding="utf-8")
        for k in range(0, len(todo), PART):
            part = todo[k:k + PART]
            job.write_text(code + "\n\nmain(" + json.dumps({"todo": part, "part": k // PART}) + ")\n", encoding="utf-8")
            _run("exec", "-s", name, "-f", job, "--timeout", 900, timeout=2400)
            tar = HOME / f"{name}.tar"
            _run("download", "-s", name, f"content/sm3d/cast{k // PART}.tar", tar, timeout=900)
            got += unpack(tar, out, part)
        STATE.update(last=f"{got} snímok za {round(time.time() - t0)} s", frames=STATE["frames"] + got)
    except Exception as e:
        w = "trvalo to príliš dlho" if isinstance(e, subprocess.TimeoutExpired) else str(e)[-200:]
        STATE.update(last=f"{got} snímok, potom: {w}", frames=STATE["frames"] + got, until=time.time() + REST)
        print("cloud3d:", STATE["last"])
    finally:
        if made:
            for _ in range(3):   # požičaná grafika sa musí vrátiť
                try:
                    _run("stop", "-s", name, timeout=120)
                    break
                except Exception as e:
                    if "not found" in str(e).lower():
                        break
                    time.sleep(5)
        for f in (job, HOME / f"{name}.tar"):
            f.unlink(missing_ok=True)
        _busy.release()
    return got


# ---------- povolenie v Googli ----------
def login_start():
    """Spustí prihlásenie a vráti adresu Googlu. Kód z Googlu vloží Oliver do stránky appky, ide rovno do nástroja a nikam sa neukladá."""
    with _log:
        p = LOGIN["proc"]
        if p and p.poll() is None and LOGIN["url"]:
            return LOGIN["url"]
        if not install():
            raise RuntimeError("Chýba Python 3.13")
        LOGIN.update(url="", error="", ok=False)
        p = LOGIN["proc"] = subprocess.Popen(_cmd("sessions"), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="ignore",
                                             env=dict(os.environ, PYTHONUNBUFFERED="1"))
        threading.Timer(900, lambda: p.poll() is None and p.kill()).start()
        for line in p.stdout:
            m = re.search(r"https://accounts\.google\.com/\S+", line)
            if m:
                LOGIN["url"] = m[0]
                return m[0]
        if p.wait() == 0:   # už bolo povolené skôr
            _allowed()
            return ""
        raise RuntimeError("Prihlásenie sa nespustilo")


def _allowed():
    _run("sessions")   # overí, že prístup v Kľúčenke naozaj ostal a ďalšie príkazy sa nebudú pýtať
    LOGIN.update(ok=True, url="")
    (HOME / "povolene").write_text("1")
    db.set_setting("kino3d", dict(db.get_setting("kino3d", {}) or {}, google=True))


def login_finish(code):
    with _log:
        p = LOGIN["proc"]
        if not p or p.poll() is not None or not LOGIN["url"]:
            raise RuntimeError("Prihlásenie vypršalo, otvor stránku znova")
        code = str(code).strip()
        if not re.fullmatch(r"[\w/.\-~%]{10,600}", code):
            raise RuntimeError("Toto nevyzerá ako kód z Googlu")
        try:
            p.communicate(code + "\n", timeout=120)
        except subprocess.TimeoutExpired:
            p.kill()
        LOGIN["url"] = ""
        if p.returncode:
            raise RuntimeError("Google kód neprijal, skús to znova")
        _allowed()


def status():
    return {"on": on(), "installed": CLI.exists(), "busy": _busy.locked(), **STATE}
