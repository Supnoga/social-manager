"""Kópie videí na Google Disk na pozretie (Oliver 21.12.2026).

Každé nové video naplánované na YouTube sa nahrá na Google Disk ako menšia verzia do mobilu, zoradené:
Social Manager / <skupina: Xplained, N2N, Dupie, Crude Crew…> / <YYYY-MM-DD> / <Dlhé|Krátke> / "NN Kanál - názov.mp4".
Na Macu sa nič trvalé neukladá: dočasná zmenšená kópia sa po nahratí zmaže a pôvodné video upratovanie zmaže,
keď je bezpečne na YouTube (nightly.clean), no až po nahratí kópie na Disk.

Prihlásenie: Google OAuth s rozsahom drive.file (appka vidí len súbory, ktoré sama vytvorila), cez prvý Google projekt
z YouTube nastavení. Token je v nastavení gdrive_token, hotové videá v gdrive_done {video_id: file_id}.
"""
import json
import subprocess
import threading
import time
import traceback
import urllib.parse
from datetime import datetime
from pathlib import Path

from . import db
from .platforms.common import PlatformError, check, client
from .platforms import youtube

SCOPE = "https://www.googleapis.com/auth/drive.file"
API = "https://www.googleapis.com/drive/v3/files"
UPLOAD = "https://www.googleapis.com/upload/drive/v3/files"
FOLDER = "application/vnd.google-apps.folder"
ROOT_NAME = "Social Manager"
TMP_DIR = db.DATA_DIR / "gdrive_tmp"

STATE = {"running": False, "last": "", "uploaded": 0, "error": ""}
_lock = threading.Lock()


# ---------------- prihlásenie ----------------
def connected():
    return bool((db.get_setting("gdrive_token", {}) or {}).get("refresh_token"))


def enabled():
    return connected() and (db.get_setting("gdrive", {}) or {}).get("on", True)


def auth_url(state):
    cid, _ = youtube.creds(0)
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": cid, "redirect_uri": youtube.REDIRECT, "response_type": "code", "scope": SCOPE,
        "access_type": "offline", "prompt": "consent select_account", "state": state})


def callback(code):
    cid, sec = youtube.creds(0)
    with client() as c:
        r = check(c.post("https://oauth2.googleapis.com/token", data={
            "code": code, "client_id": cid, "client_secret": sec, "redirect_uri": youtube.REDIRECT,
            "grant_type": "authorization_code"}), "Google Disk token")
        t = r.json()
        try:
            who = c.get("https://www.googleapis.com/drive/v3/about", params={"fields": "user(emailAddress)"},
                        headers={"Authorization": f"Bearer {t['access_token']}"}).json()
            t["email"] = (who.get("user") or {}).get("emailAddress", "")
        except Exception:
            pass
    old = db.get_setting("gdrive_token", {}) or {}
    if not t.get("refresh_token"):
        t["refresh_token"] = old.get("refresh_token")
    t["expires_at"] = time.time() + t.get("expires_in", 3600) - 60
    db.set_setting("gdrive_token", t)
    db.set_setting("gdrive_folders", {})  # iný účet = iné priečinky
    return t.get("email", "")


def _token():
    t = db.get_setting("gdrive_token", {}) or {}
    if t.get("expires_at", 0) > time.time():
        return t["access_token"]
    if not t.get("refresh_token"):
        raise PlatformError("Google Disk nie je pripojený.")
    cid, sec = youtube.creds(0)
    with client() as c:
        r = c.post("https://oauth2.googleapis.com/token", data={
            "client_id": cid, "client_secret": sec, "refresh_token": t["refresh_token"], "grant_type": "refresh_token"})
    if r.status_code >= 400:
        raise PlatformError(f"Google Disk prihlásenie: HTTP {r.status_code}")
    n = r.json()
    t["access_token"] = n["access_token"]
    t["expires_at"] = time.time() + n.get("expires_in", 3600) - 60
    db.set_setting("gdrive_token", t)
    return t["access_token"]


def _h():
    return {"Authorization": f"Bearer {_token()}"}


# ---------------- priečinky ----------------
def _folder(parent, name):
    """Nájde alebo vytvorí priečinok (cache v nastavení gdrive_folders)."""
    cache = db.get_setting("gdrive_folders", {}) or {}
    key = f"{parent or 'root'}/{name}"
    if cache.get(key):
        return cache[key]
    safe = name.replace("\\", "\\\\").replace("'", "\\'")
    q = f"name='{safe}' and mimeType='{FOLDER}' and trashed=false and '{parent or 'root'}' in parents"
    with client() as c:
        r = check(c.get(API, params={"q": q, "fields": "files(id)", "spaces": "drive"}, headers=_h()), "Google Disk priečinok")
        files = r.json().get("files", [])
        if files:
            fid = files[0]["id"]
        else:
            body = {"name": name, "mimeType": FOLDER}
            if parent:
                body["parents"] = [parent]
            fid = check(c.post(API, json=body, params={"fields": "id"}, headers=_h()), "Google Disk nový priečinok").json()["id"]
    cache[key] = fid
    db.set_setting("gdrive_folders", cache)
    return fid


