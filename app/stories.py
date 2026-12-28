"""Instagram stories: raz denne jedna story na účet, vyrobená z videa, ktoré na tom účte už vyšlo (bez AI).

Predvolene VYPNUTÉ, zapína sa pre každý projekt zvlášť (Účty a siete). Story je zmenšené video v ráme na rozmazanom
pozadí, hore „Nové video“, dole pozvánka na profil v jazyku účtu. Meta cez API nedovolí nálepku s odkazom
ani uloženie do výberu na profile (Highlights), to sa dá len ručne v mobile.
"""
import os
import subprocess
import threading
import traceback
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import APIRouter, Body, HTTPException
from fastapi.responses import FileResponse

from . import db, media
from .platforms import meta
from .platforms.common import check, client

router = APIRouter()
DIR = db.DATA_DIR / "stories"
MAX_LEN = 15          # sekúnd; Meta dovolí 3 až 60
FRESH_DAYS = 3        # dokedy je video „nové“
SOURCE_DAYS = 30      # z ako starých videí sa stories robia
REPEAT_DAYS = 14      # to isté video znova najskôr po toľkých dňoch
LAST_HOUR = 23        # neskôr v ten deň sa už nezverejňuje (napr. Mac bol vypnutý)
MAX_TRIES = 3

# jazyk: (nové video, pozvánka na profil)
TEXTS = {
    "sk": ("Nové video", "Celé video nájdeš na profile"), "cs": ("Nové video", "Celé video najdeš na profilu"),
    "en": ("New video", "Full video on our profile"), "de": ("Neues Video", "Ganzes Video auf unserem Profil"),
    "fr": ("Nouvelle vidéo", "Vidéo complète sur notre profil"), "es": ("Nuevo vídeo", "Vídeo completo en nuestro perfil"),
    "it": ("Nuovo video", "Video completo sul nostro profilo"), "pl": ("Nowy film", "Cały film na naszym profilu"),
    "pt": ("Novo vídeo", "Vídeo completo no nosso perfil"), "nl": ("Nieuwe video", "Hele video op ons profiel"),
    "hu": ("Új videó", "A teljes videó a profilunkon"), "ro": ("Videoclip nou", "Videoclipul complet pe profilul nostru"),
    "bg": ("Ново видео", "Цялото видео е в профила ни"), "hr": ("Novi video", "Cijeli video na našem profilu"),
    "sl": ("Nov video", "Celoten video na našem profilu"), "sr": ("Novi video", "Ceo video na našem profilu"),
    "bs": ("Novi video", "Cijeli video na našem profilu"), "mk": ("Ново видео", "Целото видео е на нашиот профил"),
    "sq": ("Video e re", "Videoja e plotë në profilin tonë"), "el": ("Νέο βίντεο", "Ολόκληρο το βίντεο στο προφίλ μας"),
    "da": ("Ny video", "Hele videoen på vores profil"), "sv": ("Ny video", "Hela videon på vår profil"),
    "no": ("Ny video", "Hele videoen på profilen vår"), "fi": ("Uusi video", "Koko video profiilissamme"),
    "is": ("Nýtt myndband", "Allt myndbandið á síðunni okkar"), "et": ("Uus video", "Kogu video meie profiilil"),
    "lv": ("Jauns video", "Pilns video mūsu profilā"), "lt": ("Naujas vaizdo įrašas", "Visas vaizdo įrašas mūsų profilyje"),
}

W, H = 1080, 1920
CARD = (190, 330, 700, 1244)   # x, y, šírka, výška: nad ním aj pod ním ostáva miesto na lišty Instagramu

_lock = threading.Lock()       # naraz sa robí len jedna story


def now():
    return datetime.now()


def _ts(d=None):
    return (d or now()).strftime("%Y-%m-%d %H:%M:%S")


# ---------------- nastavenie ----------------
def cfg(project_id):
    c = (db.get_setting("stories", {}) or {}).get(str(project_id)) or {}
    return {"on": bool(c.get("on")), "time": c.get("time") or "17:00"}


