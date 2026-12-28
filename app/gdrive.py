"""Hotové videá bývajú na Google Disku v plnej kvalite (Oliver 23.12.2026: „nech ich zverejňuje z disku“).

Každé hotové video sa nahrá na Google Disk bez zmenšenia, zoradené:
Social Manager / <skupina: Xplained, N2N, Dupie, Crude Crew…> / <YYYY-MM-DD alebo Zásoba> / <Dlhé|Krátke> / "NN Kanál - názov.mp4".
Keď Disk potvrdí rovnaký odtlačok súboru (md5), video sa z Macu zmaže. Pred zverejnením si ho fetch() z Disku stiahne späť
na pôvodné miesto a znova overí. V Kontrole sa prehráva priamo z Disku (stream()).
videos.removed ostáva 0, kým video nie je na YouTube: znamená „už netreba“, nie „nie je na Macu“.

Prihlásenie: Google OAuth s rozsahom drive.file (appka vidí len súbory, ktoré sama vytvorila), cez prvý Google projekt
z YouTube nastavení. Token je v nastavení gdrive_token. gdrive_done {video_id: file_id} = súbor na Disku (staršie sú zmenšené
kópie na pozretie), gdrive_full {video_id: {id, path, size, mtime, md5}} = overená plná kvalita, len tá smie nahradiť originál.
"""
import hashlib
import json
import os
import shutil
import threading
import time
import traceback
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path

from . import db
from .platforms.common import PlatformError, check, client
from .platforms import youtube