def group_of(project_name):
    """Skupina v ľavom menu appky: Xplained kanály spolu, inak podľa značky. Nastavenie gdrive_groups
    {"názov projektu": "skupina"} má prednosť (napr. nové formátové kanály -> „Brainrot“, Oliver 21.12.)."""
    n = (project_name or "").strip()
    low = n.lower()
    over = {k.strip().lower(): v for k, v in (db.get_setting("gdrive_groups", {}) or {}).items()}
    if low in over:
        return over[low]
    if "brainrot" in low or "brain rot" in low:
        return "Brainrot"
    try:
        if (db.one("SELECT grp FROM projects WHERE name=? LIMIT 1", (n,)) or {}).get("grp") == "Brainrot":
            return "Brainrot"
    except Exception:
        pass
    if "xplained" in low:
        return "Xplained"
    if "n2n" in low:
        return "N2N"
    if "dupie" in low:
        return "Dupie"
    if "crude" in low:
        return "Crude Crew"
    return n or "Ostatné"


def path_for(project_name, day, is_long):
    root = _folder(None, ROOT_NAME)
    g = _folder(root, group_of(project_name))
    d = _folder(g, day)
    return _folder(d, "Dlhé" if is_long else "Krátke")


# ---------------- nahrávanie ----------------
def _small(src, is_long):
    """Menšia kópia do mobilu (krátke 720p, dlhé 540p). Vráti cestu alebo ''."""
    from . import media
    ff = media.ffmpeg()
    if not ff or not Path(src).exists():
        return ""
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    out = TMP_DIR / (Path(src).stem + "_disk.mp4")
    side = 540 if is_long else 720
    try:
        subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(src),
                        "-vf", f"scale='if(gt(iw,ih),-2,{side})':'if(gt(iw,ih),{side},-2)'",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "30", "-c:a", "aac", "-b:a", "80k",
                        "-movflags", "+faststart", str(out)], check=True, timeout=3600)
        return str(out)
    except Exception as e:
        STATE["error"] = f"zmenšenie: {e}"
        out.unlink(missing_ok=True)
        return ""