def _accounts(project_id=None):
    rows = db.q("""SELECT a.*, p.color FROM accounts a JOIN projects p ON p.id=a.project_id
                   WHERE a.platform='instagram' ORDER BY a.id""")
    return [a for a in rows if project_id is None or a["project_id"] == project_id]


# ---------------- výber videa ----------------
def pick(account_id):
    """Najnovšie video účtu, z ktorého story ešte nebola; keď také nie je, to najdlhšie nepoužité (po 14 dňoch)."""
    rows = db.q("""SELECT p.id post_id, p.external_id, p.updated_at, v.file_path, v.title,
                          (SELECT MAX(s.day) FROM stories s WHERE s.post_id=p.id AND s.account_id=p.account_id AND s.status IN ('sent','done')) used
                   FROM posts p JOIN videos v ON v.id=p.video_id
                   WHERE p.account_id=? AND p.status='done' AND p.external_id!='' AND p.updated_at>=?
                   ORDER BY p.updated_at DESC""", (account_id, _ts(now() - timedelta(days=SOURCE_DAYS))))
    for r in rows:
        if not r["used"]:
            return r
    old = (now() - timedelta(days=REPEAT_DAYS)).strftime("%Y-%m-%d")
    return min((r for r in rows if r["used"] <= old), key=lambda r: r["used"], default=None)


def _source(account, row):
    """Súbor videa: z Macu, a keď tam už nie je, stiahne sa priamo z Instagramu. Vráti (cesta, treba_zmazať)."""
    if row["file_path"] and os.path.exists(row["file_path"]):
        return row["file_path"], False
    url = meta.media_url(account, row["external_id"])
    if not url:
        raise RuntimeError("Video už nie je na Macu a Instagram ho nevrátil.")
    DIR.mkdir(exist_ok=True)
    out = DIR / f"zdroj-{account['id']}.mp4"
    with client(timeout=600) as c, c.stream("GET", url) as r:
        if r.status_code >= 400:
            r.read()
        check(r, "Stiahnutie videa z Instagramu")
        with open(out, "wb") as f:
            for b in r.iter_bytes(1024 * 1024):
                f.write(b)
    return str(out), True


# ---------------- výroba ----------------
def _fit(draw, text, size, width):
    while size > 24:
        f = media._font(size)
        if draw.textlength(text, font=f) <= width:
            return f
        size -= 2
    return media._font(size)


def _layers(lang, color, fresh, tmp):
    """Maska so zaoblenými rohmi a priehľadná vrstva s textami."""
    from PIL import Image, ImageDraw
    x, y, w, h = CARD
    big = Image.new("L", (w * 2, h * 2), 0)
    ImageDraw.Draw(big).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), 88, fill=255)
    big.resize((w, h), Image.LANCZOS).save(tmp / "mask.png")
    new, cta = TEXTS.get(lang) or TEXTS["en"]
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rgb = media._hex(color)
    dark = (rgb[0] * 299 + rgb[1] * 587 + rgb[2] * 114) / 1000 > 140
    if fresh:
        f = _fit(d, new.upper(), 44, 640)
        half = d.textlength(new.upper(), font=f) / 2 + 36
        d.rounded_rectangle((W / 2 - half, 238, W / 2 + half, 310), 36, fill=rgb + (255,))
        d.text((W / 2, 274), new.upper(), font=f, anchor="mm", fill=(0, 0, 0) if dark else (255, 255, 255))
    d.text((W / 2, y + h + 58), cta, font=_fit(d, cta, 46, 900), anchor="mm", fill=(255, 255, 255),
           stroke_width=3, stroke_fill=(0, 0, 0))
    img.save(tmp / "text.png")