SCOPE = "https://www.googleapis.com/auth/drive.file"
API = "https://www.googleapis.com/drive/v3/files"
UPLOAD = "https://www.googleapis.com/upload/drive/v3/files"
FOLDER = "application/vnd.google-apps.folder"
ROOT_NAME = "Social Manager"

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
def _md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def _upload(path, name, parent, fid=None):
    """Nahrá súbor bez zmeny. fid = vymeniť obsah existujúceho súboru na Disku (odkaz aj miesto ostanú).
    Vráti {id, md5Checksum, size} z Disku."""
    size = Path(path).stat().st_size
    head = {"X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)}
    q = {"uploadType": "resumable", "fields": "id,md5Checksum,size"}
    with client(timeout=600) as c:
        r = None
        if fid:
            r = c.patch(f"{UPLOAD}/{fid}", params=q, json={}, headers={**_h(), **head})
            if r.status_code == 404:   # Oliver ho z Disku zmazal: nahrá sa nanovo
                r = None
        if r is None:
            r = c.post(UPLOAD, params=q, json={"name": name, "parents": [parent]}, headers={**_h(), **head})
        loc = check(r, "Google Disk nahratie").headers["Location"]
        chunk = 8 * 1024 * 1024
        with open(path, "rb") as f:
            pos = 0
            while True:
                data = f.read(chunk)
                end = pos + len(data) - 1
                r = c.put(loc, content=data, headers={"Content-Range": f"bytes {pos}-{end}/{size}" if data else f"bytes */{size}"})
                if r.status_code in (200, 201):
                    return r.json()
                if r.status_code != 308:
                    check(r, "Google Disk nahratie")
                pos = end + 1
                if not data:
                    raise PlatformError("Google Disk nahratie sa nedokončilo.")


# ---------------- video na Disku namiesto Macu ----------------
_full_lock = threading.RLock()
_fetch_lock = threading.Lock()
_cache = {"full": None}
_used = {}          # {video_id: čas} práve používané súbory (nahráva sa na sieť): z Macu zatiaľ nemazať
KEEP_USED = 2 * 3600
RESERVE = 5 * 10 ** 9   # toľko miesta na Disku nechať voľné


def _full():
    with _full_lock:
        if _cache["full"] is None:
            _cache["full"] = db.get_setting("gdrive_full", {}) or {}
        return _cache["full"]


def _record(vid, path, info, md5):
    st = os.stat(path)
    with _full_lock:
        full = dict(_full())
        full[str(vid)] = {"id": info["id"], "path": str(path), "size": st.st_size, "mtime": st.st_mtime, "md5": md5}
        db.set_setting("gdrive_full", full)
        _cache["full"] = full
        done = db.get_setting("gdrive_done", {}) or {}
        done[str(vid)] = info["id"]
        db.set_setting("gdrive_done", done)


def entry(vid, path):
    """Overená plná kópia presne tohto súboru, alebo None (video sa medzitým prerobilo, alebo je na Disku len zmenšené)."""
    e = _full().get(str(vid))
    if not e or not path or e["path"] != str(path):
        return None
    try:
        st = os.stat(path)
        return e if st.st_size == e["size"] and abs(st.st_mtime - e["mtime"]) < 2 else None
    except OSError:
        return e   # na Macu nie je, platí kópia z Disku


def mtime(path):
    """Čas vzniku videa, aj keď je súbor už len na Disku. Keď nie je nikde, vyhodí OSError."""
    try:
        return os.path.getmtime(path)
    except OSError:
        for e in _full().values():
            if e["path"] == str(path):
                return e["mtime"]
        raise


def available(v):
    """Video sa dá použiť: je na Macu alebo celé na Disku."""
    p = (v or {}).get("file_path")
    return bool(p) and (os.path.exists(p) or (connected() and entry(v["id"], p) is not None))


def fetch(v):
    """Zabezpečí súbor videa na Macu: keď je len na Disku, stiahne ho späť a overí. Vráti True, keď je pripravený."""
    p = (v or {}).get("file_path")
    if not p:
        return False
    _used[int(v["id"])] = time.time()
    if os.path.exists(p):
        return True
    with _fetch_lock:
        if os.path.exists(p):
            return True
        e = entry(v["id"], p)
        if not e or not connected():
            return False
        part = Path(p + ".part")
        try:
            part.parent.mkdir(parents=True, exist_ok=True)
            if shutil.disk_usage(part.parent).free < e["size"] + 10 ** 9:
                raise PlatformError("Na Macu nie je miesto na stiahnutie videa z Disku.")
            h = hashlib.md5()
            with client(timeout=600) as c, c.stream("GET", f"{API}/{e['id']}", params={"alt": "media"}, headers=_h()) as r:
                if r.status_code >= 400:
                    r.read()
                check(r, "Google Disk stiahnutie")
                with open(part, "wb") as f:
                    for b in r.iter_bytes(1024 * 1024):
                        h.update(b)
                        f.write(b)
            if h.hexdigest() != e["md5"]:
                raise PlatformError("Video stiahnuté z Disku nie je celé.")
            os.utime(part, (e["mtime"], e["mtime"]))
            os.replace(part, p)
            _used[int(v["id"])] = time.time()
            return True
        except Exception as ex:
            STATE["error"] = f"stiahnutie videa {v['id']}: {ex}"[:300]
            print("Google Disk:", STATE["error"])
            return False
        finally:
            part.unlink(missing_ok=True)


def ready(v):
    """Pre plánovač: True, keď je súbor na Macu. Inak spustí sťahovanie na pozadí (vždy len jedno; dlhé video môže
    na pomalom internete trvať aj 20 minút) a vráti False, aby ostatné zverejnenia nečakali."""
    p = (v or {}).get("file_path")
    if not p:
        return False
    if os.path.exists(p):
        return fetch(v)
    if not _fetch_lock.locked() and available(v):
        threading.Thread(target=fetch, args=(dict(v),), daemon=True).start()
    return False


def prefetch(hours=4):
    """Videá, ktoré majú čoskoro vyjsť a ešte nie sú na YouTube, pripraví na Mac vopred (najbližšie prvé)."""
    if not connected() or _fetch_lock.locked():
        return
    now = datetime.now()
    for v in db.q("""SELECT v.id, v.file_path FROM posts p JOIN videos v ON v.id=p.video_id WHERE p.status='queued'
                     AND COALESCE(p.stash_id,'')='' AND p.scheduled_at<=? ORDER BY p.scheduled_at LIMIT 40""",
                  ((now + timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M:%S"),)):
        if v["file_path"] and not os.path.exists(v["file_path"]) and available(v):
            ready(v)
            return


def stream(path, rng=None):
    """Prehrávanie videa, ktoré je len na Disku: (status, hlavičky, kúsky dát) alebo None."""
    row = db.one("SELECT id FROM videos WHERE file_path=?", (str(path),))
    e = entry(row["id"], path) if row and connected() else None
    if not e:
        return None
    c = client(timeout=120)
    try:
        r = c.send(c.build_request("GET", f"{API}/{e['id']}", params={"alt": "media"},
                                   headers={**_h(), **({"Range": rng} if rng else {})}), stream=True)
    except Exception:
        c.close()
        raise
    if r.status_code >= 400:
        r.close()
        c.close()
        return None

    def body():
        try:
            yield from r.iter_bytes(256 * 1024)
        finally:
            r.close()
            c.close()
    head = {k: r.headers[k] for k in ("content-length", "content-range") if k in r.headers}
    return r.status_code, {**head, "accept-ranges": "bytes"}, body()


def _intact(e):
    """Tesne pred zmazaním z Macu: súbor na Disku stále je, nie je v koši a má rovnaký odtlačok."""
    with client() as c:
        r = c.get(f"{API}/{e['id']}", params={"fields": "md5Checksum,trashed"}, headers=_h())
    return r.status_code == 200 and r.json().get("md5Checksum") == e["md5"] and not r.json().get("trashed")


def _own(path):
    """Len súbory, ktoré appka sama vyrobila (nie videá pridané z iného priečinka na Macu)."""
    try:
        return str(Path(path).resolve()).startswith(str(db.MEDIA_DIR.resolve()) + os.sep)
    except OSError:
        return False


def _busy(vid):
    if time.time() - _used.get(int(vid), 0) < KEEP_USED:
        return True
    soon = (datetime.now() + timedelta(hours=4)).strftime("%Y-%m-%d %H:%M:%S")   # vyjde o chvíľu: nesťahovať zbytočne späť
    if db.one("SELECT 1 FROM posts WHERE video_id=? AND status='queued' AND COALESCE(stash_id,'')='' AND scheduled_at<=?", (vid, soon)):
        return True
    if db.one("SELECT 1 FROM posts WHERE video_id=? AND (status='uploading' OR COALESCE(error,'') LIKE '%nahratie: prebieha%')", (vid,)):
        return True
    ids = lambda k: {int(x) for x in (db.get_setting(k, []) or [])}
    return int(vid) in ids("rerender_todo") | ids("unlogo_todo") | (ids("remap_todo") - ids("remap_done"))


def offload(vid, path):
    """Zmaže video z Macu, keď je celé na Disku. Náhľadový obrázok ostáva. Vráti True, keď sa zmazalo."""
    e = entry(vid, path)
    if not e or not os.path.exists(path) or not _own(path) or _busy(vid) or not _intact(e):
        return False
    if entry(vid, path) is None or _busy(vid):   # medzitým sa zmenilo
        return False
    os.unlink(path)
    STATE["freed_mb"] = round(STATE.get("freed_mb", 0) + e["size"] / 1e6)
    return True


def _room(size):
    """Je na Disku miesto? Keď sa to nedá zistiť, nahráva sa (Disk by aj tak odmietol)."""
    try:
        with client() as c:
            q = c.get("https://www.googleapis.com/drive/v3/about", params={"fields": "storageQuota"}, headers=_h()).json()["storageQuota"]
        STATE["free_gb"] = round((int(q["limit"]) - int(q["usage"])) / 1e9, 1) if q.get("limit") else None
        return STATE["free_gb"] is None or STATE["free_gb"] * 1e9 > size + RESERVE
    except Exception:
        return True


def _name(n, account, title):
    bad = '/\\:*?"<>|'
    t = "".join("-" if ch in bad else ch for ch in f"{n:02d} {account} - {title}")
    return t[:150].strip() + ".mp4"


def pending(limit=20):
    """Hotové videá na Macu, ktoré ešte nie sú na Disku v plnej kvalite. Najprv najbližšie termíny, potom zásoba
    (z Brainrot kanálov najprv po jednom, aby bolo hneď vidieť všetky formáty)."""
    fresh = time.time() - 600   # čerstvé video sa ešte kontroluje a plánuje, počká
    rows = db.q("""SELECT v.id, v.file_path, v.title, COALESCE(v.duration,0) dur, pr.name project, COALESCE(pr.grp,'') grp, COALESCE(i.format,'') fmt,
                          (SELECT substr(MIN(p.scheduled_at),1,10) FROM posts p WHERE p.video_id=v.id AND p.status NOT IN ('failed','cancelled')) day,
                          (SELECT a.name FROM posts p JOIN accounts a ON a.id=p.account_id WHERE p.video_id=v.id
                           ORDER BY a.platform!='youtube', p.scheduled_at LIMIT 1) account
                   FROM videos v JOIN projects pr ON pr.id=v.project_id
                   LEFT JOIN scripts s ON s.id=v.script_id LEFT JOIN ideas i ON i.id=s.idea_id
                   WHERE COALESCE(v.removed,0)=0 AND v.status IN ('ready','hold') ORDER BY day IS NULL, day, v.id""")
    out, seen, rest = [], set(), []
    for r in rows:
        p = r["file_path"]
        try:
            if not p or not (_own(p) or r["day"]) or os.path.getmtime(p) > fresh or entry(r["id"], p):
                continue
        except OSError:
            continue
        if not r["day"] and r["project"] in seen:
            rest.append(r)
        else:
            out.append(r)
            if not r["day"]:
                seen.add(r["project"])
    return (out + rest)[:limit]


def waiting(vid):
    """Pôvodné video ešte nemazať: Disk je zapnutý a plná kópia tam zatiaľ nie je."""
    if not enabled():
        return False
    v = db.one("SELECT file_path FROM videos WHERE id=?", (vid,))
    return not v or entry(vid, v["file_path"]) is None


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


def _place(r):
    """(priečinok na Disku, názov súboru)"""
    is_long = r["fmt"] == "long" or (r["dur"] or 0) > 180
    if r["day"]:
        acc = r["account"] or r["project"]
        return path_for(r["project"], r["day"], is_long), _name(_number(r["project"], r["day"], acc), acc, r["title"] or "")
    g = _folder(_folder(None, ROOT_NAME), group_of(r["project"]))
    if r["grp"] == "Brainrot":
        parent = _folder(_folder(g, r["project"]), "Zásoba")
    else:
        parent = _folder(_folder(g, "Zásoba"), "Dlhé" if is_long else "Krátke")
    return parent, _name(r["id"], r["project"], r["title"] or "")


def sync(limit=12):
    """Nahrá na Disk najviac `limit` videí a každé overené hneď zmaže z Macu. Bezpečné spustiť kedykoľvek."""
    if not enabled() or not _lock.acquire(blocking=False):
        return 0
    n = 0
    STATE["running"] = True
    try:
        # videá, ktoré na Disku už sú, ale na Mac sa vrátili kvôli zverejneniu
        for v in db.q("SELECT id, file_path FROM videos WHERE COALESCE(removed,0)=0"):
            if str(v["id"]) in _full() and v["file_path"] and os.path.exists(v["file_path"]):
                try:
                    offload(v["id"], v["file_path"])
                except Exception as e:
                    STATE["error"] = str(e)[:300]
        for r in pending(limit):
            path = r["file_path"]
            try:
                before = os.stat(path)
                if not _room(before.st_size):
                    STATE["error"] = f"Na Google Disku dochádza miesto (voľných {STATE['free_gb']} GB). Videá zatiaľ ostávajú na Macu."
                    break
                parent, name = _place(r)
                md5 = _md5(path)
                info = _upload(path, name, parent, (db.get_setting("gdrive_done", {}) or {}).get(str(r["id"])))
                after = os.stat(path)
                if (before.st_size, before.st_mtime) != (after.st_size, after.st_mtime):
                    continue   # video sa počas nahrávania prerobilo: nabudúce znova
                if info.get("md5Checksum") != md5:
                    raise PlatformError(f"Kópia videa {r['id']} na Disku nie je rovnaká, skúsi sa znova.")
                _record(r["id"], path, info, md5)
                n += 1
                STATE["uploaded"] += 1
                STATE["error"] = ""
                offload(r["id"], path)
            except Exception as e:
                STATE["error"] = str(e)[:300]
                if any(w in str(e) for w in ("accessNotConfigured", "HTTP 401", "storageQuotaExceeded")):
                    break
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
            "done": len(db.get_setting("gdrive_done", {}) or {}), "full": len(_full())}