def _upload(path, name, parent):
    size = Path(path).stat().st_size
    meta = {"name": name, "parents": [parent]}
    with client(timeout=600) as c:
        r = check(c.post(UPLOAD, params={"uploadType": "resumable", "fields": "id"}, json=meta,
                         headers={**_h(), "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)}),
                  "Google Disk nahratie")
        loc = r.headers["Location"]
        chunk = 8 * 1024 * 1024
        with open(path, "rb") as f:
            pos = 0
            while True:
                data = f.read(chunk)
                end = pos + len(data) - 1
                r = c.put(loc, content=data, headers={"Content-Range": f"bytes {pos}-{end}/{size}" if data else f"bytes */{size}"})
                if r.status_code in (200, 201):
                    return r.json()["id"]
                if r.status_code != 308:
                    check(r, "Google Disk nahratie")
                pos = end + 1
                if not data:
                    raise PlatformError("Google Disk nahratie sa nedokončilo.")


def _name(n, account, title):
    bad = '/\\:*?"<>|'
    t = "".join("-" if ch in bad else ch for ch in f"{n:02d} {account} - {title}")
    return t[:150].strip() + ".mp4"


def pending(limit=20):
    """Videá naplánované na YouTube (na schválenie alebo vo fronte), ktoré ešte nie sú na Disku a súbor ešte existuje."""
    done = db.get_setting("gdrive_done", {}) or {}
    rows = db.q("""SELECT v.id, v.file_path, v.title, COALESCE(v.duration,0) dur, pr.name project, a.name account,
                          substr(MIN(p.scheduled_at),1,10) day, COALESCE(i.format,'') fmt
                   FROM posts p JOIN videos v ON v.id=p.video_id JOIN accounts a ON a.id=p.account_id
                   JOIN projects pr ON pr.id=v.project_id
                   LEFT JOIN scripts s ON s.id=v.script_id LEFT JOIN ideas i ON i.id=s.idea_id
                   WHERE a.platform='youtube' AND p.status IN ('review','queued','uploading')
                     AND COALESCE(v.removed,0)=0 AND substr(p.scheduled_at,1,10)>=?
                   GROUP BY v.id ORDER BY day, v.id""", (datetime.now().strftime("%Y-%m-%d"),))
    out = [r for r in rows if str(r["id"]) not in done and r["file_path"] and Path(r["file_path"]).exists()]
    return out[:limit]


def waiting(vid):
    """Pôvodné video ešte nemazať: Disk je zapnutý a kópia tam zatiaľ nie je."""
    if not enabled():
        return False
    return str(vid) not in (db.get_setting("gdrive_done", {}) or {})


def _number(project, day, account):
    """Poradie kanála v dni (01, 02…) podľa abecedy, aby boli súbory pekne zoradené."""
    rows = db.q("""SELECT DISTINCT a.name FROM posts p JOIN videos v ON v.id=p.video_id JOIN accounts a ON a.id=p.account_id
                   WHERE a.platform='youtube' AND v.project_id=(SELECT id FROM projects WHERE name=? LIMIT 1)
                     AND substr(p.scheduled_at,1,10)=? ORDER BY a.name""", (project, day))
    names = [r["name"] for r in rows]
    if group_of(project) == "Xplained":  # všetky Xplained kanály v jednom priečinku: číslovať naprieč nimi
        rows = db.q("""SELECT DISTINCT a.name FROM posts p JOIN accounts a ON a.id=p.account_id
                       WHERE a.platform='youtube' AND substr(p.scheduled_at,1,10)=? AND a.name LIKE '%Xplained%'
                       ORDER BY a.name""", (day,))
        names = [r["name"] for r in rows]
    return names.index(account) + 1 if account in names else len(names) + 1


def pending_brainrot(limit=20):
    """Hotové Brainrot videá v zásobe (ešte nenaplánované), aby ich Oliver videl na Disku hneď:
    Social Manager / Brainrot / <kanál> / Zásoba (Oliver 21.12.: „potrebujem to všetko vidieť“)."""
    done = db.get_setting("gdrive_done", {}) or {}
    rows = db.q("""SELECT v.id, v.file_path, v.title, COALESCE(v.duration,0) dur, pr.name project
                   FROM videos v JOIN projects pr ON pr.id=v.project_id
                   WHERE pr.grp='Brainrot' AND v.status IN ('ready','hold') AND COALESCE(v.removed,0)=0
                   ORDER BY v.id""")
    out = [r for r in rows if str(r["id"]) not in done and r["file_path"] and Path(r["file_path"]).exists()]
    # najprv po jednom videu z každého kanála, aby bolo hneď vidieť všetky formáty
    seen, first, rest = set(), [], []
    for r in out:
        (rest if r["project"] in seen else first).append(r)
        seen.add(r["project"])
    return (first + rest)[:limit]


def _sync_brainrot(limit):
    n = 0
    for r in pending_brainrot(limit):
        small = _small(r["file_path"], False)
        if not small:
            continue
        try:
            root = _folder(None, ROOT_NAME)
            parent = _folder(_folder(_folder(root, "Brainrot"), r["project"]), "Zásoba")
            fid = _upload(small, _name(r["id"], r["project"], r["title"]), parent)
            done = db.get_setting("gdrive_done", {}) or {}
            done[str(r["id"])] = fid
            db.set_setting("gdrive_done", done)
            n += 1
            STATE["uploaded"] += 1
        except Exception as e:
            STATE["error"] = str(e)[:300]
            if "accessNotConfigured" in str(e) or "HTTP 401" in str(e):
                break
        finally:
            Path(small).unlink(missing_ok=True)
    return n


def sync(limit=6):
    """Nahrá na Disk najviac `limit` videí. Bezpečné spustiť kedykoľvek."""
    if not enabled() or not _lock.acquire(blocking=False):
        return 0
    n = 0
    STATE["running"] = True
    try:
        for r in pending(limit):
            is_long = r["fmt"] == "long" or (r["dur"] or 0) > 180
            small = _small(r["file_path"], is_long)
            if not small:
                continue
            try:
                parent = path_for(r["project"], r["day"], is_long)
                fid = _upload(small, _name(_number(r["project"], r["day"], r["account"]), r["account"], r["title"]), parent)
                done = db.get_setting("gdrive_done", {}) or {}
                done[str(r["id"])] = fid
                db.set_setting("gdrive_done", done)
                n += 1
                STATE["uploaded"] += 1
                STATE["error"] = ""
            except Exception as e:
                STATE["error"] = str(e)[:300]
                if "accessNotConfigured" in str(e) or "HTTP 401" in str(e):
                    break
            finally:
                Path(small).unlink(missing_ok=True)
        if n < limit:
            n += _sync_brainrot(limit - n)
    except Exception as e:
        STATE["error"] = str(e)[:300]
        traceback.print_exc()
    finally:
        STATE["running"] = False
        STATE["last"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        _lock.release()
    return n


def sync_bg():
    if enabled() and not STATE["running"]:
        threading.Thread(target=sync, daemon=True).start()


def status():
    t = db.get_setting("gdrive_token", {}) or {}
    return {"connected": connected(), "on": enabled(), "email": t.get("email", ""), **STATE,
            "done": len(db.get_setting("gdrive_done", {}) or {})}