def render(src, out, lang="en", color="#FF6B00", fresh=True):
    import tempfile
    dur = media.duration(src)
    if not dur:
        raise RuntimeError("Video sa nedá prečítať.")
    n = max(3.0, min(MAX_LEN, dur))
    x, y, w, h = CARD
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        _layers(lang, color, fresh, t)
        # na šírku natočené video sa do rámu oreže na stred, pozadie je to isté video rozmazané a stmavené
        graph = (f"[0:v]fps=30,split[a][b];"
                 f"[a]scale=136:240:force_original_aspect_ratio=increase,crop=136:240,boxblur=9:2,"
                 f"scale={W}:{H}:flags=bicubic,eq=brightness=-0.16,setsar=1[bg];"
                 f"[b]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,format=yuva420p[c];"
                 f"[1:v]format=gray[m];[c][m]alphamerge[card];"
                 f"[bg][card]overlay={x}:{y}:shortest=1[v1];[v1][2:v]overlay=0:0:shortest=1,"
                 f"tpad=stop_mode=clone:stop_duration=3,format=yuv420p[v]")
        cmd = [media.ffmpeg(), "-y", "-i", str(src), "-loop", "1", "-framerate", "30", "-i", str(t / "mask.png"),
               "-loop", "1", "-framerate", "30", "-i", str(t / "text.png"), "-filter_complex", graph,
               "-map", "[v]", "-map", "0:a?", "-af", f"afade=t=out:st={n - 0.6:.2f}:d=0.6", "-t", f"{n:.2f}",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-maxrate", "12M", "-bufsize", "24M",
               "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(out)]
        r = subprocess.run(cmd, capture_output=True, text=True, errors="ignore", stdin=subprocess.DEVNULL, start_new_session=True)
    if r.returncode != 0:
        out.unlink(missing_ok=True)
        raise RuntimeError("ffmpeg: " + r.stderr[-400:])
    return str(out)


def _make(account, row, out):
    src, tmp = _source(account, row)
    try:
        fresh = (row["updated_at"] or "") >= _ts(now() - timedelta(days=FRESH_DAYS))
        return render(src, out, account["lang"] or "en", account["color"], fresh)
    finally:
        if tmp:
            Path(src).unlink(missing_ok=True)


# ---------------- zverejnenie ----------------
def _due(t):
    """Účty, ktoré majú dnes ešte dostať story a ich čas už nastal."""
    if t.hour >= LAST_HOUR:
        return []
    out = []
    for a in _accounts():
        c = cfg(a["project_id"])
        if not c["on"] or t.strftime("%H:%M") < c["time"]:
            continue
        s = db.one("SELECT * FROM stories WHERE account_id=? AND day=?", (a["id"], t.strftime("%Y-%m-%d")))
        if s and (s["status"] != "retry" or s["updated_at"] > _ts(t - timedelta(minutes=15 * s["attempts"]))):
            continue
        out.append(a)
    return out


def publish(account):
    """Vyrobí a zverejní dnešnú story. Od chvíle, keď sa pošle pokyn na zverejnenie, sa už nikdy neopakuje,
    aby pri výpadku spojenia nevyšla dvakrát."""
    day = now().strftime("%Y-%m-%d")
    row = pick(account["id"])
    if not row:
        return False
    db.run("""INSERT INTO stories(account_id,post_id,day,status,attempts,updated_at) VALUES(?,?,?,'working',1,?)
              ON CONFLICT(account_id,day) DO UPDATE SET post_id=excluded.post_id, status='working',
              attempts=attempts+1, updated_at=excluded.updated_at""", (account["id"], row["post_id"], day, _ts()))
    key = (account["id"], day)
    out = DIR / f"story-{account['id']}.mp4"
    sent = False
    try:
        _make(account, row, out)
        cid = meta.story_container(account, str(out))
        if not cfg(account["project_id"])["on"] or db.get_setting("paused", False):   # medzitým vypnuté
            db.run("DELETE FROM stories WHERE account_id=? AND day=?", key)
            return False
        sent = True
        db.run("UPDATE stories SET status='sent', updated_at=? WHERE account_id=? AND day=?", (_ts(), *key))
        ext, url = meta.ig_publish(account, cid)
        db.run("UPDATE stories SET status='done', external_id=?, url=?, error='', updated_at=? WHERE account_id=? AND day=?",
               (str(ext), url or "", _ts(), *key))
        return True
    except Exception as e:
        tries = db.one("SELECT attempts FROM stories WHERE account_id=? AND day=?", key)["attempts"]
        db.run("UPDATE stories SET status=?, error=?, updated_at=? WHERE account_id=? AND day=?",
               ("failed" if sent or tries >= MAX_TRIES else "retry", str(e)[:600], _ts(), *key))
        traceback.print_exc()
        return False
    finally:
        out.unlink(missing_ok=True)


def _run():
    if not _lock.acquire(blocking=False):
        return
    try:
        # prerušené reštartom počas výroby: skúsi sa znova; „sent“ sa neopakuje
        db.run("UPDATE stories SET status='retry' WHERE status='working'")
        for a in _due(now()):
            publish(a)
    except Exception:
        traceback.print_exc()
    finally:
        _lock.release()


def tick():
    """Volá plánovač. Pracuje na pozadí, aby nezdržala zverejňovanie videí."""
    if not _lock.locked() and any((c or {}).get("on") for c in (db.get_setting("stories", {}) or {}).values()) and _due(now()):
        threading.Thread(target=_run, daemon=True).start()


# ---------------- rozhranie ----------------
@router.get("/api/stories")
def status(project_id: int):
    accs = _accounts(project_id)
    last = db.q("""SELECT s.day, s.status, s.error, s.url, a.name account, v.title FROM stories s
                   JOIN accounts a ON a.id=s.account_id LEFT JOIN posts p ON p.id=s.post_id LEFT JOIN videos v ON v.id=p.video_id
                   WHERE a.project_id=? ORDER BY s.day DESC, s.id DESC LIMIT 10""", (project_id,))
    return {**cfg(project_id), "last": last,
            "accounts": [{"id": a["id"], "name": a["name"], "ready": pick(a["id"]) is not None} for a in accs]}


@router.put("/api/stories")
def save(data: dict = Body(...)):
    pid = int(data.get("project_id") or 0)
    if not db.one("SELECT id FROM projects WHERE id=?", (pid,)):
        raise HTTPException(404, "Projekt neexistuje.")
    c = cfg(pid)
    if "on" in data:
        c["on"] = data["on"] is True
    if data.get("time"):
        try:
            t = datetime.strptime(str(data["time"]), "%H:%M")
        except ValueError:
            raise HTTPException(400, "Čas zadaj ako 17:00.")
        if t.hour >= LAST_HOUR:
            raise HTTPException(400, f"Zvoľ čas pred {LAST_HOUR}:00.")
        c["time"] = t.strftime("%H:%M")
    s = db.get_setting("stories", {}) or {}
    s[str(pid)] = c
    db.set_setting("stories", s)
    return c


@router.post("/api/stories/preview/{aid}")
def preview(aid: int):
    """Vyrobí ukážku najbližšej story. Nič nezverejní."""
    a = next((x for x in _accounts() if x["id"] == aid), None)
    row = pick(aid) if a else None
    if not row:
        raise HTTPException(400, "Na tomto účte zatiaľ nie je zverejnené video, z ktorého by sa dala story urobiť.")
    with _lock:
        try:
            _make(a, row, DIR / f"nahlad-{aid}.mp4")
        except Exception as e:
            raise HTTPException(400, str(e)[:300])
    return {"url": f"/api/stories/preview/{aid}.mp4?t={int(now().timestamp())}", "title": row["title"]}


@router.get("/api/stories/preview/{aid}.mp4")
def preview_file(aid: int):
    p = DIR / f"nahlad-{aid}.mp4"
    if not p.exists():
        raise HTTPException(404, "Ukážka ešte nie je.")
    return FileResponse(p, media_type="video/mp4")
