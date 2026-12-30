"""Social Manager - hlavný server. Spúšťa sa cez start.bat / start.command."""
import re
import sys
import json
import os
import random
import secrets
import shutil
import threading
import time
import webbrowser
from html import escape as _esc
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import Body, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import ai, anim, brainrot, brand, cloud3d, content, db, explainer, footage, gdrive, idealoop, kino, kino3d, languages, media, scheduler, nightly, story, tunnel, pronounce, updater, voices
from .platforms import linkedin, meta, tiktok, tiktok_business, youtube
from .platforms.common import PORT, PlatformError

STATIC = db.BASE_DIR / "static"
VIDEO_DIR = db.MEDIA_DIR / "videos"
VIDEO_DIR.mkdir(parents=True, exist_ok=True)
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"}

app = FastAPI(title="Social Manager")
app.mount("/static", StaticFiles(directory=STATIC), name="static")
class _States(dict):
    """Rozpracované prihlásenia (OAuth). Ukladajú sa aj do databázy, aby prežili reštart/aktualizáciu appky."""
    def _load(self):
        if not self:
            super().update(db.get_setting("oauth_states", {}) or {})

    def _save(self):
        now = time.time()
        keep = {k: v for k, v in dict(self).items() if now - (v.get("t") or now) < 3 * 86400}
        db.set_setting("oauth_states", keep)

    def __setitem__(self, k, v):
        self._load()
        super().__setitem__(k, dict(v, t=time.time()))
        self._save()

    def pop(self, k, d=None):
        self._load()
        v = super().pop(k, d)
        self._save()
        return v


_oauth_states = _States()
LOCAL_HOSTS = {"localhost", "127.0.0.1", "[::1]"}


LAST_UI = {"t": 0.0}   # kedy naposledy Oliver niečo robil v appke (klik, písanie) – aktualizácia vtedy nereštartuje


MOBILE_COOKIE = "sm_mobil"
_MOBILE_DENIED = ("<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'>"
                  "<body style='background:#000;color:#fff;font-family:sans-serif;padding:32px'>"
                  "<h2 style='color:#FF6B00'>Social Manager</h2><p>Tento telefón ešte nemá prístup. "
                  "Otvor na ňom tajný odkaz z appky (Nastavenia, časť Mobil).</p></body>")


def _mobile_key(new=False):
    """Tajný kľúč pre prístup z mobilu cez tunel (vytvorí sa sám, „nový“ odhlási všetky telefóny)."""
    k = db.get_setting("mobile_key", "") or ""
    if new or len(k) < 30:
        import secrets
        k = secrets.token_urlsafe(32)
        db.set_setting("mobile_key", k)
    return k


def _mobile_ok(request):
    import hmac
    c = request.cookies.get(MOBILE_COOKIE) or ""
    k = db.get_setting("mobile_key", "") or ""
    return bool(c) and len(k) >= 30 and hmac.compare_digest(c, k)


@app.middleware("http")
async def only_local(request: Request, call_next):
    """Ochrana: zvonka (cez tunel) je dostupné len /pub/ (tajné odkazy na videá), návrat z TikToku a overovací súbor."""
    host = (request.headers.get("host") or "").split(":")[0].lower()
    if host not in LOCAL_HOSTS or request.headers.get("cf-connecting-ip"):
        p = request.url.path
        if not (p.startswith("/pub/") or p.startswith("/oauth/ttb/callback") or (p.count("/") == 1 and p.endswith(".txt"))
                or p.startswith("/m/") or _mobile_ok(request)):
            if p == "/" or p.startswith("/static/"):
                return HTMLResponse(_MOBILE_DENIED, status_code=403)
            return JSONResponse({"error": "forbidden"}, status_code=403)
    if request.headers.get("x-user"):
        LAST_UI["t"] = time.time()
    return await call_next(request)


@app.exception_handler(RuntimeError)
@app.exception_handler(ai.AIError)
@app.exception_handler(PlatformError)
async def _err(request, exc):
    return JSONResponse({"error": str(exc)}, status_code=400)


@app.exception_handler(Exception)
async def _crash(request, exc):
    """Neočakávaná chyba: zapísať ju a vrátiť jej text, nech sa dá rýchlo nájsť príčina."""
    import traceback as _tb
    msg = f"{type(exc).__name__}: {exc}"
    try:
        log = (db.get_setting("crash_log", []) or [])[-19:]
        log.append(time.strftime("%d.%m. %H:%M ") + request.url.path + " " + msg[:300])
        db.set_setting("crash_log", log)
    except Exception:
        pass
    _tb.print_exc()
    return JSONResponse({"error": msg[:500]}, status_code=500)


@app.exception_handler(ai.NeedManual)
async def _manual(request, exc):
    return JSONResponse({"manual": True, "prompt": exc.prompt, "task": exc.purpose,
                         "params": getattr(exc, "params", {})})


@app.on_event("startup")
async def _pool():
    """Viac súbežných požiadaviek: dlhé úlohy (AI, nahrávanie, /api/job) držia vlákno aj hodinu.
    Pri predvolených 40 vláknach sa stránky potom nemali kde vybaviť a appka „zamrzla“."""
    try:
        import anyio.to_thread
        anyio.to_thread.current_default_thread_limiter().total_tokens = 200
    except Exception as e:
        print("vlákna:", e)


@app.on_event("startup")
def _start():
    db.con()
    scheduler.start()
    tunnel.start()


def _page():
    return HTMLResponse((STATIC / "index.html").read_text(encoding="utf-8"))


@app.get("/m/{key}")
def mobile_login(key: str):
    """Tajný odkaz pre telefón: raz ho otvorí, dostane prihlasovací cookie na rok."""
    import hmac
    k = db.get_setting("mobile_key", "") or ""
    if not (len(k) >= 30 and hmac.compare_digest(key, k)):
        return HTMLResponse(_MOBILE_DENIED, status_code=403)
    r = RedirectResponse("/", status_code=303)
    r.set_cookie(MOBILE_COOKIE, k, max_age=365 * 86400, httponly=True, secure=True, samesite="lax")
    return r


@app.get("/api/mobile")
def mobile_info(new: int = 0):
    base = (db.get_setting("public_base_url", "") or "").rstrip("/")
    return {"url": f"{base}/m/{_mobile_key(bool(new))}" if base else "", "tunnel": tunnel.status()}


# ---------------- OAuth návraty ----------------
@app.get("/")
def index(code: str = "", state: str = "", error: str = ""):
    if error:
        return RedirectResponse(f"/#/ucty?err={error}")
    if code and state.startswith("yt:"):
        info = _oauth_states.pop(state, None)
        try:
            if info is None:  # prihlásenie začaté pred reštartom appky: projekt podľa názvu kanála, Google projekt skúsi každý
                youtube.callback(code, None, "", None)
            else:
                youtube.callback(code, info.get("project_id"), info.get("lang", ""), info.get("client", 0))
            return RedirectResponse("/#/ucty?ok=youtube")
        except Exception as e:
            return RedirectResponse(f"/#/ucty?err={str(e)[:200]}")
    if code and state.startswith("gd:"):
        _oauth_states.pop(state, None)
        try:
            gdrive.callback(code)
            gdrive.sync_bg()
            return RedirectResponse("/#/ucty?ok=gdrive")
        except Exception as e:
            return RedirectResponse(f"/#/ucty?err={str(e)[:200]}")
    return _page()


@app.get("/oauth/tiktok/callback/")
def tiktok_cb(code: str = "", state: str = "", error: str = "", error_description: str = ""):
    if error:
        return RedirectResponse(f"/#/ucty?err=TikTok: {error_description or error}")
    info = _oauth_states.pop(state, {})
    try:
        tiktok.callback(code, state, info.get("project_id"), info.get("lang", ""))
        return RedirectResponse("/#/ucty?ok=tiktok")
    except Exception as e:
        return RedirectResponse(f"/#/ucty?err={str(e)[:200]}")


@app.get("/oauth/linkedin/callback")
def linkedin_cb(code: str = "", state: str = "", error: str = "", error_description: str = ""):
    if error:
        return RedirectResponse(f"/#/ucty?err=LinkedIn: {error_description or error}")
    info = _oauth_states.pop(state, {})
    try:
        linkedin.callback(code, info.get("project_id"), info.get("lang", ""), info.get("org", False))
        return RedirectResponse("/#/ucty?ok=linkedin")
    except Exception as e:
        return RedirectResponse(f"/#/ucty?err={str(e)[:200]}")


@app.get("/oauth/ttb/callback/")
def ttb_cb(auth_code: str = "", code: str = "", state: str = "", error: str = ""):
    if error:
        return RedirectResponse(f"/#/ucty?err=TikTok: {error}")
    info = _oauth_states.pop(state, {})
    try:
        tiktok_business.callback(auth_code or code, info.get("project_id"), info.get("lang", ""))
        return RedirectResponse("http://localhost:%d/#/ucty?ok=tiktok" % PORT)
    except Exception as e:
        return RedirectResponse(f"http://localhost:{PORT}/#/ucty?err={str(e)[:200]}")


@app.get("/pub/{vid}/{fname}")
def public_video(vid: int, fname: str):
    """Verejný (tajný) odkaz na video - odtiaľ si ho stiahne TikTok Business."""
    if Path(fname).stem != tiktok_business.video_token(vid):
        raise HTTPException(404)
    v = db.one("SELECT id, file_path FROM videos WHERE id=?", (vid,))
    if not v or not gdrive.fetch(v):
        raise HTTPException(404)
    return FileResponse(v["file_path"], media_type="video/mp4")


@app.get("/{fname}.txt")
def verify_file(fname: str):
    """Overovací súbor pre TikTok (URL prefix) - obsah vložíš v Nastaveniach."""
    vf = db.get_setting("verify_files", {}) or {}
    if fname + ".txt" in vf:
        return HTMLResponse(vf[fname + ".txt"], media_type="text/plain")
    raise HTTPException(404)


# ---------------- Dlhé úlohy na pozadí (prehliadač sa len pýta na stav, spojenie sa nepreruší) ----------------
JOBS = {}
nightly.BUSY = lambda: any(not j.get("done") for j in list(JOBS.values())) or PROD["running"] or MPROD["running"]  # Mac nezaspí počas ručnej výroby


@app.post("/api/job")
def job_start(data: dict = Body(...)):
    import threading
    import httpx
    url = data.get("url", "")
    if not url.startswith("/api/") or url.startswith("/api/job"):
        raise HTTPException(400)
    jid = secrets.token_hex(8)
    JOBS[jid] = {"done": False}

    def run():
        try:
            r = httpx.request(data.get("method", "POST"), f"http://127.0.0.1:{PORT}{url}", json=data.get("body"),
                              timeout=3600)
            try:
                body = r.json()
            except Exception:
                body = {"error": r.text[:300]}
            JOBS[jid] = {"done": True, "status": r.status_code, "body": body}
        except Exception as e:
            JOBS[jid] = {"done": True, "status": 500, "body": {"error": f"Úloha zlyhala: {e}"}}

    threading.Thread(target=run, daemon=True).start()
    if len(JOBS) > 200:
        for k in [k for k, v in JOBS.items() if v.get("done")][:100]:
            JOBS.pop(k, None)
    return {"job": jid}


@app.get("/api/ping")
def ping():
    return {"ok": True, "version": updater.version()}


@app.post("/api/quit")
def quit_app():
    """Vypne appku (beží na pozadí bez okna)."""
    import threading
    threading.Timer(0.5, lambda: os._exit(0)).start()
    return {"ok": True}


@app.get("/api/job/{jid}")
def job_state(jid: str):
    j = JOBS.get(jid)
    if not j:
        raise HTTPException(404, "Úloha sa stratila (appka sa asi reštartovala) – skús znova")
    if j["done"]:
        JOBS.pop(jid, None)
    return j


# ---------------- Všeobecné ----------------
@app.get("/api/meta")
def api_meta():
    return {
        "languages": languages.as_list(),
        "countries": languages.countries_list(),
        "ai": ai.status(),
        "models": ai.models(),
        "settings": {k: db.get_setting(k, d) for k, d in [("ai_mode", "auto"), ("paused", False),
                                                          ("tt_mode", "inbox"), ("meta_api_version", "v25.0"),
                                                          ("claude_path", ""), ("public_base_url", ""), ("ttb_draft", False),
                                                          ("ttb_ai_label", False), ("cf_tunnel_token", ""),
                                                          ("jitter_min", 10), ("verify_files", {}),
                                                          ("mt_azure_region", ""), ("mt_google", False),
                                                          ("require_approval", True), ("plan_per_day", 1),
                                                          ("auto_plan_week", False), ("radar_enabled", True),
                                                          ("radar_weekly", True), ("plan_projects", {}), ("auto_produce", {})]},
        "inbox_count": db.one("SELECT COUNT(*) n FROM ideas WHERE status='inbox'")["n"],
        "yt_key": bool(db.get_setting("yt_api_key", "")),
        "ttb_redirect": tiktok_business.redirect_uri(), "ttb_redirect_local": tiktok_business.redirect_is_local(),
        "tunnel": tunnel.status(),
        "has": {"yt_client": bool(db.get_setting("yt_client")), "tt_creds": bool(db.get_setting("tt_client_key")),
                "ttb_creds": bool(db.get_setting("ttb_app_id")),
                "li_creds": bool(db.get_setting("li_client_id")), "li_org": bool(db.get_setting("li_org_client_id"))},
        "li": {"page_langs": linkedin.page_langs(), "target": db.get_setting("li_target", True),
               "followers": db.get_setting("li_followers", 0) or 0},
        "scheduler": scheduler.state,
        "scheduler_alive": not scheduler.state.get("last_tick") or (datetime.now() - datetime.fromisoformat(
            scheduler.state["last_tick"])).total_seconds() < 3600,
        "ai_now": _ai_now(), "voice_now": _voice_now(), "update_last": db.get_setting("update_last", {}) or {},
        "yt_usage": youtube.usage(),
        "yt_loc": {"log": (db.get_setting("yt_loc_log", []) or [])[-5:], "fixed": len(db.get_setting("yt_loc_done", []) or [])},
        "ffmpeg": bool(media.ffmpeg()),
        "google_tts": voices.google_usage(),
        "mt": __import__("app.translate", fromlist=["usage"]).usage(),
        "footage": footage.status(),
        "anim": __import__("app.anim", fromlist=["status"]).status(),
        "review_count": db.one("SELECT COUNT(*) n FROM posts WHERE status='review'")["n"],
        "night": nightly.status(),
        "render": _render_status(),
    }


@app.post("/api/settings")
def api_settings(data: dict = Body(...)):
    allowed = {"guide", "detail", "precise_only", "ai_mode", "model_creative", "model_cheap", "model_premium", "render_parallel", "paused", "paused_allow", "claude_path", "meta_api_version", "tt_mode",
               "public_base_url", "ttb_draft", "ttb_ai_label", "cf_tunnel_token", "jitter_min", "ttb_redirect",
               "update_repo", "auto_update", "google_tts_key", "google_tts_budget", "update_token",
               "mt_deepl_key", "mt_azure_key", "mt_azure_region", "mt_google", "require_approval",
               "pexels_key", "pixabay_key", "cf_account", "cf_ai_token", "ai_images",
               "plan_per_day", "auto_plan_week", "radar_enabled", "radar_weekly", "li_page_langs", "li_target", "plan_projects", "auto_produce", "real_bg", "focus_projects", "kino", "kino_long", "kino_model", "kino_effort", "kino_plan_effort", "kino_storyboard", "kino_storyboard_projects", "kino_draw_model", "kino_motion", "kino_model_long", "kino_storyboard_long", "kino_draw_model_long", "kino_effort_long", "kino_review_model_long", "kino_daily", "kino_ab", "kino3d", "idea_loop", "story", "model_story", "night", "ai_effort", "auto_approve_projects", "yt_captions", "yt_project_client", "autostart", "ig_ids"}
    if "verify_name" in data and data.get("verify_name"):
        vf = db.get_setting("verify_files", {}) or {}
        vf[data["verify_name"].strip().split("/")[-1]] = data.get("verify_content", "")
        db.set_setting("verify_files", vf)
    if "cf_tunnel_token" in data:  # Cloudflare kopíruje celý príkaz, vezmeme len token eyJ…
        import re as _re
        raw = str(data["cf_tunnel_token"] or "").strip()
        m = _re.search(r"eyJ[A-Za-z0-9_\-=.+/]+", raw)
        data["cf_tunnel_token"] = m.group(0) if m else raw
        restart = data["cf_tunnel_token"] != db.get_setting("cf_tunnel_token", "")
    else:
        restart = False
    for k, v in data.items():
        if k in allowed:
            db.set_setting(k, v)
    if restart:
        tunnel.stop()
        tunnel.start()
    return {"ok": True}


@app.get("/api/dashboard")
def dashboard():
    # 21.12.2026 (Oliver): len skutočné čísla. Príspevky zmazaných kanálov (video aj účet už neexistujú) sa nerátajú,
    # „videá“ = zverejnené / naplánované / hotové a čakajú, nie všetky pokusy vrátane zadržaných a nahradených.
    c = {r["status"]: r["n"] for r in db.q(f"SELECT p.status, COUNT(*) n FROM {LIVE_POSTS} GROUP BY p.status")}
    import time as _t
    expiring = []
    for a in db.q("SELECT id, name, tokens, external_id FROM accounts WHERE platform='linkedin'"):
        exp = linkedin.expiry(a["tokens"])
        if exp and exp < _t.time() + 7 * 86400:
            expiring.append({"name": a["name"], "days": max(0, int((exp - _t.time()) / 86400)),
                             "org": (a["external_id"] or "").startswith("urn:li:organization")})
    month = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
    return {
        "projects": db.one("SELECT COUNT(*) n FROM projects")["n"],
        "videos": db.one(f"SELECT COUNT(DISTINCT p.video_id) n FROM {LIVE_POSTS} WHERE p.status='done' AND NOT {FUTURE}")["n"],
        "videos_waiting": db.one("""SELECT COUNT(*) n FROM videos v JOIN projects pr ON pr.id=v.project_id
                   WHERE v.status='ready' AND COALESCE(v.removed,0)=0
                   AND NOT EXISTS (SELECT 1 FROM posts p WHERE p.video_id=v.id AND p.status NOT IN ('failed','cancelled'))""")["n"],
        "videos_hold": db.one("SELECT COUNT(*) n FROM videos v JOIN projects pr ON pr.id=v.project_id WHERE v.status='hold' AND v.created_at>=?", (month,))["n"],
        "ideas": db.one("SELECT COUNT(*) n FROM ideas i JOIN projects pr ON pr.id=i.project_id WHERE i.status IN ('new','approved')")["n"],
        "accounts": db.one("SELECT COUNT(*) n FROM accounts")["n"],
        # scenáre z posledných 30 dní, z ktorých ešte nie je video (staršie nevyrobené scenáre výroba už nepoužije)
        "scripts": {r["f"]: r["n"] for r in db.q("""SELECT CASE WHEN i.format='long' THEN 'long' ELSE 'short' END f, COUNT(*) n
                   FROM scripts s JOIN projects pr ON pr.id=s.project_id LEFT JOIN ideas i ON i.id=s.idea_id
                   WHERE s.is_source=1 AND s.created_at>=? AND COALESCE(i.status,'') NOT IN ('rejected','snoozed')
                   AND NOT EXISTS (SELECT 1 FROM videos v WHERE v.script_id=s.id)
                   AND (s.idea_id IS NULL OR NOT EXISTS (SELECT 1 FROM scripts s2 JOIN videos v ON v.script_id=s2.id WHERE s2.idea_id=s.idea_id)) GROUP BY f""", (month,))},
        "posts": c,
        "planned": db.one(f"SELECT COUNT(*) n FROM {LIVE_POSTS} WHERE p.status IN ('queued','uploading') OR {FUTURE}")["n"],
        "public": db.one(f"SELECT COUNT(*) n FROM {LIVE_POSTS} WHERE p.status='done' AND NOT {FUTURE}")["n"],
        "upcoming": _posts(f"(p.status IN ('queued','uploading','review') OR {FUTURE})", "p.scheduled_at", 12),
        "recent": _posts(f"((p.status='done' AND NOT {FUTURE}) OR p.status='failed')", "p.scheduled_at DESC", 12),
        "reconnect": _broken_accounts(),
        "ai": ai.usage_summary(),
        "scheduler": scheduler.state,
        "expiring": expiring,
    }


# príspevky, ktorých video, účet aj projekt ešte existujú (po zmazaní kanála ostali v databáze siroty)
LIVE_POSTS = "posts p JOIN videos v ON v.id=p.video_id JOIN accounts a ON a.id=p.account_id JOIN projects pr ON pr.id=v.project_id"


# 'done' s časom v budúcnosti = video už leží na sieti s nastaveným časom zverejnenia, verejné ešte nie je
FUTURE = "(p.status='done' AND p.scheduled_at>datetime('now','localtime'))"


def _broken_accounts():
    """Účty, ktorým sieť naposledy odmietla prihlásenie (treba ich pripojiť znova)."""
    out = []
    for a in db.q("SELECT name, platform, tokens FROM accounts"):
        try:
            if json.loads(a["tokens"] or "{}").get("broken"):
                out.append({"name": a["name"], "platform": a["platform"]})
        except Exception:
            pass
    return out


def _ai_now():
    """Skutočný stav AI podľa posledného volania (nie len či je Claude nainštalovaný)."""
    r = db.one("SELECT ts, ok, note FROM ai_log WHERE cached=0 ORDER BY id DESC LIMIT 1")
    if not r or r["ok"]:
        return {"ok": True, "last": (r or {}).get("ts")}
    note = (r["note"] or "").lower()
    why = "limit" if "limit" in note else "login" if ("login" in note or "auth" in note) else "error"
    return {"ok": False, "why": why, "last": r["ts"]}


def _voice_now():
    """Koľko projektov hovorí ktorým hlasom (podľa skutočného nastavenia projektov)."""
    out = {"local": 0, "google": 0, "free": 0}
    google = bool(db.get_setting("google_tts_key", ""))
    for p in db.q("SELECT voices FROM projects"):
        v = p.get("voices") or ""
        out["local" if "local:" in v else "google" if google else "free"] += 1
    return out


def _posts(where, order, limit, args=()):
    return db.q(f"""SELECT p.*, {FUTURE} future, a.platform, a.name account_name, a.external_id acc_ext, v.title, v.original_name, v.lang, v.project_id,
                   pr.name project_name, pr.color, {db.fmt_sql('v')} fmt FROM posts p JOIN accounts a ON a.id=p.account_id
                   JOIN videos v ON v.id=p.video_id LEFT JOIN projects pr ON pr.id=v.project_id
                   WHERE {where} ORDER BY {order} LIMIT {int(limit)}""", args)


@app.get("/api/file")
def get_file(path: str, request: Request):
    p = Path(path).resolve()
    if not p.exists():  # video je na Google Disku: prehrá sa odtiaľ; inak malý náhľad, ak ešte je
        try:
            st = gdrive.stream(path, request.headers.get("range"))
        except Exception as e:
            print("prehratie z Disku:", e)
            st = None
        if st:
            return StreamingResponse(st[2], status_code=st[0], headers=st[1], media_type="video/mp4")
        v = db.one("SELECT COALESCE(preview_path,'') pv FROM videos WHERE file_path=?", (path,))
        if v and v["pv"]:
            p = Path(v["pv"]).resolve()
    allowed = [db.DATA_DIR.resolve()] + [Path(x).resolve() for x in db.get_setting("import_dirs", [])]
    if not any(str(p).startswith(str(a)) for a in allowed) or not p.exists():
        raise HTTPException(404)
    return FileResponse(p)


@app.post("/api/videos/{vid}/save-copy")
def video_save_copy(vid: int, data: dict = Body(default={})):
    """Uloží kópiu videa do priečinka Stiahnuté (Downloads), aby sa dalo ľahko poslať alebo skontrolovať."""
    import re
    v = db.one("SELECT id, file_path, title FROM videos WHERE id=?", (vid,))
    if not v or not gdrive.fetch(v):
        raise HTTPException(404)
    name = re.sub(r"[^\w.-]+", "-", str(data.get("name") or v["title"] or f"video-{vid}")).strip("-")[:80] or f"video-{vid}"
    if not name.lower().endswith(".mp4"):
        name += ".mp4"
    dest = Path.home() / "Downloads" / name
    shutil.copy2(v["file_path"], dest)
    return {"ok": True, "path": str(dest)}


def _yt_unplan(where, args=()):
    """Pred zmazaním v appke: videá, ktoré už ležia na YouTube a ešte nie sú verejné (majú tam nastavený čas
    zverejnenia), tam ostanú súkromné, aby nevyšli samy. Na YouTube sa nič nemaže. Vráti počet."""
    n = 0
    now = scheduler.now_str()
    for p in db.q(f"""SELECT p.id, p.account_id, p.status, p.scheduled_at, COALESCE(p.external_id,'') ext, COALESCE(p.stash_id,'') stash
                      FROM posts p JOIN accounts a ON a.id=p.account_id LEFT JOIN videos v ON v.id=p.video_id
                      WHERE a.platform='youtube' AND p.status='done' AND p.scheduled_at>? AND ({where})""", (now, *args)):
        yid = p["ext"] or p["stash"]
        if not yid:
            continue
        try:
            youtube.unschedule(db.one("SELECT * FROM accounts WHERE id=?", (p["account_id"],)), yid)
            n += 1
        except Exception as e:
            print("zrušenie plánu na YouTube:", yid, str(e)[:200])
    return n


# ---------- Zložiť znova vybrané videá (16.11.: oprava ikon, ktoré nesedeli k scéne) ----------
_RERENDER = {"running": False, "done": [], "errors": [], "current": None}
_rerender_lock = threading.Lock()


@app.post("/api/rerender")
def rerender(data: dict = Body(...)):
    """Zloží znova videá daných skriptov (bez AI) a nahradí súbor. Kým sa skladá, video sa nenahráva (rerender_todo).
    Video nahraté vopred a ešte neverejné: na YouTube sa mu zruší čas zverejnenia (ostane súkromné, nič sa nemaže)
    a po zložení sa nahrá nanovo. Verejné videá sa nemenia. Poradie: čo ide von najskôr, ide prvé."""
    sids = [int(x) for x in data.get("script_ids") or []]
    now = scheduler.now_str()
    todo, skipped = [], []
    for sid in sids:
        for v in db.q("SELECT * FROM videos WHERE script_id=?", (sid,)):
            ps = db.q("SELECT * FROM posts WHERE video_id=?", (v["id"],))
            if any(p["status"] == "done" and (p["scheduled_at"] or "") <= now for p in ps) or any(p["status"] == "uploading" for p in ps):
                skipped.append(v["id"])
                continue
            _yt_unplan("p.video_id=?", (v["id"],))
            db.run("""UPDATE posts SET status='queued', external_id='', url='', error='' WHERE video_id=? AND status='done'""", (v["id"],))
            db.run("UPDATE posts SET stash_id='' WHERE video_id=?", (v["id"],))
            t = min([p["scheduled_at"] or "9999" for p in ps] or ["9999"])
            todo.append((t, v["id"], sid))
    todo.sort()
    db.set_setting("rerender_todo", sorted(set(db.get_setting("rerender_todo", []) or []) | {vid for _, vid, _ in todo}))

    def run():
        with _rerender_lock:
            _RERENDER["running"] = True
            try:
                def one(item):
                    _, vid, sid = item
                    if _RERENDER.get("drain"):
                        return
                    explainer.PRIO.on = True   # 19.11. (Oliver): nové videá von čo najskôr, výmena má prednosť pred zásobou
                    _RERENDER["current"] = vid
                    try:
                        v = db.one("SELECT * FROM videos WHERE id=?", (vid,))
                        r = script_to_video(int(sid), {})
                        new = db.one("SELECT * FROM videos WHERE id=?", (r["video_id"],))
                        old = Path(v["file_path"])
                        if (new.get("status") or "") == "hold":
                            # 19.11. (Oliver): staré sa nevydá. Neprešlo kontrolou: scény dostanú silnejší obraz (1 lacné AI volanie)
                            # a video sa zloží ešte raz. Keď ani potom neprejde, termín sa pozdrží (hold), staré ostane nevydané.
                            Path(new["file_path"]).unlink(missing_ok=True)
                            db.run("DELETE FROM videos WHERE id=?", (new["id"],))
                            iid = (db.one("SELECT idea_id FROM scripts WHERE id=?", (int(sid),)) or {}).get("idea_id")
                            fixed = False
                            # 20.11.: kontrola po zložení (so skutočným hlasom) môže nájsť iné chyby ako rýchla kontrola bez hlasu.
                            # Opraví sa podľa skutočného dôvodu z hotového videa, najviac 2 pokusy.
                            why = "; ".join(((r or {}).get("qa") or {}).get("why") or [])
                            src = db.one("SELECT id FROM scripts WHERE idea_id=? AND is_source=1", (iid,)) if iid else None
                            for _try in range(2):
                                n = 0
                                if src:
                                    try:
                                        n = explainer.strengthen(src["id"], why, fresh=True)   # 23.11.: nová odpoveď AI, nie tá istá z pamäte
                                    except Exception as e:
                                        print("oprava pri výmene:", e)
                                if not n and iid and _try == 0:
                                    try:
                                        ok, w2 = _mp_precheck(iid)
                                        if not ok:
                                            ok, w2 = _mp_fix(iid, w2)
                                        n = 1 if ok else 0
                                    except Exception as e:
                                        print("oprava pri výmene:", e)
                                if not n:
                                    break
                                r = script_to_video(int(sid), {})
                                new = db.one("SELECT * FROM videos WHERE id=?", (r["video_id"],))
                                if (new.get("status") or "") != "hold":
                                    fixed = True
                                    break
                                why = "; ".join(((r or {}).get("qa") or {}).get("why") or [])
                                Path(new["file_path"]).unlink(missing_ok=True)
                                db.run("DELETE FROM videos WHERE id=?", (new["id"],))
                            if not fixed:
                                db.run("UPDATE posts SET status='hold', error=?, updated_at=? WHERE video_id=? AND status='queued'",
                                       ("Nové video neprešlo kontrolou, staré sa nevydá", scheduler.now_str(), vid))
                                _RERENDER["errors"].append([vid, "nové neprešlo kontrolou ani po oprave, pozdržané: " + why[:200]])
                                with _rr_set_lock:
                                    db.set_setting("swap_skip", sorted(set(db.get_setting("swap_skip", []) or []) | {vid}))
                                return
                        db.run("UPDATE videos SET file_path=?, size=?, duration=?, preview_path='', removed=0, qa=?, status=? WHERE id=?",
                               (new["file_path"], new["size"], new["duration"], new.get("qa") or "", new.get("status") or "ready", vid))
                        db.run("DELETE FROM videos WHERE id=?", (new["id"],))
                        if (new.get("status") or "") == "hold":   # nové video neprešlo kontrolou: nesmie ísť von
                            db.run("UPDATE posts SET status='hold', updated_at=? WHERE video_id=? AND status='queued'", (scheduler.now_str(), vid))
                        for f in (old, old.with_suffix(".jpg")):
                            if f != Path(new["file_path"]) and f.exists():
                                f.unlink(missing_ok=True)
                        with _rr_set_lock:
                            for k in ("unlogo_done", "remap_done"):
                                db.set_setting(k, (db.get_setting(k, []) or []) + [vid])
                            db.set_setting("unlogo_todo", [i for i in (db.get_setting("unlogo_todo", []) or []) if i != vid])
                        _RERENDER["done"].append(vid)
                    except Exception as e:
                        _RERENDER["errors"].append([vid, str(e)[:300]])
                        traceback.print_exc()
                    finally:
                        with _rr_set_lock:
                            db.set_setting("rerender_todo", [i for i in (db.get_setting("rerender_todo", []) or []) if i != vid])
                from concurrent.futures import ThreadPoolExecutor
                par = max(1, min(6, int(db.get_setting("rerender_parallel", 3) or 3)))
                with ThreadPoolExecutor(max_workers=par) as ex:
                    list(ex.map(one, todo))
            finally:
                _RERENDER["running"] = False
                _RERENDER["current"] = None

    threading.Thread(target=run, daemon=True).start()
    return {"started": len(todo), "videos": [vid for _, vid, _ in todo], "skipped_public": skipped}


_swap_lock = threading.Lock()
_rr_set_lock = threading.Lock()


def _swap_old_shorts():
    if not _swap_lock.acquire(blocking=False):   # beží už (slučka aj ručné spustenie naraz by robili všetko dvakrát)
        return 0
    try:
        return _swap_old_shorts_run()
    finally:
        _swap_lock.release()


def _swap_old_shorts_run():
    """18.11. (Oliver): hotové Shorts v starom štýle (~45 s, ešte nezverejnené) postupne vymeniť za nové (25-30 s).
    Denne najviac swap_per_day kusov (najbližšie dni prvé; náhrady sa nahrajú namiesto starých, denný limit 95 stačí na deň výroby). Scenár skráti lacný model,
    video sa zloží znova (rerender: staré súkromné ostane na YouTube skryté, nič sa nemaže), náhrada sa nahrá sama."""
    per_day = int(db.get_setting("swap_per_day", 600) or 0)
    if per_day <= 0 or _RERENDER.get("running") or db.get_setting("rerender_todo", []):
        return 0
    today = datetime.now().strftime("%Y-%m-%d")
    log = db.get_setting("swap_log", {}) or {}
    left = min(per_day - int(log.get(today) or 0), int(db.get_setting("swap_batch", 60) or 60))
    if left <= 0:
        return 0
    # 19.11. (Oliver): prerobiť VŠETKY staré videá do nového štýlu (krátke aj dlhé). Len tie, čo ešte nie sú na YouTube,
    # takže výmena nestojí nahratie navyše; staré nahraté si termín vymení s novým (_pull_forward). Dlhé bez AI (len nový obraz),
    # krátke skráti lacný model. Nový štýl = súbor videa po new_style_since, takže sa nič nerobí dvakrát.
    cut_ts = datetime.fromisoformat(db.get_setting("new_style_since", "2026-11-19 02:20:00")).timestamp()
    soon = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")   # aj tie, čo už čakajú na nahratie
    skip = set(db.get_setting("swap_skip", []) or [])
    rows = db.q("""SELECT s.id sid, s.idea_id, v.id vid, COALESCE(i.format,'short') fmt, v.file_path, MIN(p.scheduled_at) t FROM posts p JOIN videos v ON v.id=p.video_id
                   JOIN scripts s ON s.id=v.script_id JOIN ideas i ON i.id=s.idea_id
                   WHERE p.status IN ('queued','review') AND p.scheduled_at>=? AND COALESCE(p.stash_id,'')=''
                   AND NOT EXISTS (SELECT 1 FROM posts q WHERE q.video_id=v.id AND (q.status IN ('done','uploading') OR COALESCE(q.stash_id,'')!=''))
                   GROUP BY s.id ORDER BY t LIMIT 400""", (soon,))
    sids = []
    for r in rows:
        if len(sids) >= left:
            break
        if r["vid"] in skip or _new_style(r, cut_ts):
            continue
        try:
            if r["fmt"] == "short":
                content.shorten_short(r["idea_id"])   # už krátky scenár sa nemení (bez AI)
            sids.append(r["sid"])
        except Exception as e:
            print("výmena:", e)
    if sids:
        rerender({"script_ids": sids})
        log[today] = int(log.get(today) or 0) + len(sids)
        db.set_setting("swap_log", {k: v for k, v in log.items() if k >= (datetime.now() - timedelta(days=14)).strftime("%Y-%m-%d")})
    return len(sids)


@app.get("/api/swap-left")
def swap_left():
    """Koľko videí v starom štýle ešte čaká na výmenu (krátke / dlhé)."""
    cut_ts = datetime.fromisoformat(db.get_setting("new_style_since", "2026-11-19 02:20:00")).timestamp()
    out = {"short": 0, "long": 0, "on_youtube": 0}
    for r in db.q("""SELECT v.file_path, COALESCE(i.format,'short') fmt, MAX(CASE WHEN p.status IN ('done','uploading') OR COALESCE(p.stash_id,'')!='' THEN 1 ELSE 0 END) up
                     FROM posts p JOIN videos v ON v.id=p.video_id LEFT JOIN scripts s ON s.id=v.script_id LEFT JOIN ideas i ON i.id=s.idea_id
                     WHERE p.status IN ('queued','review','done') AND p.scheduled_at>=? GROUP BY v.id""", (scheduler.now_str(),)):
        if _new_style(r, cut_ts):
            continue
        if r["up"]:
            out["on_youtube"] += 1
        else:
            out[r["fmt"] if r["fmt"] in out else "short"] += 1
    return out


def _new_style(vid_row, cut_ts):
    try:
        return gdrive.mtime(vid_row["file_path"]) >= cut_ts
    except Exception:
        return False


_pull_lock = threading.Lock()


def _pull_forward():
    """19.11. (Oliver): videá v novom štýle majú ísť von čo najskôr. Na každom YouTube kanáli si nové video (ešte nenahraté)
    vymení termín so starším videom v starom štýle, ktoré je naplánované skôr (rovnaký typ: dlhé za dlhé, krátke za krátke).
    Staré už nahraté video sa na YouTube len preplánuje (ostane súkromné a vyjde v neskoršom termíne), nič sa nemaže
    a nenahráva navyše. Nové video sa nahrá do skoršieho termínu (rovnaké jedno nahratie, ktoré by aj tak potrebovalo)."""
    if not db.get_setting("pull_forward_on", False):   # 19.11. Oliver: nahraté staré nech dobehnú, nič sa nepreplánuje
        return 0
    if not _pull_lock.acquire(blocking=False):
        return 0
    try:
        cut = db.get_setting("new_style_since", "2026-11-19 02:20:00")
        cut_ts = datetime.fromisoformat(cut).timestamp()
        soon = (datetime.now() + timedelta(hours=6)).strftime("%Y-%m-%d %H:%M:%S")
        rows = db.q("""SELECT p.id, p.account_id, p.video_id, p.status, p.scheduled_at t, COALESCE(p.stash_id,'') stash,
                       COALESCE(p.external_id,'') ext, COALESCE(i.format,'short') fmt, v.file_path
                       FROM posts p JOIN accounts a ON a.id=p.account_id JOIN videos v ON v.id=p.video_id
                       LEFT JOIN scripts s ON s.id=v.script_id LEFT JOIN ideas i ON i.id=s.idea_id
                       WHERE a.platform='youtube' AND p.status IN ('queued','done') AND p.scheduled_at>=?
                       ORDER BY p.scheduled_at""", (soon,))
        groups = {}
        for r in rows:
            groups.setdefault((r["account_id"], r["fmt"]), []).append(r)
        n = 0
        for (acc_id, fmt), lst in groups.items():
            new = [r for r in lst if r["status"] == "queued" and not r["stash"] and _new_style(r, cut_ts)]
            old = [r for r in lst if not _new_style(r, cut_ts)]
            acc = None
            for o, nw in zip(old, new):
                if o["t"] >= nw["t"]:
                    break
                try:
                    if o["status"] == "done":
                        yid = o["ext"] or o["stash"]
                        if not yid:
                            continue
                        acc = acc or db.one("SELECT * FROM accounts WHERE id=?", (acc_id,))
                        youtube.unschedule(acc, yid)   # ostane súkromné; neskorší termín mu nastaví plánovač (publishAt)
                        db.run("UPDATE posts SET status='queued', stash_id=?, external_id='', url='', error='', scheduled_at=?, updated_at=? WHERE id=?",
                               (yid, nw["t"], scheduler.now_str(), o["id"]))
                    else:
                        db.run("UPDATE posts SET scheduled_at=?, updated_at=? WHERE id=?", (nw["t"], scheduler.now_str(), o["id"]))
                    db.run("UPDATE posts SET scheduled_at=?, updated_at=? WHERE id=?", (o["t"], scheduler.now_str(), nw["id"]))
                    n += 1
                except Exception as e:
                    print("nové video skôr:", str(e)[:200])
                    if "quota" in str(e).lower():
                        return n
        if n:
            lg = db.get_setting("pull_log", []) or []
            db.set_setting("pull_log", (lg + [[scheduler.now_str(), n]])[-50:])
        return n
    finally:
        _pull_lock.release()


@app.post("/api/pull-forward")
def pull_forward_now():
    return {"moved": _pull_forward()}


@app.post("/api/rerender/resume")
def rerender_resume_now():
    _rerender_resume()
    return {"running": bool(_RERENDER.get("running")), "todo": len(db.get_setting("rerender_todo", []) or [])}


@app.post("/api/cleanup-old")
def cleanup_old(data: dict = Body(default={})):
    """23.11. (Oliver): zmaže staré videá (súbory a záznamy v appke), scenáre ostanú.
    - projekty v data["all_pids"] (N2N): všetky videá, ktoré nie sú na YouTube
    - projekty v data["old_pids"] (Xplained): len videá v starom štýle (súbor pred new_style_since), ktoré nie sú na YouTube
    Nikdy: video s hotovým, nahrávaným alebo súkromne odloženým zverejnením, video vo fronte prerábania. dry=true len spočíta."""
    cut_ts = datetime.fromisoformat(db.get_setting("new_style_since", "2026-11-19 02:20:00")).timestamp()
    all_pids = {int(x) for x in data.get("all_pids") or []}
    old_pids = {int(x) for x in data.get("old_pids") or []}   # len tieto projekty (Xplained), iné (napr. Dupie) sa nedotknú
    busy = set(db.get_setting("rerender_todo", []) or []) | {_RERENDER.get("current")}
    rows = db.q("""SELECT v.id, v.project_id, v.file_path FROM videos v WHERE NOT EXISTS (SELECT 1 FROM posts q WHERE q.video_id=v.id
                   AND (q.status IN ('done','uploading') OR COALESCE(q.stash_id,'')!='' OR COALESCE(q.external_id,'')!=''))""")
    ids, by = [], {}
    for v in rows:
        if v["id"] in busy or (v["project_id"] not in all_pids and v["project_id"] not in old_pids):
            continue
        if v["project_id"] in all_pids or not _new_style(v, cut_ts):
            ids.append(v["id"])
            by[v["project_id"]] = by.get(v["project_id"], 0) + 1
    if not data.get("dry", True):
        for i in ids:
            v = db.one("SELECT file_path FROM videos WHERE id=?", (i,))
            if v and v["file_path"] and str(Path(v["file_path"]).resolve()).startswith(str(VIDEO_DIR.resolve())):
                Path(v["file_path"]).unlink(missing_ok=True)
                Path(v["file_path"]).with_suffix(".jpg").unlink(missing_ok=True)
            db.run("DELETE FROM posts WHERE video_id=? AND status NOT IN ('done','uploading')", (i,))
            db.run("DELETE FROM videos WHERE id=?", (i,))
    return {"count": len(ids), "by_project": by, "deleted": not data.get("dry", True)}


@app.post("/api/swap-retry")
def swap_retry():
    """Videá, ktoré po výmene neprešli kontrolou (swap_skip): skúsi ich znova, teraz s opravou obrazu."""
    skip = db.get_setting("swap_skip", []) or []
    if not skip or _RERENDER.get("running"):
        return {"retry": 0, "running": bool(_RERENDER.get("running"))}
    db.set_setting("swap_skip", [])
    q = ",".join("?" * len(skip))
    db.run(f"UPDATE posts SET status='queued', error='' WHERE status='hold' AND video_id IN ({q})", tuple(skip))
    sids = sorted({r["script_id"] for r in db.q(f"SELECT script_id FROM videos WHERE id IN ({q})", tuple(skip)) if r["script_id"]})
    # rerender: už nahraté a ešte nezverejnené staré verzie na YouTube zruší z plánu (ostanú súkromné) a nahrá nové
    return {"retry": len(skip), "started": rerender({"script_ids": sids}).get("started")}


@app.post("/api/swap-shorts")
def swap_shorts_now():
    return {"swapped": _swap_old_shorts()}


@app.get("/api/rerender")
def rerender_status():
    return dict(_RERENDER, todo=len(db.get_setting("rerender_todo", []) or []))


# ---------------- Projekty ----------------
PROJECT_FIELDS = ["name", "description", "audience", "tone", "goals", "source_lang", "color", "voice_gender", "voice_rate", "glossary", "banned", "brand_tags", "grp", "format"]


@app.get("/api/projects")
def projects():
    rows = db.q("""SELECT p.*, (SELECT COUNT(*) FROM videos v WHERE v.project_id=p.id) videos,
                   (SELECT COUNT(DISTINCT po.video_id) FROM posts po JOIN videos v ON v.id=po.video_id JOIN accounts a ON a.id=po.account_id
                    WHERE v.project_id=p.id AND po.status='done' AND po.scheduled_at<=datetime('now','localtime')) pub,
                   (SELECT COUNT(*) FROM ideas i WHERE i.project_id=p.id AND i.status NOT IN ('rejected','inbox','snoozed')) ideas,
                   (SELECT COUNT(*) FROM ideas i WHERE i.project_id=p.id AND i.status='inbox') inbox,
                   (SELECT COUNT(*) FROM posts po JOIN videos v ON v.id=po.video_id WHERE v.project_id=p.id AND po.status='review') review,
                   (SELECT COUNT(*) FROM posts po JOIN videos v ON v.id=po.video_id WHERE v.project_id=p.id AND po.status='failed') failed
                   FROM projects p ORDER BY p.id""")
    accs = {}
    for a in db.q("SELECT platform, name, external_id, project_id FROM accounts ORDER BY platform, name"):
        accs.setdefault(a["project_id"], []).append({"platform": a["platform"], "name": a["name"], "external_id": a["external_id"]})
    for r in rows:
        r["accounts"] = accs.get(r["id"], [])  # na odkazy „otvoriť kanál“ priamo z appky
        r["languages"] = json.loads(r["languages"] or "[]")
        r["strategy"] = json.loads(r["strategy"]) if r["strategy"] else None
        r["design_colors"] = json.loads(r.get("design_colors") or "[]")
        r["platforms"] = json.loads(r.get("platforms") or "[]")
        r["voices"] = json.loads(r.get("voices") or "{}")
        r["sources"] = [{"kind": x["kind"], "name": x["name"], "url": x.get("url", ""), "chars": len(x["text"])}
                        for x in json.loads(r.get("sources") or "[]")]
    return rows


@app.post("/api/projects")
def create_project(data: dict = Body(...)):
    if not data.get("name"):
        raise HTTPException(400, "Zadaj názov")
    pid = db.run("INSERT INTO projects(name) VALUES(?)", (data["name"],))
    return update_project(pid, data)


@app.put("/api/projects/{pid}")
def update_project(pid: int, data: dict = Body(...)):
    for f in PROJECT_FIELDS:
        if f in data:
            db.run(f"UPDATE projects SET {f}=? WHERE id=?", (data[f], pid))
    if "languages" in data:
        db.run("UPDATE projects SET languages=? WHERE id=?", (json.dumps(data["languages"]), pid))
    if isinstance(data.get("voices"), dict):
        db.run("UPDATE projects SET voices=? WHERE id=?", (json.dumps(data["voices"]), pid))
    if "platforms" in data:
        db.run("UPDATE projects SET platforms=? WHERE id=?", (json.dumps(data["platforms"]), pid))
    if "strategy" in data and isinstance(data["strategy"], dict):
        db.run("UPDATE projects SET strategy=?, strategy_short=? WHERE id=?",
               (json.dumps(data["strategy"], ensure_ascii=False), data["strategy"].get("summary", "")[:600], pid))
    return {"id": pid}


@app.delete("/api/projects/{pid}")
def delete_project(pid: int):
    _yt_unplan("v.project_id=?", (pid,))
    for t in ("ideas", "scripts", "videos"):
        db.run(f"DELETE FROM {t} WHERE project_id=?", (pid,))
    db.run("DELETE FROM projects WHERE id=?", (pid,))
    return {"ok": True}


@app.post("/api/projects/{pid}/design")
async def project_design(pid: int, request: Request):
    """Vloženie MD dizajnu (súbory alebo text). Appka si z neho raz urobí krátky brand guide (šetrí tokeny)."""
    import re
    ct = request.headers.get("content-type", "")
    md_parts = []
    mode = "append"
    if ct.startswith("multipart"):
        form = await request.form()
        mode = form.get("mode", "append")
        for f in form.getlist("files"):
            md_parts.append(f"# {f.filename}\n" + (await f.read()).decode("utf-8", "ignore"))
        if form.get("text"):
            md_parts.append(str(form.get("text")))
    else:
        data = await request.json()
        mode = data.get("mode", "append")
        if data.get("text"):
            md_parts.append(data["text"])
    p = db.one("SELECT design_md FROM projects WHERE id=?", (pid,))
    md = "\n\n".join(md_parts)
    if mode == "append" and p and p["design_md"]:
        md = p["design_md"] + "\n\n" + md
    colors = list(dict.fromkeys(c.upper() for c in re.findall(r"#[0-9a-fA-F]{6}\b", md)))[:5]
    if not colors:  # dizajn bez farieb: nechať farby z loga
        logo = brand.main_asset(pid, "logo")
        colors = brand.logo_colors(logo["path"]) if logo else []
    db.run("UPDATE projects SET design_md=?, design_colors=?, design_summary='' WHERE id=?",
           (md, json.dumps(colors), pid))
    if not md.strip():
        return {"ok": True}
    from starlette.concurrency import run_in_threadpool
    return await run_in_threadpool(content.run_task, "design", {"project_id": pid})


def _html_text(html):
    import re
    import html as h
    title = re.search(r"<title[^>]*>(.*?)</title>", html, re.S | re.I)
    html = re.sub(r"(?is)<(script|style|noscript|svg|nav|footer|header|form)[^>]*>.*?</\1>", " ", html)
    html = re.sub(r"(?i)<(br|p|div|li|h[1-6]|tr)[^>]*>", "\n", html)
    txt = h.unescape(re.sub(r"<[^>]+>", " ", html))
    txt = re.sub(r"[ \t\r\f\v]+", " ", txt)
    txt = "\n".join(l.strip() for l in txt.splitlines() if len(l.strip()) > 2)
    return (h.unescape(title.group(1)).strip() if title else ""), txt


def _fetch_url(url):
    import httpx
    if not url.startswith("http"):
        url = "https://" + url
    r = httpx.get(url, follow_redirects=True, timeout=30, headers={"User-Agent": "Mozilla/5.0 (Macintosh) SocialManager"})
    r.raise_for_status()
    if "pdf" in r.headers.get("content-type", ""):
        return url, _pdf_text(r.content)
    title, txt = _html_text(r.text)
    return (title or url), txt


def _pdf_text(data):
    try:
        import io
        from pypdf import PdfReader
        return "\n".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(data)).pages[:40])
    except Exception:
        return ""


@app.post("/api/projects/{pid}/sources")
async def project_sources(pid: int, request: Request):
    """Zdroje projektu: odkazy na weby, vložený text, súbory (txt, md, pdf, csv). AI z nich raz urobí výťah faktov."""
    p = db.one("SELECT sources FROM projects WHERE id=?", (pid,))
    if not p:
        raise HTTPException(404)
    items = json.loads(p["sources"] or "[]")
    from starlette.concurrency import run_in_threadpool
    errors = []
    ct = request.headers.get("content-type", "")
    if ct.startswith("multipart"):
        form = await request.form()
        for f in form.getlist("files"):
            raw = await f.read()
            txt = _pdf_text(raw) if f.filename.lower().endswith(".pdf") else raw.decode("utf-8", "ignore")
            if txt.strip():
                items.append({"kind": "file", "name": f.filename, "text": txt[:60000]})
            else:
                errors.append(f"{f.filename}: nenašiel som v ňom text")
    else:
        data = await request.json()
        if data.get("remove") is not None:
            idx = int(data["remove"])
            if 0 <= idx < len(items):
                items.pop(idx)
        for u in [x.strip() for x in (data.get("urls") or "").split() if x.strip()]:
            try:
                name, txt = await run_in_threadpool(_fetch_url, u)
                if len(txt) < 200:
                    errors.append(f"{u}: stránka nemá čitateľný text (skús text skopírovať a vložiť)")
                    continue
                items.append({"kind": "url", "name": name[:120], "url": u, "text": txt[:60000]})
            except Exception as e:
                errors.append(f"{u}: nedá sa otvoriť ({str(e)[:80]})")
        if (data.get("text") or "").strip():
            items.append({"kind": "text", "name": (data.get("title") or data["text"].strip()[:50]), "text": data["text"][:60000]})
    db.run("UPDATE projects SET sources=?, sources_summary='' WHERE id=?", (json.dumps(items, ensure_ascii=False), pid))
    res = {"ok": True, "errors": errors}
    if items:
        await run_in_threadpool(content.run_task, "sources", {"project_id": pid})
    return res


# ---------------- Tabuľa videí (postup) ----------------
STAGES = ["napad", "prototyp", "jazyky", "video", "siete"]


@app.get("/api/projects/{pid}/board")
def board(pid: int):
    rows = db.q("""SELECT i.*,
        (SELECT COUNT(*) FROM scripts s WHERE s.idea_id=i.id) langs,
        (SELECT COUNT(*) FROM scripts s WHERE s.idea_id=i.id AND s.voice_path!='') voices,
        (SELECT COUNT(*) FROM videos v JOIN scripts s ON s.id=v.script_id WHERE s.idea_id=i.id) videos,
        (SELECT COUNT(*) FROM posts p JOIN videos v ON v.id=p.video_id JOIN scripts s ON s.id=v.script_id
           WHERE s.idea_id=i.id AND p.status='done' AND p.scheduled_at<=datetime('now','localtime')) posted,
        (SELECT COUNT(*) FROM posts p JOIN videos v ON v.id=p.video_id JOIN scripts s ON s.id=v.script_id
           WHERE s.idea_id=i.id AND (p.status IN ('queued','uploading','review')
                 OR (p.status='done' AND p.scheduled_at>datetime('now','localtime')))) queued,
        (SELECT COUNT(*) FROM posts p JOIN videos v ON v.id=p.video_id JOIN scripts s ON s.id=v.script_id
           WHERE s.idea_id=i.id AND p.status='failed') failed
        FROM ideas i WHERE i.project_id=? AND i.status NOT IN ('rejected','inbox','snoozed') ORDER BY i.id DESC""", (pid,))
    for r in rows:
        if r["posted"] or r["queued"] or r["failed"]:
            r["stage"] = "siete"
        elif r["videos"]:
            r["stage"] = "video"
        elif r["langs"] > 1 or r["voices"]:
            r["stage"] = "jazyky"
        elif r["langs"]:
            r["stage"] = "prototyp"
        else:
            r["stage"] = "napad"
    return rows


@app.post("/api/ideas")
def idea_create(data: dict = Body(...)):
    """Vlastný nápad (napíšeš sám, AI ho potom rozpracuje)."""
    iid = db.run("INSERT INTO ideas(project_id,title,hook,angle,format,status,score) VALUES(?,?,?,?,?,?,?)",
                 (data["project_id"], data["title"], data.get("hook", ""), data.get("angle", ""),
                  data.get("format", "short"), "approved", 0))
    return {"id": iid}


@app.get("/api/ideas/{iid}/full")
def idea_full(iid: int):
    idea = db.one("SELECT * FROM ideas WHERE id=?", (iid,))
    if not idea:
        raise HTTPException(404)
    scripts = db.q("SELECT * FROM scripts WHERE idea_id=? ORDER BY is_source DESC, lang", (iid,))
    for s in scripts:
        s["scenes"] = json.loads(s["scenes"] or "[]")
        s["videos"] = db.q("SELECT id,file_path,title,duration,created_at FROM videos WHERE script_id=? ORDER BY id DESC", (s["id"],))
        vids = [v["id"] for v in s["videos"]]
        s["posts"] = db.q(f"""SELECT p.id,p.status,p.url,p.error,p.scheduled_at,a.platform,a.name account_name
                             FROM posts p JOIN accounts a ON a.id=p.account_id
                             WHERE p.video_id IN ({','.join('?' * len(vids)) or 'NULL'})""", vids) if vids else []
    return {"idea": idea, "scripts": scripts}


@app.post("/api/ideas/{iid}/publish")
def idea_publish(iid: int, data: dict = Body(...)):
    """Naplánuje najnovšie video každého vybraného jazyka na vybrané siete."""
    langs = set(data.get("langs") or [])
    vids = []
    for s in db.q("SELECT id, lang FROM scripts WHERE idea_id=?", (iid,)):
        if langs and s["lang"] not in langs:
            continue
        v = db.one("SELECT id FROM videos WHERE script_id=? ORDER BY id DESC LIMIT 1", (s["id"],))
        if v:
            vids.append(v["id"])
    if not vids:
        raise HTTPException(400, "Najprv vytvor videá (krok Video).")
    data = dict(data, video_ids=vids)
    return schedule(data)


# ---------------- AI ----------------
@app.post("/api/ai/{task}")
def ai_task(task: str, params: dict = Body(...)):
    if task not in content.TASKS:
        raise HTTPException(404)
    return content.run_task(task, params)


@app.post("/api/ai-manual")
def ai_manual(data: dict = Body(...)):
    return content.apply_manual(data["task"], data["params"], data["text"])


@app.get("/api/ai-usage")
def ai_usage():
    return ai.usage_summary()


# ---------------- Nápady a scenáre ----------------
@app.get("/api/ideas")
def ideas(project_id: int, status: str = ""):
    sql = """SELECT i.*, (SELECT COUNT(*) FROM scripts s WHERE s.idea_id=i.id) langs FROM ideas i WHERE project_id=?"""
    args = [project_id]
    if status:
        sql += " AND status=?"
        args.append(status)
    return db.q(sql + " ORDER BY CASE status WHEN 'approved' THEN 0 WHEN 'new' THEN 1 WHEN 'scripted' THEN 2 ELSE 3 END, score DESC, id DESC", args)


@app.patch("/api/ideas/{iid}")
def idea_update(iid: int, data: dict = Body(...)):
    for f in ("status", "title", "hook", "angle", "first_lang", "pillar", "format", "why", "score"):
        if f in data:
            db.run(f"UPDATE ideas SET {f}=? WHERE id=?", (data[f], iid))
    return {"ok": True}


@app.delete("/api/ideas/{iid}")
def idea_delete(iid: int):
    db.run("DELETE FROM scripts WHERE idea_id=?", (iid,))
    db.run("DELETE FROM ideas WHERE id=?", (iid,))
    return {"ok": True}


@app.post("/api/ideas/scripts")
def make_scripts(data: dict = Body(...)):
    """Scenáre pre viac nápadov - po 4 v jednom volaní (šetrí tokeny)."""
    ids = data["idea_ids"]
    total = 0
    for i in range(0, len(ids), 4):
        total += content.run_task("scripts", {"idea_ids": ids[i:i + 4]})["created"]
    return {"created": total}


@app.get("/api/scripts")
def scripts(idea_id: int):
    rows = db.q("SELECT * FROM scripts WHERE idea_id=? ORDER BY is_source DESC, lang", (idea_id,))
    for r in rows:
        r["scenes"] = json.loads(r["scenes"] or "[]")
    return rows


@app.put("/api/scripts/{sid}")
def script_update(sid: int, data: dict = Body(...)):
    old = db.one("SELECT voiceover FROM scripts WHERE id=?", (sid,)) or {}
    if "voiceover" in data and (data["voiceover"] or "").strip() != (old.get("voiceover") or "").strip():
        db.run("UPDATE scripts SET voice_path='' WHERE id=?", (sid,))  # zmenený text -> hlas sa urobí znova
    for f in ("title", "voiceover", "description", "hashtags", "caption"):
        if f in data:
            db.run(f"UPDATE scripts SET {f}=? WHERE id=?", (data[f], sid))
    return {"ok": True}


@app.post("/api/scripts/{sid}/translate")
def script_translate(sid: int, data: dict = Body(...)):
    langs = [l for l in data.get("langs", []) if l in languages.LANGUAGES]
    if not langs:
        raise HTTPException(400, "Vyber jazyky")
    from . import translate
    if (db.get_setting("ai_mode", "auto") == "manual" or not ai.find_claude()) and not translate.any_enabled():
        return content.run_task("translate", {"script_id": sid, "langs": langs})
    return content.translate_all(sid, langs)


@app.post("/api/scripts/{sid}/voice")
def script_voice(sid: int, data: dict = Body(default={})):
    s = db.one("SELECT * FROM scripts WHERE id=?", (sid,))
    p = db.one("SELECT * FROM projects WHERE id=?", (s["project_id"],)) or {}
    rate = float(data.get("rate") or voices.project_rate(p))
    if not data.get("rate") and ((db.one("SELECT format FROM ideas WHERE id=?", (s.get("idea_id") or 0,)) or {}).get("format") or "short") != "long":
        try:   # 6.12. (Oliver, bod 1 analýzy): krátke videá hovoria rýchlejšie, asi 3 slová za sekundu
            rate = max(0.7, min(1.4, rate * float(db.get_setting("short_voice_speed", 1.12) or 1.0)))
        except Exception:
            pass
    path, engine, note = voices.synth(s["voiceover"], s["lang"], data.get("voice") or voices.project_voice(p, s["lang"]),
                                      data.get("gender") or p.get("voice_gender", "F"), rate, fresh=bool(data.get("fresh")))
    db.run("UPDATE scripts SET voice_path=?, voice_engine=? WHERE id=?", (path, engine, sid))
    return {"voice_path": path, "engine": engine, "note": note}


def _verbal_prefetch(iid):
    """Čísla nahlas pre všetky jazyky nápadu jednou požiadavkou na AI (len vety s číslom, čo ešte nie sú v pamäti)."""
    try:
        from . import verbal
        items = [(r["lang"], sent) for r in db.q("SELECT lang, voiceover FROM scripts WHERE idea_id=?", (iid,))
                 for sent in voices.split_sentences(r["voiceover"])]
        return verbal.ensure(items)
    except Exception as e:
        print("čísla nahlas:", e)
        return 0


@app.post("/api/ideas/{iid}/voice-all")
def idea_voice_all(iid: int, only_missing: int = 0):
    done, errors, notes = 0, [], set()
    _verbal_prefetch(iid)
    for s in db.q("SELECT id, lang FROM scripts WHERE idea_id=?" + (" AND voice_path=''" if only_missing else ""), (iid,)):
        try:
            r = script_voice(s["id"], {})
            done += 1
            if r["note"]:
                notes.add(r["note"][:160])
        except Exception as e:
            errors.append(f"{s['lang']}: {e}")
    return {"done": done, "errors": errors, "notes": sorted(notes)}


@app.get("/api/voices/{lang}")
def voice_list(lang: str):
    return {"voices": voices.catalog(lang), "google": voices.google_usage(), "sample": voices.sample(lang), "local": voices.local_status()}


@app.post("/api/voices/preview")
def voice_preview(data: dict = Body(...)):
    lang = data.get("lang", "sk")
    text = data.get("text") or voices.sample(lang)
    path, engine, note = voices.synth(text, lang, data.get("voice") or "auto",
                                      data.get("gender", "F"), float(data.get("rate") or 1.0))
    return {"voice_path": path, "engine": engine, "note": note, "spoken": voices.spoken_form(text, lang)[0]}


@app.get("/api/pronounce")
def pronounce_get():
    return {"custom": pronounce.custom(), "builtin": pronounce.builtin_list(), "demo": pronounce.demo("sk")}


@app.post("/api/pronounce")
def pronounce_save(data: dict = Body(...)):
    return {"custom": pronounce.save_custom(data.get("items") or [])}


@app.post("/api/voice/test")
def voice_test(data: dict = Body(...)):
    path = media.tts(data.get("text", "Ahoj"), data.get("lang", "sk"), data.get("gender", "F"))
    return {"voice_path": path}


def _shots_for(s):
    """Zábery sa vyberú raz pre originál a použijú vo všetkých jazykoch."""
    src = db.one("SELECT * FROM scripts WHERE idea_id=? AND is_source=1", (s["idea_id"],)) or s
    if src.get("shots"):
        return json.loads(src["shots"])
    scenes = json.loads(src["scenes"] or "[]")
    if any(not sc.get("q") for sc in scenes):
        try:
            scenes = content.scene_queries(scenes, src["title"])
            db.run("UPDATE scripts SET scenes=? WHERE id=?", (json.dumps(scenes, ensure_ascii=False), src["id"]))
        except Exception:
            for sc in scenes:
                sc.setdefault("q", src["title"])
    shots = footage.pick_for_scenes(scenes, pid=src["project_id"])
    db.run("UPDATE scripts SET shots=? WHERE id=?", (json.dumps(shots), src["id"]))
    return shots


def _scene_cuts(s, scenes, style):
    """Časy striedania scén (pre zvuk prechodu) – rovnaké, ako použil obraz."""
    try:
        total = media.duration(s["voice_path"]) or 0
        if style == "explainer":
            sc = json.loads(db.one("SELECT scenes FROM scripts WHERE id=?", (s["id"],))["scenes"] or "[]")
            return [t0 for t0, _ in explainer.timeline(sc, media.word_times(s["voice_path"], s["voiceover"]), total)][1:]
        if style == "broll" and scenes:
            return [total / len(scenes) * i for i in range(1, len(scenes))]
    except Exception:
        pass
    return []


def _detail():
    """Úroveň detailu presných modelov vo videu: 1 = základná, 2 = detailná (nastavenie `detail`, mení sa cez /api/settings)."""
    try:
        return 2 if int(db.get_setting("detail", 1) or 1) >= 2 else 1
    except Exception:
        return 1


def _thumb_opts(s):
    """Text a scéna náhľadového obrázka dlhého videa zo scenára (pole thumb)."""
    try:
        t = json.loads(s["thumb"] or "{}") if "thumb" in s.keys() else {}
    except Exception:
        t = {}
    return {"thumb_text": str(t.get("text") or ""), "thumb_scene": t.get("scene")}


def render_thumb(s, out, thumb_text=None):
    """Len náhľadový obrázok dlhého videa (bez hlasu a skladania), rovnaký vzhľad ako pri výrobe. Pre už hotové videá."""
    proj = db.one("SELECT color, design_colors FROM projects WHERE id=?", (s["project_id"],)) or {}
    colors = json.loads(proj.get("design_colors") or "[]") or [proj.get("color") or "#FF6B00"]
    sc2 = explainer.localized_scenes(s)
    opts = _thumb_opts(s)
    if thumb_text:
        opts["thumb_text"] = thumb_text
    brand.use_font(s["project_id"], (s["voiceover"] or "") + " " + " ".join(x.get("onscreen", "") for x in sc2), letters_only=True)
    return explainer.make(sc2, None, Path(out).with_suffix(".mp4"), brand.accent(colors, proj.get("color")), s["lang"], s["voiceover"], "",
                          None, brand.current_font(), font_text=brand.current_text_font(), products=brand.product_images(s["project_id"]),
                          wide=True, thumb=Path(out), title=s.get("title") or "", guide=bool(db.get_setting("guide", True)),
                          detail=_detail(), thumb_only=True, **opts)


def _broll_ready():
    st = footage.status()
    return st["pexels"] or st["pixabay"] or st["own"] > 0 or st["ai"]


def _other_voice(s):
    """Projekt má lokálny hlas, ale scenár je nahovorený iným: pri skladaní sa nahovorí nanovo (zadarmo), nech kanál hovorí jedným hlasom."""
    p = db.one("SELECT voices FROM projects WHERE id=?", (s["project_id"],)) or {}
    return voices.project_voice(p, s["lang"]).startswith("local:") and (s.get("voice_engine") or "") != "local"


@app.post("/api/scripts/{sid}/to-video")
def script_to_video(sid: int, data: dict = Body(default={})):
    """Vytvorí video: zábery z internetu/tvoje + titulky slovo po slove (predvolené), tvoje podkladové video, alebo farby dizajnu."""
    s = db.one("SELECT * FROM scripts WHERE id=?", (sid,))
    if data.get("new_voice"):   # tlačidlo „Nový zvuk“: hlas sa nahrá nanovo a video sa zloží podľa neho
        script_voice(sid, {"fresh": True})
        s = db.one("SELECT * FROM scripts WHERE id=?", (sid,))
    elif (not s["voice_path"] or not Path(s["voice_path"]).exists() or _other_voice(s)
          or voices.stale(s["voice_path"], s.get("voice_engine") or "", s["voiceover"], s["lang"])):
        script_voice(sid, {})   # aj starý hlas bez presných časov slov sa urobí nanovo (čistejší, titulky sedia)
        s = db.one("SELECT * FROM scripts WHERE id=?", (sid,))
    want_music = data.get("music", True)
    data = dict(data, music=False)   # hudbu, efekty a hlasitosť rieši až audio.finish na hotovom videu
    out = VIDEO_DIR / f"script{sid}_{s['lang']}_{secrets.token_hex(3)}.mp4"
    base_id = data.get("base_video_id")
    proj = db.one("SELECT color, design_colors FROM projects WHERE id=?", (s["project_id"],)) or {}
    colors = json.loads(proj.get("design_colors") or "[]") or [proj.get("color") or "#FF6B00"]
    acc = brand.accent(colors, proj.get("color"))  # zvýrazňovacia farba značky (nikdy čierna/biela z manuálu)
    scenes = json.loads(s["scenes"] or "[]")
    base = db.one("SELECT * FROM videos WHERE id=?", (base_id,)) if base_id else None
    style = data.get("style") or ("base" if base else "explainer" if anim.available() else
                                  "broll" if _broll_ready() or brand.brand_footage(s["project_id"]) else "color")
    done = logo_in = False
    want_style = style
    # font značky (ak má všetky písmená tohto jazyka)
    font_txt = (s["voiceover"] or "") + " " + " ".join(sc.get("onscreen", "") for sc in scenes)
    brand.use_font(s["project_id"], font_txt, letters_only=style == "explainer")
    kwide = (db.one("SELECT format FROM ideas WHERE id=?", (s["idea_id"],)) or {}).get("format") == "long"
    if style == "explainer" and not base and kino.enabled(kwide):
        # štýl kino (3.12.2026): obraz na mieru ku každej vete, kamera stále v pohybe; dlhé video po kapitolách. Keď sa nepodarí, ide starý štýl
        try:
            pr = db.one("SELECT name FROM projects WHERE id=?", (s["project_id"],)) or {}
            bo, lg = brand.opts(s["project_id"]), brand.video_logo(s["project_id"], dark_bg=True)
            clogo = brand.logo_data_uri(lg, 680, 176) if lg and bo["logo_corner"] else None
            # skutočné 3D (28.12.2026) len pre vybrané projekty; keď nevyjde, ide kreslený štýl
            qk = kino3d.make(s, out, acc, pr.get("name") or "", clogo) if kino3d.enabled(s["project_id"], kwide) else None
            qk = qk or kino.make(s, out, acc, pr.get("name") or "", font=brand.current_font(), logo=clogo, wide=kwide,
                           thumb=out.with_suffix(".jpg") if kwide else None, thumb_text=_thumb_opts(s)["thumb_text"])
            if qk:
                explainer.QA[str(out)] = qk
                done = logo_in = True
                style = "kino"
        except Exception as e:
            print("kino:", e)
    if style == "explainer":
        try:
            pr = db.one("SELECT name FROM projects WHERE id=?", (s["project_id"],)) or {}
            sc2 = explainer.localized_scenes(s)
            bo, lg = brand.opts(s["project_id"]), brand.video_logo(s["project_id"], dark_bg=True)
            wide = ((db.one("SELECT format FROM ideas WHERE id=?", (s["idea_id"],)) or {}).get("format") == "long")  # dlhé video = na šírku
            explainer.make(sc2, s["voice_path"], out, acc, s["lang"], s["voiceover"], pr.get("name") or "",
                           footage.music_track(sid) if data.get("music", True) else None, brand.current_font(),
                           font_text=brand.current_text_font(),
                           logo=brand.logo_data_uri(lg, 680, 176) if lg and bo["logo_corner"] else None,
                           logo_end=brand.logo_data_uri(lg, 1320, 720) if lg and bo["logo_end"] else None,
                           products=brand.product_images(s["project_id"]), wide=wide,
                           thumb=out.with_suffix(".jpg") if wide else None, title=s.get("title") or "",
                           guide=bool(db.get_setting("guide", True)), detail=_detail(), **_thumb_opts(s))   # guide = sprievodca (líška, maskot kanálov), predvolene zapnutý
            done = logo_in = True
            try:   # skutočné zábery pod scény bez presného modelu (2.12.2026); bez kľúča Pexels/Pixabay sa nič nemení
                from . import realbg
                realbg.apply(out, wide, s["project_id"])
            except Exception as e:
                print("zábery v pozadí:", e)
        except Exception as e:
            print("animované video:", e)
            brand.use_font(s["project_id"], font_txt)
            style = "broll" if _broll_ready() or brand.brand_footage(s["project_id"]) else "color"
    if style == "broll" and not done:
        try:
            media.broll_video(scenes, _shots_for(s), s["voice_path"], out, acc, s["lang"], s["voiceover"],
                              footage.music_track(sid) if data.get("music", True) else None)
            done = True
        except Exception as e:
            print("broll:", e)
    if not done:
        try:
            media.scene_video(scenes, s["voice_path"], out, colors, base["file_path"] if base else None)
        except Exception:
            # záloha: jednoduchšia verzia
            if base:
                media.merge_voice(base["file_path"], s["voice_path"], out)
            else:
                media.image_video(s["voice_path"], out)
    brand.clear_font()
    try:
        if not logo_in:  # animované video má logo priamo v obraze
            brand.decorate(s["project_id"], out)  # logo v rohu + záverečná karta s logom
    except Exception as e:
        print("logo vo videu:", e)
    kcuts = None
    try:  # zvuk: hudba pod hlasom, jemné prechody, hlasitosť ako na sieťach
        if not base:
            kcuts = kino.CUTS.pop(str(out), []) if style == "kino" else None
            audio.finish(out, s["voice_path"], kcuts if style == "kino" else _scene_cuts(s, scenes, style if done else ""), s["idea_id"], want_music,
                         events=explainer.EVENTS.pop(str(out), None), long=kwide)
    except Exception as e:
        print("zvuk videa:", e)
    vid = _add_video(s["project_id"], str(out), out.name, s["lang"], s)
    # kontrola pred zverejnením: slabé alebo prázdne video ostane „zadržané“ a plánovač ho nevezme
    qa = explainer.QA.pop(str(out), None) if logo_in else None
    if qa is None and want_style == "explainer":
        qa = {"ok": False, "why": ["Animované video sa nepodarilo zložiť, vyšla len náhradná verzia"]}
    if qa:
        db.run("UPDATE videos SET qa=?, status=? WHERE id=?", (json.dumps(qa, ensure_ascii=False), "ready" if qa.get("ok") else "hold", vid))
    if not base and db.get_setting("recipe_check", True):   # recept 6.12.: povinná kontrola všetkých bodov (bez AI), výsledok vo videos.qa
        from . import recipe
        recipe.run(vid, out, s, kwide, media.word_times(s["voice_path"], s["voiceover"]) if s.get("voice_path") else None, kcuts)
    return {"video_id": vid, "style": style if done or style != "broll" else "color", "qa": qa}


brand.RENDER = script_to_video  # oprava videí so zlým logom ich skladá nanovo


@app.get("/api/ideas/{iid}/shots")
def idea_shots(iid: int):
    src = db.one("SELECT * FROM scripts WHERE idea_id=? AND is_source=1", (iid,))
    if not src:
        return {"scenes": []}
    scenes = json.loads(src["scenes"] or "[]")
    shots = json.loads(src["shots"] or "[]") if src.get("shots") else []
    out = []
    for i, sc in enumerate(scenes):
        fs = [db.one("SELECT id, kind, path, source, license_url FROM footage WHERE id=?", (f,)) for f in (shots[i] if i < len(shots) else [])]
        out.append({"q": sc.get("q", ""), "onscreen": sc.get("onscreen", ""), "shots": [f for f in fs if f]})
    return {"scenes": out, "ready": _broll_ready(), "status": footage.status()}


@app.post("/api/ideas/{iid}/shots")
def idea_shots_change(iid: int, data: dict = Body(default={})):
    """Vyber zábery (ak ešte nie sú) alebo vymeň zábery jednej scény za ďalšie (bez AI)."""
    src = db.one("SELECT * FROM scripts WHERE idea_id=? AND is_source=1", (iid,))
    if not src:
        raise HTTPException(400, "Najprv sprav prototyp")
    if "scene" not in data:
        db.run("UPDATE scripts SET shots='' WHERE id=?", (src["id"],))
        _shots_for(src)
        return idea_shots(iid)
    i = int(data["scene"])
    scenes = json.loads(src["scenes"] or "[]")
    shots = json.loads(src["shots"] or "[]") if src.get("shots") else _shots_for(src)
    if data.get("q"):
        scenes[i]["q"] = data["q"]
        db.run("UPDATE scripts SET scenes=? WHERE id=?", (json.dumps(scenes, ensure_ascii=False), src["id"]))
    used = {f for sh in shots for f in sh}
    new = []
    for _ in range(2):
        r = footage.find(scenes[i].get("q", ""), scenes[i].get("alt", ""), used | set(new), pid=src["project_id"])
        if r:
            new.append(r["id"])
    if not new:
        raise HTTPException(400, "Nenašiel som iné zábery – skús iné slová")
    while len(shots) <= i:
        shots.append([])
    shots[i] = new
    db.run("UPDATE scripts SET shots=? WHERE id=?", (json.dumps(shots), src["id"]))
    return idea_shots(iid)


@app.post("/api/open-folder")
def open_folder(data: dict = Body(...)):
    """Otvorí priečinok Moje zábery / Hudba vo Finderi."""
    import subprocess
    import sys
    d = footage.OWN if data.get("which") == "own" else footage.MUSIC
    cmd = ["open", str(d)] if sys.platform == "darwin" else ["explorer", str(d)] if os.name == "nt" else ["xdg-open", str(d)]
    try:
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, start_new_session=True)
    except Exception:
        pass
    return {"path": str(d)}


@app.post("/api/scripts/{sid}/attach-video")
async def script_attach(sid: int, file: UploadFile = File(...)):
    """Vlastné hotové video pre daný jazyk (napr. si ho strihaš sám)."""
    s = db.one("SELECT * FROM scripts WHERE id=?", (sid,))
    ext = Path(file.filename).suffix.lower()
    if ext not in VIDEO_EXT:
        raise HTTPException(400, "Toto nie je video súbor.")
    dest = VIDEO_DIR / f"script{sid}_{s['lang']}_{secrets.token_hex(3)}{ext}"
    with open(dest, "wb") as out:
        while chunk := await file.read(1024 * 1024 * 8):
            out.write(chunk)
    return {"video_id": _add_video(s["project_id"], str(dest), file.filename, s["lang"], s)}


def _first_lang(iid):
    idea = db.one("SELECT first_lang, project_id FROM ideas WHERE id=?", (iid,)) or {}
    p = db.one("SELECT source_lang FROM projects WHERE id=?", (idea.get("project_id"),)) or {}
    return idea.get("first_lang") or p.get("source_lang") or "sk"


def _vopts(data):
    return {k: data[k] for k in ("style", "base_video_id", "music", "new_voice") if k in data}


@app.post("/api/ideas/{iid}/produce-first")
def idea_produce_first(iid: int, data: dict = Body(default={})):
    """Prvá verzia: hlas + video len v jednom jazyku (predvolene jazyk scenára). Ostatné jazyky až po schválení."""
    src = db.one("SELECT * FROM scripts WHERE idea_id=? AND is_source=1", (iid,))
    if not src:
        raise HTTPException(400, "Najprv schváľ prototyp (scenár)")
    lang = data.get("lang") or _first_lang(iid)
    if lang not in languages.LANGUAGES:
        lang = src["lang"]
    db.run("UPDATE ideas SET first_lang=? WHERE id=?", (lang, iid))
    s = db.one("SELECT id FROM scripts WHERE idea_id=? AND lang=?", (iid, lang))
    out = {"lang": lang}
    if not s:
        out["translate"] = content.translate_all(src["id"], [lang])
        s = db.one("SELECT id FROM scripts WHERE idea_id=? AND lang=?", (iid, lang))
        if not s:
            raise HTTPException(400, "Preklad do tohto jazyka sa nepodaril")
    out.update(script_to_video(s["id"], _vopts(data)))
    return out


@app.post("/api/ideas/{iid}/teasers")
def idea_teasers(iid: int, data: dict = Body(default={})):
    """Shorts z dlhého videa: každý vysvetlí jeden kúsok a otvoreným koncom pozve na celé video. Jedno volanie AI."""
    idea = db.one("SELECT * FROM ideas WHERE id=?", (iid,))
    if not idea or idea["format"] != "long":
        raise HTTPException(400, "Toto ide len z dlhého videa")
    if not db.one("SELECT id FROM scripts WHERE idea_id=? AND is_source=1", (iid,)):
        raise HTTPException(400, "Dlhé video ešte nemá scenár")
    out = content.run_task("teasers", {"idea_id": iid, "count": max(1, min(6, int(data.get("count") or 3)))})
    if data.get("produce"):
        out["videos"] = 0
        for i in out["idea_ids"]:
            try:
                idea_produce_first(i, {})
                out["videos"] += 1
            except Exception as e:
                out.setdefault("errors", []).append(str(e)[:200])
    return out


@app.post("/api/ideas/{iid}/produce-all")
def idea_produce_all(iid: int, data: dict = Body(default={})):
    """Rozšírenie schválenej prvej verzie: preklad do ostatných jazykov -> hlasy -> videá.
    Zábery sú tie isté (vybrané raz), mení sa len text, titulky a hlas. Hotové videá sa nerobia znova."""
    src = db.one("SELECT * FROM scripts WHERE idea_id=? AND is_source=1", (iid,))
    if not src:
        raise HTTPException(400, "Najprv schváľ prototyp (scenár)")
    p = db.one("SELECT languages FROM projects WHERE id=?", (src["project_id"],))
    have = {r["lang"] for r in db.q("SELECT lang FROM scripts WHERE idea_id=?", (iid,))}
    missing = [l for l in json.loads(p["languages"] or "[]") if l not in have]
    out = {}
    if missing:
        out["translate"] = content.translate_all(src["id"], missing)
    out["voices"] = idea_voice_all(iid, only_missing=1)
    out["videos"] = idea_videos_all(iid, {**_vopts(data), "only_missing": 1})
    return out


@app.post("/api/ideas/{iid}/videos-all")
def idea_videos_all(iid: int, data: dict = Body(default={})):
    """Jedným klikom: pre všetky jazyky nápadu urobí hlas + video (s tvojím podkladovým videom, ak ho zvolíš)."""
    made, errors = [], []
    _verbal_prefetch(iid)
    for s in db.q("SELECT id, lang FROM scripts WHERE idea_id=?", (iid,)):
        if data.get("only_missing") and db.one("SELECT id FROM videos WHERE script_id=?", (s["id"],)):
            continue
        try:
            made.append(script_to_video(s["id"], _vopts(data))["video_id"])
        except Exception as e:
            errors.append(f"{s['lang']}: {e}")
    return {"created": len(made), "errors": errors}


# ---------------- Autopilot: celý postup naraz ----------------
AUTO = {"running": False, "step": "", "log": []}


def _autopilot(params):
    import threading
    pid = int(params["project_id"])
    take = int(params.get("take", 3))
    try:
        AUTO.update(running=True, log=[], step="Vymýšľam nápady")
        p = db.one("SELECT * FROM projects WHERE id=?", (pid,))
        if not p["strategy"]:
            AUTO["step"] = "Tvorím stratégiu"
            content.run_task("strategy", {"project_id": pid})
            AUTO["step"] = "Vymýšľam nápady"
        before = {r["id"] for r in db.q("SELECT id FROM ideas WHERE project_id=?", (pid,))}
        content.run_task("ideas", {"project_id": pid, "count": int(params.get("count", 10)),
                                   "format": params.get("format", "short"), "focus": params.get("focus", "")})
        new = [r for r in db.q("SELECT * FROM ideas WHERE project_id=? ORDER BY score DESC", (pid,)) if r["id"] not in before]
        best = [r["id"] for r in new[:take]]
        for i in best:
            db.run("UPDATE ideas SET status='approved' WHERE id=?", (i,))
        AUTO["log"].append(f"{len(new)} nápadov, vybral som {len(best)} najlepších")
        AUTO["step"] = "Píšem scenáre"
        make_scripts({"idea_ids": best})
        opts = {"base_video_id": params["base_video_id"], "style": "base"} if params.get("base_video_id") else {}
        for n, i in enumerate(best, 1):
            if not db.one("SELECT id FROM scripts WHERE idea_id=? AND is_source=1", (i,)):
                continue
            if params.get("all_langs"):
                AUTO["step"] = f"Robím všetky jazyky {n}/{len(best)}"
                r = idea_produce_all(i, opts)["videos"]
                AUTO["log"].append(f"Nápad {n}: {r['created']} videí" + (f", chyby: {'; '.join(r['errors'])}" if r["errors"] else ""))
            elif params.get("videos"):
                AUTO["step"] = f"Robím prvú verziu videa {n}/{len(best)}"
                try:
                    idea_produce_first(i, opts)
                    AUTO["log"].append(f"Nápad {n}: prvá verzia ({languages.name(_first_lang(i))}) hotová")
                except Exception as e:
                    AUTO["log"].append(f"Nápad {n}: chyba {e}")
        if params.get("videos") and not params.get("all_langs"):
            AUTO["log"].append("Pozri si videá a keď sú dobré, daj pri každom „Rozšíriť do všetkých jazykov“.")
        AUTO["step"] = "Hotovo ✅"
    except ai.NeedManual:
        AUTO["step"] = "Autopilot potrebuje Claude Code (v ručnom režime nefunguje)."
    except Exception as e:
        AUTO["step"] = f"Chyba: {e}"
    finally:
        AUTO["running"] = False


# ---------------- Denná výroba: appka si sama drží zásobu hotových videí podľa plánu projektu ----------------
PROD = {"running": False, "step": "", "log": [], "wait_until": 0, "resumed": set()}


def _prod_supply(pid, fmt):
    """Koľko hotových videí daného formátu ešte čaká na zverejnenie (nenaplánované + naplánované do budúcna)."""
    return db.one("""SELECT COUNT(DISTINCT s.idea_id) n FROM videos v JOIN scripts s ON s.id=v.script_id JOIN ideas i ON i.id=s.idea_id
                     WHERE v.project_id=? AND v.status='ready' AND COALESCE(i.format,'short')=?
                     AND (COALESCE(v.removed,0)=0 OR EXISTS (SELECT 1 FROM posts q WHERE q.video_id=v.id AND COALESCE(q.stash_id,'')!=''))
                     AND NOT EXISTS (SELECT 1 FROM posts p WHERE p.video_id=v.id AND p.status!='failed'
                                     AND (p.status='done' OR p.scheduled_at<=datetime('now','localtime')))""", (pid, fmt))["n"]


def _prod_pick(pid, fmt, n, min_score=0):
    """Najlepšie schválené nápady bez scenára (s hodnotením aspoň min_score); každý z inej série, kým sa dá."""
    rows = db.q("""SELECT i.id, COALESCE(i.pillar,'') pillar, i.title, i.hook, i.angle FROM ideas i WHERE i.project_id=? AND i.status='approved'
                   AND COALESCE(i.format,'short')=? AND (i.due_date IS NULL OR i.due_date='') AND COALESCE(i.score,0)>=?
                   AND NOT EXISTS (SELECT 1 FROM scripts s WHERE s.idea_id=i.id) ORDER BY (COALESCE(i.source,'')='loop') DESC, i.score DESC, i.id""", (pid, fmt, min_score))
    if _precise_only():   # len témy, ktoré majú presný model: inak by video vyšlo z ikon a neprešlo kontrolou
        rows = [r for r in rows if _idea_model(r)]
    last = [r["pillar"] for r in db.q("""SELECT COALESCE(i.pillar,'') pillar FROM videos v JOIN scripts s ON s.id=v.script_id
                   JOIN ideas i ON i.id=s.idea_id WHERE v.project_id=? ORDER BY v.id DESC LIMIT 2""", (pid,))]
    out, used = [], set(x for x in last if x)
    for r in rows:  # najprv z každej série jeden
        if len(out) < n and r["pillar"] not in used:
            out.append(r["id"])
            if r["pillar"]:
                used.add(r["pillar"])
    for r in rows:  # keď inú sériu niet, ďalší najlepší
        if len(out) < n and r["id"] not in out:
            out.append(r["id"])
    return out, len(rows)


def _produce_once():
    import time as _t
    cfg = db.get_setting("auto_produce", {}) or {}
    if not cfg or PROD["running"] or AUTO["running"] or db.get_setting("paused", False) or _t.time() < PROD["wait_until"] or PROD.get("drain"):
        return
    if any(not j.get("done") for j in JOBS.values()):
        return  # používateľ práve niečo vyrába
    if not nightly.in_window():
        PROD["step"] = "Čakám na noc"
        return
    if not anim.available():   # 21.12.: bez prehliadača sa video nezloží a AI by sa míňala naprázdno
        anim.ensure_installed()
        PROD["step"] = "Chýba prehliadač na skladanie videí, doinštalovávam ho"
        PROD["wait_until"] = _t.time() + 600
        return
    PROD["running"] = True
    nightly.keep_awake(True)
    try:
        _prod_resume(cfg)
        cap = int(nightly.cfg().get("max_long_day") or 0)  # strop dlhých videí za deň (šetrí týždenný limit Claude Max)
        workers = max(1, min(8, int(nightly.cfg().get("workers") or 1)))  # koľko videí sa robí naraz
        queue = list(cfg.items())  # spoločný rad projektov: voľný pracovník si vezme ďalší
        qlock = threading.Lock()
        errs = []

        def run_group(_):
            while True:
                with qlock:
                    if not queue or PROD.get("drain"):
                        return
                    pid_s, c = queue.pop(0)
                try:
                    if cap and _long_today() >= cap:
                        PROD["step"] = f"Dnešný strop {cap} dlhých videí splnený"
                        return
                    _prod_project(pid_s, c)
                except Exception as e:   # chyba jedného kanála nezastaví ostatné; bez AI (limit, prihlásenie) nemá zmysel pokračovať
                    errs.append(e)
                    PROD["log"].append(f"{dt_now()} projekt {pid_s}: {str(e)[:200]}")
                    if isinstance(e, ai.NeedManual) or str(e).startswith(("Dosiahnutý limit", "Claude Code nie je prihlásený")):
                        with qlock:
                            queue.clear()
                        return
        groups = list(range(workers))
        ths = [threading.Thread(target=run_group, args=(g,), daemon=True) for g in groups]
        for t in ths:
            t.start()
        for t in ths:
            t.join()
        if errs:
            raise next((e for e in errs if isinstance(e, ai.NeedManual)), errs[0])
        PROD["step"] = ""
    except ai.NeedManual:
        PROD["step"] = "Denná výroba potrebuje Claude Code"
        PROD["wait_until"] = _t.time() + 3600
    except Exception as e:
        PROD["step"] = f"Chyba: {e}"
        PROD["wait_until"] = _t.time() + 1800
    finally:
        PROD["running"] = False
        PROD["log"] = PROD["log"][-30:]
        try:
            nightly.awake_tick()
        except Exception:
            pass


def _prescripted(pid):
    """Dlhé nápady s hotovým scenárom (napísaným vopred), ktoré ešte nemajú video."""
    rows = db.q("""SELECT i.id, i.title, i.hook, i.angle FROM ideas i JOIN scripts s ON s.idea_id=i.id AND s.is_source=1
                   WHERE i.project_id=? AND i.format='long' AND COALESCE(i.ahead,0) IN (1,2)
                   AND NOT EXISTS (SELECT 1 FROM videos v JOIN scripts s2 ON s2.id=v.script_id WHERE s2.idea_id=i.id)
                   ORDER BY i.id""", (pid,))
    # ahead=2 = skladanie sa začalo; ak po ňom nezostalo video (chyba, vypnutie appky), skúsi sa znova, najviac 2x za beh appky
    rows = [r for r in rows if r["id"] not in _PRE_BUSY and _PRE_FAIL.get(r["id"], 0) < 2]
    return [r for r in rows if _idea_model(r)] if _precise_only() else rows


_PRE_BUSY, _PRE_FAIL = set(), {}


def _precise_only():
    """Výroba berie len nápady o stroji s presným modelom (dá sa vypnúť nastavením precise_only=false)."""
    return bool(db.get_setting("precise_only", True))


def _idea_model(r):
    """Presný model, o ktorom je nápad (rozhoduje názov, potom háčik a uhol); None = taký model ešte nie je."""
    from . import auto_visual
    return auto_visual.topic(" . ".join(str(r[k] or "") for k in ("title", "hook", "angle")), r["title"] or "")


def _machine_project(pid):
    """Kanál o strojoch = aspoň pätina posledných nápadov má v názve stroj. Inde by nápady „len o strojoch“ nedávali zmysel."""
    from . import auto_visual
    rows = db.q("SELECT title FROM ideas WHERE project_id=? ORDER BY id DESC LIMIT 60", (pid,))
    return bool(rows) and sum(1 for r in rows if auto_visual.find(r["title"] or "")) >= max(3, len(rows) * .2)


def _models_focus(pid=0):
    """Zoznam strojov s presným modelom pre dopĺňanie nápadov; kanál dostane len stroje, o ktorých už píše (motory nedostanú tepelné čerpadlo)."""
    from . import auto_visual
    mine = set()
    for r in (db.q("SELECT title FROM ideas WHERE project_id=? ORDER BY id DESC LIMIT 200", (pid,)) if pid else []):
        hit = auto_visual.find(r["title"] or "")
        if hit:
            mine.add(hit[0])
    use = {m for m in auto_visual.PRECISE if m in mine} or auto_visual.PRECISE
    names = sorted({auto_visual.NAMES[m] for m in use if m in auto_visual.NAMES})
    return ("Every idea must explain ONE of these machines (we have exact animated models only for them) and name it in the title: "
            + ", ".join(names) + ". Find fresh angles: how it works, why it fails, myths, comparisons, numbers.")


@app.get("/api/month-plan")
def month_plan_get(project_id: int = 0):
    """Mesačný plán po kanáloch: každý deň 1 dlhé + 3 krátke, s tým, čím je téma pokrytá (model / overí sa / medzera)."""
    from . import monthplan
    return monthplan.get(project_id)


@app.get("/api/month-real")
def month_real(project_id: int = 0, days: int = 30, back: int = 30):
    """Skutočný kalendár kanálov z príspevkov: zverejnené za posledných 30 dní, naplánované dopredu, zásoba dní."""
    from . import monthplan
    return monthplan.real(project_id, max(1, min(int(days), 62)), max(1, min(int(back), 62)))


@app.get("/api/stock")
def stock():
    """Zásoba: koľko dní hotového obsahu má každý kanál (hlavná merná jednotka, Oliver 15.11.)."""
    from . import monthplan
    return monthplan.stock_all()


@app.post("/api/month-plan/build")
def month_plan_build(data: dict = Body(default={})):
    """Zostaví plán z nápadov v appke, bez AI. Nič nevyrába ani nenahráva."""
    from . import monthplan
    monthplan.build(data.get("project_ids") or None, data.get("start") or None, data.get("days") or 30)
    return monthplan.get(int(data["project_ids"][0]) if data.get("project_ids") and len(data["project_ids"]) == 1 else 0)


# ---------- Výroba podľa mesačného plánu (1.66.1) ----------
# Ide v poradí zverejnenia: dlhé video dňa a potom jeho 3 krátke. Dlhé, ktoré neprejde kontrolou obrazu,
# ostane zadržané a na jeho miesto ide ďalšia téma kanála. Nič sa nenahráva ani neplánuje.
MPROD = {"running": False, "stop": False, "step": [], "log": [], "done": {"long": 0, "short": 0}, "failed": {}, "first": {}}


def _mp_ok(r):
    return bool((r or {}).get("qa") and r["qa"].get("ok"))


@app.get("/api/ideas/{iid}/precheck")
def idea_precheck(iid: int):
    ok, why = _mp_precheck(iid)
    return {"ok": ok, "why": why}


@app.post("/api/ideas/{iid}/strengthen")
def idea_strengthen(iid: int):
    """Skúška: slabé scény dostanú silnejší obraz a kontrola sa zopakuje."""
    ok, why = _mp_precheck(iid)
    if ok:
        return {"ok": True, "before": "", "why": ""}
    ok2, why2 = _mp_fix(iid, why)
    return {"ok": ok2, "before": why, "why": why2}


def _mp_precheck(iid):
    """Rýchla kontrola obrazu bez hlasu a bez skladania (1–2 min). Vráti (ok, dôvod)."""
    s = db.one("SELECT * FROM scripts WHERE idea_id=? AND is_source=1", (iid,))
    if not s:
        return True, ""
    if kino.enabled((db.one("SELECT format FROM ideas WHERE id=?", (iid,)) or {}).get("format") == "long"):
        return True, ""   # štýl kino: obraz vzniká na mieru až pri skladaní a má vlastnú kontrolu
    try:
        proj = db.one("SELECT color, design_colors FROM projects WHERE id=?", (s["project_id"],)) or {}
        colors = json.loads(proj.get("design_colors") or "[]") or [proj.get("color") or "#FF6B00"]
        wide = ((db.one("SELECT format FROM ideas WHERE id=?", (iid,)) or {}).get("format") == "long")
        qa = explainer.make(explainer.localized_scenes(s), None, VIDEO_DIR / f"check{iid}.mp4", brand.accent(colors, proj.get("color")),
                            s["lang"], s["voiceover"], wide=wide, title=s.get("title") or "",
                            guide=bool(db.get_setting("guide", True)), detail=_detail(), check_only=True)
    except Exception as e:
        return True, str(e)[:100]   # kontrolu sa nepodarilo urobiť: rozhodne až kontrola po zložení
    return bool((qa or {}).get("ok")), "; ".join((qa or {}).get("why") or [])[:200]


def _mp_fix(iid, why):
    """Neprešlo pre slabý, prázdny alebo prekrývajúci sa obraz: tie scény dostanú nový obraz (1 lacné AI volanie) a kontrola sa zopakuje."""
    if not any(w in (why or "") for w in ("Slabý obraz", "Prázdna scéna", "Prekrývanie", "Stroj bez presného modelu")):
        return False, why
    s = db.one("SELECT id FROM scripts WHERE idea_id=? AND is_source=1", (iid,))
    try:
        n = explainer.strengthen(s["id"], why) if s else 0
    except Exception as e:
        MPROD["log"].append(f"nápad {iid}: silnejší obraz zlyhal ({str(e)[:100]})")
        return False, why
    if not n:
        return False, why
    ok, why2 = _mp_precheck(iid)
    MPROD["log"].append(f"nápad {iid}: {n} scén dostalo silnejší obraz, kontrola {'prešla' if ok else 'stále nie: ' + why2[:120]}")
    return ok, why2


_MP_TL = threading.local()


def _noai():
    return bool(getattr(_MP_TL, "noai", False))


def _mp_long(slot, tried):
    from . import monthplan
    pid, iid = slot["pid"], slot["idea"]
    tried |= set(db.get_setting("month_plan_bad", []) or [])
    for _ in range(10):
        if MPROD["stop"] or (len(MPROD["failed"].get(str(pid), [])) >= 10 and str(pid) not in MPROD["first"]):
            return None   # kanál, ktorému nič neprešlo: bez vhodného obrazu sa nevyrába (Oliver: radšej nerobiť)
        have = db.one("""SELECT v.status FROM videos v JOIN scripts s ON s.id=v.script_id WHERE s.idea_id=?
                         ORDER BY v.status='ready' DESC LIMIT 1""", (iid,)) if iid else None
        if have and have["status"] == "ready" and iid not in tried:   # už vyrobené (napr. pred reštartom appky)
            tried.add(iid)
            return iid
        if iid in tried or have:   # téma už išla (náhrada inde / neprešla kontrolou)
            iid = 0
        if iid and _noai() and not db.one("SELECT id FROM scripts WHERE idea_id=? AND is_source=1", (iid,)):
            iid = 0   # bez scenára: za oknom zásoby sa AI nepoužíva, vezmi tému s hotovým scenárom
        if not iid:
            cand = [r for r in monthplan._longs(pid) if r["id"] not in tried and r["has_script"]   # len hotové scenáre (bez AI)
                    and monthplan._cover(r["title"] or "")[0] != "gap"]
            if not cand and _noai():
                return None
            if not cand:   # 16.11.: kanál bez hotového scenára (napr. Borders, Flags) by ostal na 0: vezmi tému bez scenára (1 lacné AI volanie)
                cand = [r for r in monthplan._longs(pid) if r["id"] not in tried and monthplan._cover(r["title"] or "")[0] != "gap"][:3]
            cand.sort(key=lambda r: (monthplan._cover(r["title"] or "")[0] != "model", not r["has_script"], -r["score"]))
            if not cand:
                return None
            iid = cand[0]["id"]
        tried.add(iid)
        try:
            if not db.one("SELECT id FROM scripts WHERE idea_id=? AND is_source=1", (iid,)):
                content.run_task("scripts", {"idea_ids": [iid]})
            ok, why = _mp_precheck(iid)
            if not ok and not _noai():
                ok, why = _mp_fix(iid, why)
            if not ok:   # obraz by neprešiel: nevyrába sa, ide ďalšia téma
                bad = db.get_setting("month_plan_bad", []) or []
                db.set_setting("month_plan_bad", sorted(set(bad) | {iid}))   # plán ju už neponúkne
                MPROD["failed"].setdefault(str(pid), []).append({"idea": iid, "why": "kontrola vopred: " + why})
                MPROD["log"].append(f"kanál {pid}: dlhé {iid} vopred neprešlo ({why})")
                iid = 0
                continue
            r = idea_produce_first(iid, {})
            if _mp_ok(r):
                return iid
            why = "; ".join((r.get("qa") or {}).get("why") or [])[:200]
        except Exception as e:
            why = str(e)[:200]
        MPROD["failed"].setdefault(str(pid), []).append({"idea": iid, "why": why})
        MPROD["log"].append(f"kanál {pid}: dlhé {iid} neprešlo ({why})")
        iid = 0
    return None


def _mp_short(pid, lid):
    from . import monthplan
    for attempt in range(3):
        if MPROD["stop"]:
            return False
        kids = monthplan._children(lid)
        if _noai():
            kids = [k for k in kids if k["has_script"]]
            if not kids:
                return False
        if not kids:
            if attempt == 2:
                return False
            try:
                content.run_task("teasers", {"idea_id": lid, "count": 3})
            except Exception as e:
                MPROD["log"].append(f"kanál {pid}: krátke z {lid} sa nepodarili ({str(e)[:120]})")
                return False
            continue
        k = kids[0]
        try:
            if not k["has_script"]:
                content.run_task("scripts", {"idea_ids": [k["id"]]})
            try:   # 18.11.: starý dlhší scenár Shorts skráti na 25-30 s (lacný model, pár desiatok slov)
                content.shorten_short(k["id"])
            except Exception as e:
                MPROD["log"].append(f"kanál {pid}: skrátenie krátkeho {k['id']}: {str(e)[:100]}")
            ok, why = _mp_precheck(k["id"])
            if not ok and not _noai():
                ok, why = _mp_fix(k["id"], why)
            if not ok:   # slabý obraz sa nevyrába (ušetrí hodinu skladania), ďalšie krátke z toho istého dlhého
                db.run("UPDATE ideas SET status='rejected' WHERE id=?", (k["id"],))
                MPROD["log"].append(f"kanál {pid}: krátke {k['id']} vopred neprešlo ({why})")
                continue
            r = idea_produce_first(k["id"], {})
            if _mp_ok(r):
                return True
            why = "; ".join(((r or {}).get("qa") or {}).get("why") or [])[:200]
            MPROD["log"].append(f"kanál {pid}: krátke {k['id']} neprešlo kontrolou ({why})")
        except Exception as e:
            MPROD["log"].append(f"kanál {pid}: krátke {k['id']}: {str(e)[:120]}")
    return False


def _mp_mark(lock, pid, date, long=0, short=False):
    with lock:
        made = db.get_setting("month_plan_made", {}) or {}
        m = made.setdefault(f"{pid}:{date}", {"long": 0, "shorts": 0})
        if long:
            m["long"] = long
        if short:
            m["shorts"] = int(m.get("shorts") or 0) + 1
        db.set_setting("month_plan_made", made)


def _mp_run(workers, until):
    from . import monthplan
    plan = monthplan.get()
    made = db.get_setting("month_plan_made", {}) or {}   # čo už je vyrobené (prežije reštart appky)
    tasks = []   # (dátum, 0=dlhé/1=krátke, poradie, slot)
    beyond = bool((db.get_setting("month_plan_job") or {}).get("scripted_beyond"))
    # 2.12.2026 (Oliver): výroba len na kanáloch, ktoré idú (focus_projects); ostatné sú pozastavené,
    # ich plán a už hotové videá ostávajú a zverejnia sa podľa plánu. Prázdne = všetky kanály.
    focus = {int(x) for x in (db.get_setting("focus_projects", []) or [])}
    for p in plan["projects"]:
        if focus and int(p["id"]) not in focus:
            continue
        slot = None
        for d in p["days"]:
            noai = bool(until and d["date"] > until)
            if noai and not beyond:
                break
            if d.get("long"):
                m = made.get(f"{p['id']}:{d['date']}") or {}
                slot = {"pid": p["id"], "idea": d["long"]["idea_id"], "state": "wait", "final": 0, "date": d["date"],
                        "skip": int(m.get("shorts") or 0), "noai": noai}
                if m.get("long"):
                    slot.update(state="ok", final=m["long"])
                else:
                    tasks.append((d["date"], 0, p["id"], slot))
            if d.get("short") and slot:
                if slot["skip"]:
                    slot["skip"] -= 1
                else:
                    tasks.append((d["date"], 1, p["id"], slot))
    tasks.sort(key=lambda t: t[:3])
    lock, tried = threading.Lock(), {}
    MPROD.update(running=True, stop=False, total=len(tasks), left=len(tasks))

    def take():
        with lock:
            for n, t in enumerate(tasks):
                if t[1] == 0 or t[3]["state"] in ("ok", "bad"):
                    if t[1] == 0:
                        t[3]["state"] = "busy"
                    return tasks.pop(n)
            return "wait" if tasks else None

    def work():
        while not MPROD["stop"] and not MPROD.get("drain"):  # drain = čaká sa na aktualizáciu: dokonči rozrobené, nové nezačínaj
            t = take()
            if t is None:
                return
            if t == "wait":
                time.sleep(15)
                continue
            date, kind, pid, slot = t
            MPROD["step"].append(f"{date} kanál {pid} {'dlhé' if kind == 0 else 'krátke'}")
            _MP_TL.noai = bool(slot.get("noai"))   # 18.11.: za oknom zásoby len hotové scenáre, bez AI
            try:
                if kind == 0:
                    fin = _mp_long(slot, tried.setdefault(pid, set()))
                    slot["final"], slot["state"] = fin or 0, "ok" if fin else "bad"
                    if fin:
                        MPROD["done"]["long"] += 1
                        MPROD["first"].setdefault(str(pid), date)
                        _mp_mark(lock, pid, slot["date"], long=fin)
                elif slot["state"] == "ok" and _mp_short(pid, slot["final"]):
                    MPROD["done"]["short"] += 1
                    _mp_mark(lock, pid, slot["date"], short=True)
                if MPROD.get("publish") and slot["state"] == "ok":   # hotové video hneď do plánu zverejnenia
                    try:
                        from . import planner
                        planner.plan_week([pid], 3)
                    except Exception as e:
                        MPROD["log"].append(f"plánovanie kanála {pid}: {str(e)[:120]}")
            except Exception as e:
                MPROD["log"].append(f"{date} kanál {pid}: {str(e)[:150]}")
                if kind == 0:
                    slot["state"] = "bad"
            finally:
                MPROD["left"] = len(tasks)
                MPROD["step"] = [x for x in MPROD["step"] if not x.startswith(f"{date} kanál {pid} ")]

    try:
        ths = [threading.Thread(target=work, daemon=True) for _ in range(max(1, min(6, workers)))]
        for th in ths:
            th.start()
            time.sleep(5)
        for th in ths:
            th.join()
    finally:
        MPROD["running"] = False
        job = db.get_setting("month_plan_job") or {}
        if job.get("ahead") and not MPROD.get("stop") and not MPROD.get("drain"):
            # 17.11.: výroba stále drží zásobu N dní dopredu: o hodinu sa sama spustí znova s posunutým koncom
            def _again():
                time.sleep(3600)
                j = db.get_setting("month_plan_job")
                if j and j.get("ahead") and not MPROD["running"]:
                    _mp_start(j)
            threading.Thread(target=_again, daemon=True).start()
        elif not MPROD.get("drain"):  # dokončené alebo zastavené ručne; pri aktualizácii/páde ostáva zapísané a po štarte pokračuje
            db.set_setting("month_plan_job", None)
        MPROD["log"].append(f"{dt_now()} koniec: {MPROD['done']['long']} dlhých, {MPROD['done']['short']} krátkych")


@app.post("/api/month-plan/produce")
def month_plan_produce(data: dict = Body(default={})):
    """Vyrobí videá v poradí mesačného plánu (s kontrolou obrazu). Nič nenahráva ani neplánuje."""
    if MPROD["running"]:
        return {"running": True}
    if data.get("reset_bad"):   # po oprave kontroly: témy zamietnuté vopred sa skúsia znova
        db.set_setting("month_plan_bad", [])
    _mp_start(data)
    return {"started": True}


def _mp_start(data):
    """Spustí mesačnú výrobu a zapíše si ju, aby po reštarte appky (aktualizácia, pád, reštart Macu) pokračovala sama."""
    if MPROD["running"]:
        return
    try:   # 17.11.: počet videí naraz riadi nastavenie render_parallel (rovnaké pre skladanie aj výrobu)
        par = max(1, min(6, int(db.get_setting("render_parallel", 4) or 4)))
    except Exception:
        par = 4
    job = {"workers": max(int(data.get("workers") or 3), par), "until": data.get("until") or "", "publish": bool(data.get("publish"))}
    if data.get("ahead"):   # stála zásoba: koniec = dnes + ahead dní (prepočíta sa pri každom spustení)
        import datetime as _dt
        job["ahead"] = max(1, min(30, int(data["ahead"])))
        job["until"] = (_dt.date.today() + _dt.timedelta(days=job["ahead"])).isoformat()
    if data.get("scripted_beyond"):   # za oknom ahead sa skladajú aj ďalšie videá, ale len z hotových scenárov (bez AI)
        job["scripted_beyond"] = True
    db.set_setting("month_plan_job", job)
    MPROD.update(running=True, log=[], done={"long": 0, "short": 0}, failed={}, first={}, step=[], publish=job["publish"])
    threading.Thread(target=_mp_run, args=(job["workers"], job["until"]), daemon=True).start()


def _kill_orphans():
    """17.11.: po reštarte appky ostávali bežať jej staré pomocné procesy (skladanie videa s prehliadačom a ffmpeg,
    lokálny hlas). Ich výsledok už nikto nečaká, len brali Macu asi 5 jadier.
    Pri štarte ich ukončí (len tie, ktorým rodič zanikol, ppid 1)."""
    import signal
    import subprocess as sp
    marks = ("tts_local.py",)   # skladanie videa (render_child) sa nezastavuje: nová appka ho prevezme
    try:
        out = sp.run(["ps", "-Ao", "pid=,ppid=,pgid=,command="], capture_output=True, text=True, timeout=20, stdin=sp.DEVNULL).stdout
    except Exception:
        return
    me = os.getpid()
    for line in out.splitlines():
        parts = line.split(None, 3)
        if len(parts) < 4 or not parts[0].isdigit():
            continue
        pid, ppid, pgid, cmd = int(parts[0]), parts[1], int(parts[2]), parts[3]
        old_render = "app.render_child" in cmd and "render_jobs" not in cmd   # starý spôsob skladania: nová appka ho neprevezme
        if ppid != "1" or pid == me or not (old_render or any(m in cmd for m in marks)):
            continue
        try:
            if pgid == pid:      # vlastná skupina (start_new_session): zastaví aj prehliadač a ffmpeg pod ním
                os.killpg(pgid, signal.SIGTERM)
            else:
                os.kill(pid, signal.SIGTERM)
        except Exception:
            pass
    # potomkovia zabitých (prehliadač, ffmpeg), ktorí po smrti rodiča tiež ostali na ppid 1
    time.sleep(5)
    try:
        out = sp.run(["ps", "-Ao", "pid=,ppid=,command="], capture_output=True, text=True, timeout=20, stdin=sp.DEVNULL).stdout
    except Exception:
        return
    for line in out.splitlines():
        parts = line.split(None, 2)
        if len(parts) < 3 or parts[1] != "1":
            continue
        if ("chrome-headless-shell" in parts[2] and "ms-playwright" in parts[2]) or any(m in parts[2] for m in marks):
            try:
                os.kill(int(parts[0]), signal.SIGKILL)
            except Exception:
                pass


def _rerender_resume():
    try:
        left = db.get_setting("rerender_todo", []) or []
        if left and not _RERENDER["running"]:
            sids = sorted({r["script_id"] for r in db.q("SELECT script_id FROM videos WHERE id IN (%s)" % ",".join("?" * len(left)), tuple(left)) if r["script_id"]})
            if sids:
                rerender({"script_ids": sids})
    except Exception:
        pass


def _mp_autoresume():
    """Po štarte appky: rozbehnutá mesačná výroba pokračuje (čo už je vyrobené, si pamätá month_plan_made)."""
    import time as _t
    _t.sleep(120)
    job = db.get_setting("month_plan_job")
    if job is None and not db.get_setting("mp_resume_init", False):
        # prvý štart s touto verziou: výroba bežala pod starou verziou, ktorá si ju nezapisovala
        if db.get_setting("month_plan_made", {}):
            job = {"workers": 4, "until": "", "publish": True}
    db.set_setting("mp_resume_init", True)
    if job and not MPROD["running"]:
        _mp_start(job)
        MPROD["log"].append(f"{dt_now()} pokračujem po reštarte appky")
    _rerender_resume()   # 17.11.: rozrobené prerábanie videí pokračuje samo


def _drain(on):
    """Pred aktualizáciou: výroba dokončí rozrobené a nové nezačne. Keď sa aktualizácia nekoná, pustí ju ďalej."""
    for st in (MPROD, PROD, SCRIPTS, _RERENDER, brainrot.STATE):
        st["drain"] = bool(on)
    if not on:
        job = db.get_setting("month_plan_job")
        if job and not MPROD["running"]:
            _mp_start(job)
        _rerender_resume()


@app.get("/api/month-plan/produce")
def month_plan_produce_status():
    return {k: v for k, v in MPROD.items()} | {"log": MPROD["log"][-30:]}


@app.post("/api/month-plan/produce/stop")
def month_plan_produce_stop():
    MPROD["stop"] = True
    db.set_setting("month_plan_job", None)
    return {"ok": True}


@app.get("/api/models/demand")
def models_demand(project_id: int = 0):
    """Ktoré nápady sa dajú vyrobiť s presným modelom a ktoré stroje chýbajú (podľa názvov čakajúcich nápadov)."""
    from . import auto_visual
    out = {"models": sorted(auto_visual.PRECISE - {"versus"}), "precise_only": _precise_only(), "projects": []}
    for p in db.q("SELECT id, name FROM projects" + (" WHERE id=?" if project_id else "") + " ORDER BY id", (project_id,) if project_id else ()):
        ready, missing, other = {}, {}, 0
        for r in db.q("""SELECT i.id, i.title, i.hook, i.angle, COALESCE(i.format,'short') fmt FROM ideas i WHERE i.project_id=?
                         AND i.status IN ('new','approved','scripted')
                         AND NOT EXISTS (SELECT 1 FROM videos v JOIN scripts s ON s.id=v.script_id WHERE s.idea_id=i.id)""", (p["id"],)):
            m = _idea_model(r)
            if m:
                k = ready.setdefault(m, {"short": 0, "long": 0})
                k["long" if r["fmt"] == "long" else "short"] += 1
                continue
            hit = auto_visual.find(r["title"] or "")
            if hit:
                missing[hit[0]] = missing.get(hit[0], 0) + 1
            else:
                other += 1
        if ready or missing or other:
            out["projects"].append({"id": p["id"], "name": p["name"], "ready": ready, "ready_total": sum(v["short"] + v["long"] for v in ready.values()),
                                    "missing": dict(sorted(missing.items(), key=lambda kv: -kv[1])), "no_machine": other})
    return out


def _long_target(c):
    """Koľko hotových dlhých videí má projekt mať v zásobe: long za deň × days_ahead, pri long_every (každý N-tý deň) N-krát menej."""
    per, ahead = int(c.get("long") or 0), max(1, int(c.get("days_ahead") or 2))
    every = max(1, int(c.get("long_every") or 1))
    return 0 if not per else max(1, -(-per * ahead // every))


def _render_prescripted(pid, c=None):
    """Zloží jedno dlhé video z vopred napísaného scenára a Shorts z jeho vopred napísaných scenárov. Bez nového scenára.
    21.12.: len keď chýba zásoba (predtým sa skladali všetky hotové scenáre v každom kole a míňal sa limit)."""
    if c is not None and _prod_supply(pid, "long") >= _long_target(c):
        return 0
    rows = _prescripted(pid)
    if not rows:
        return 0
    iid = rows[0]["id"]
    _PRE_BUSY.add(iid)  # už sa skladá (nech ho nevezme iný pracovník)
    db.run("UPDATE ideas SET ahead=2 WHERE id=?", (iid,))
    made = 0
    PROD["step"] = "Skladám dlhé video z hotového scenára"
    try:
        idea_produce_first(iid, {})
        made += 1
    except Exception as e:
        _PRE_FAIL[iid] = _PRE_FAIL.get(iid, 0) + 1
        PROD["log"].append(f"nápad {iid}: {e}")
        return 0
    finally:
        _PRE_BUSY.discard(iid)
    for t in db.q("""SELECT i.id FROM ideas i WHERE i.parent_id=? AND EXISTS (SELECT 1 FROM scripts s WHERE s.idea_id=i.id AND s.is_source=1)
                     AND NOT EXISTS (SELECT 1 FROM videos v JOIN scripts s2 ON s2.id=v.script_id WHERE s2.idea_id=i.id)""", (iid,)):
        PROD["step"] = "Skladám Shorts z hotových scenárov"
        try:
            idea_produce_first(t["id"], {})
            made += 1
        except Exception as e:
            PROD["log"].append(f"nápad {t['id']}: {e}")
    return made


def _prod_plan(pid, made):
    from . import planner
    r = planner.plan_week([pid])
    PROD["log"].append(f"{dt_now()} projekt {pid}: {made} nových videí, naplánovaných {r['created']}")


SCRIPTS = {"running": False, "written": 0, "step": "", "pause_until": 0, "log": []}
_refill_lock = threading.Lock()


def _script_need(pid, c):
    per, ahead = int(c.get("long") or 0), max(1, int(c.get("days_ahead") or 2))
    return per * ahead - _prod_supply(pid, "long") - len(_prescripted(pid))


def _script_one(pid, c):
    """Napíše vopred jeden scenár dlhého videa + scenáre jeho Shorts (bez skladania videa). Vráti True, ak niečo napísal."""
    ms = int(c.get("min_score") or 0)
    ids, _ = _prod_pick(pid, "long", 1, ms)
    rk = f"{dt_now()[:6]}:{pid}"
    with _refill_lock:
        tries = SCRIPTS.setdefault("refills", {}).get(rk, 0)
        if not ids and tries < int(nightly.cfg().get("idea_refills") or 8):
            SCRIPTS["refills"][rk] = tries + 1
        else:
            tries = -1
    if not ids and tries >= 0:  # nápady s dosť vysokým hodnotením došli: vymysli ďalšie (jedno volanie AI)
        SCRIPTS["step"] = f"Vymýšľam nápady (projekt {pid})"
        before = {r["id"] for r in db.q("SELECT id FROM ideas WHERE project_id=?", (pid,))}
        content.run_task("ideas", {"project_id": pid, "count": 10, "format": "long"})
        for r in db.q("SELECT id, score FROM ideas WHERE project_id=?", (pid,)):
            if r["id"] not in before and (r["score"] or 0) >= max(7, ms):
                db.run("UPDATE ideas SET status='approved' WHERE id=?", (r["id"],))
        ids, _ = _prod_pick(pid, "long", 1, ms)
    if not ids:
        if tries < 0:  # dnes už vymýšľať nebudeme: projekt preskakuj do zajtra
            SCRIPTS.setdefault("empty", {})[rk] = True
        return False
    iid = ids[0]
    db.run("UPDATE ideas SET ahead=1 WHERE id=?", (iid,))
    make_scripts({"idea_ids": [iid]})
    if not db.one("SELECT id FROM scripts WHERE idea_id=? AND is_source=1", (iid,)):
        db.run("UPDATE ideas SET ahead=0 WHERE id=?", (iid,))
        return False
    if c.get("from_long") and int(c.get("short") or 0):
        k = max(1, round(int(c["short"]) / max(1, int(c.get("long") or 1))))
        idea_teasers(iid, {"count": k, "produce": False})
    SCRIPTS["written"] += 1
    return True


def _script_ahead_loop():
    """Píše scenáre do zásoby súbežne (night.script_workers), kým má každý projekt scenáre na days_ahead dní.
    Spotrebúva len limit Claude; skladanie videí ide zvlášť v dennej výrobe."""
    import time as _t
    _t.sleep(120)
    lock = threading.Lock()
    busy = set()

    def worker():
        while True:
            try:
                n = int(nightly.cfg().get("script_workers") or 0)
                cfg = db.get_setting("auto_produce", {}) or {}
                if not n or db.get_setting("paused", False) or _t.time() < SCRIPTS["pause_until"] or SCRIPTS.get("drain"):
                    _t.sleep(60)
                    continue
                pick = None
                with lock:
                    best = None
                    for pid_s, c in cfg.items():
                        pid = int(pid_s)
                        if pid in busy or not int(c.get("long") or 0) or SCRIPTS.get("empty", {}).get(f"{dt_now()[:6]}:{pid}"):
                            continue
                        need = _script_need(pid, c)
                        if need > 0 and (best is None or need > best[0]):
                            best = (need, pid, c)
                    if best:
                        pick = best
                        busy.add(best[1])
                if not pick:
                    SCRIPTS["step"] = "Zásoba scenárov je plná"
                    _t.sleep(300)
                    continue
                try:
                    SCRIPTS["running"] = True
                    SCRIPTS["step"] = f"Píšem scenáre (projekt {pick[1]})"
                    _script_one(pick[1], pick[2])
                except ai.NeedManual:
                    SCRIPTS["pause_until"] = _t.time() + 3600
                except Exception as e:
                    msg = str(e)
                    SCRIPTS["log"] = (SCRIPTS["log"] + [f"{dt_now()} projekt {pick[1]}: {msg[:200]}"])[-20:]
                    if any(w in msg.lower() for w in ("limit", "rate", "429", "overloaded", "usage")):
                        SCRIPTS["pause_until"] = _t.time() + 900  # limit Claude: chvíľu počkaj
                finally:
                    with lock:
                        busy.discard(pick[1])
                        SCRIPTS["running"] = bool(busy)
            except Exception as e:
                print("scenáre do zásoby:", e)
                _t.sleep(60)

    started = 0
    while True:
        want = min(30, int(nightly.cfg().get("script_workers") or 0))
        while started < want:  # pracovníci sa len pridávajú (zníženie sa prejaví po reštarte)
            threading.Thread(target=worker, daemon=True).start()
            started += 1
            _t.sleep(5)
        _t.sleep(60)


def _prod_project(pid_s, c):
    """Jeden projekt v jednom kole dennej výroby."""
    pid, ahead = int(pid_s), max(1, int(c.get("days_ahead") or 2))
    last = db.q("""SELECT status FROM videos WHERE project_id=? AND script_id IS NOT NULL
                   AND created_at > datetime('now','localtime','-1 day') ORDER BY id DESC LIMIT 3""", (pid,))
    if len(last) == 3 and all(r["status"] == "hold" for r in last):
        # tri videá po sebe neprešli kontrolou: ďalšie scenáre by len míňali AI, projekt dnes stojí
        PROD["log"].append(f"projekt {pid}: posledné 3 videá neprešli kontrolou pred zverejnením, výroba pre tento projekt dnes stojí")
        return
    made = _render_prescripted(pid, c)
    if made:
        _prod_plan(pid, made)
        return
    from_long = bool(c.get("from_long")) and int(c.get("long") or 0) > 0
    for fmt in (("long", "short") if from_long else ("short", "long")):
        per = int(c.get(fmt) or 0)
        if not per:
            continue
        need = min(per, (_long_target(c) if fmt == "long" else per * ahead) - _prod_supply(pid, fmt))
        if need <= 0:
            continue
        idealoop.ensure(pid, fmt)   # čerstvé nápady zo skutočných vecí (len keď je kolobeh zapnutý a kanál žiadny nemá)
        ids, left = _prod_pick(pid, fmt, need, int(c.get('min_score') or 0))
        rk = f"{dt_now()[:6]}:{pid}"
        if _precise_only() and not _machine_project(pid):
            PROD["log"].append(f"projekt {pid}: nemá témy s presným modelom, výroba ho zatiaľ preskakuje")
            continue
        if left < per * 3 and not c.get("no_ideas") and PROD.setdefault("refills", {}).get(rk, 0) < 6:  # zásoba nápadov dochádza: doplň ju jedným volaním (max 6x denne)
            PROD["refills"][rk] = PROD["refills"].get(rk, 0) + 1
            PROD["step"] = "Dopĺňam nápady"
            try:
                before = {r["id"] for r in db.q("SELECT id FROM ideas WHERE project_id=?", (pid,))}
                content.run_task("ideas", dict({"project_id": pid, "count": 20 if fmt == "short" else 8, "format": fmt},
                                               **({"focus": _models_focus(pid)} if _precise_only() else {})))
                content.approve_new(pid, before, max(7, int(c.get("min_score") or 0)), 3 if fmt == "short" else 0)
                ids, left = _prod_pick(pid, fmt, need, int(c.get('min_score') or 0))
            except Exception as e:
                PROD["log"].append(f"nápady: {e}")
        if ids and fmt == "short":
            PROD["step"] = "Píšem scenáre krátkych videí"
            make_scripts({"idea_ids": ids})
        for i in ids:
            if fmt == "long":
                PROD["step"] = "Píšem scenár dlhého videa"
                make_scripts({"idea_ids": [i]})
            if not db.one("SELECT id FROM scripts WHERE idea_id=? AND is_source=1", (i,)):
                continue
            PROD["step"] = f"Robím {'dlhé' if fmt == 'long' else 'krátke'} video"
            try:
                idea_produce_first(i, {})
                made += 1
                if fmt == "long" and from_long and int(c.get("short") or 0):
                    PROD["step"] = "Robím Shorts z dlhého videa"
                    k = max(1, round(int(c["short"]) / int(c["long"])))
                    made += idea_teasers(i, {"count": k, "produce": True}).get("videos", 0)
            except Exception as e:
                PROD["log"].append(f"nápad {i}: {e}")
                db.run("UPDATE ideas SET status='new' WHERE id=?", (i,))  # nech sa na ňom výroba nezasekne
    if made:
        from . import planner
        r = planner.plan_week([pid])
        PROD["log"].append(f"{dt_now()} projekt {pid}: {made} nových videí, naplánovaných {r['created']}")


def _long_today():
    """Dlhé videá vyrobené dnes + dnes napísané dlhé scenáre, ktoré ešte video nemajú (21.12.: predtým len scenáre,
    takže strop max_long_day neplatil na videá z vopred napísaných scenárov)."""
    made = db.one("""SELECT COUNT(DISTINCT s.idea_id) n FROM videos v JOIN scripts s ON s.id=v.script_id JOIN ideas i ON i.id=s.idea_id
                     WHERE i.format='long' AND v.created_at >= date('now','localtime')""")["n"]
    pending = db.one("""SELECT COUNT(*) n FROM scripts s JOIN ideas i ON i.id=s.idea_id WHERE s.is_source=1
                     AND i.format='long' AND s.created_at >= date('now','localtime')
                     AND NOT EXISTS (SELECT 1 FROM videos v JOIN scripts s2 ON s2.id=v.script_id WHERE s2.idea_id=i.id)""")["n"]
    return made + pending


def _prod_resume(cfg):
    """Dokončí, čo prerušil spánok alebo reštart: scenár bez videa, dlhé video bez Shorts."""
    for pid_s, c in cfg.items():
        if not nightly.in_window():
            return
        for r in db.q("""SELECT i.id, COALESCE(i.format,'short') fmt FROM ideas i JOIN scripts s ON s.idea_id=i.id AND s.is_source=1
                         WHERE i.project_id=? AND s.created_at > datetime('now','localtime','-3 days')
                         AND COALESCE(i.ahead,0)=0 AND NOT EXISTS (SELECT 1 FROM ideas pa WHERE pa.id=i.parent_id AND COALESCE(pa.ahead,0)>0)
                         AND NOT EXISTS (SELECT 1 FROM videos v JOIN scripts s2 ON s2.id=v.script_id WHERE s2.idea_id=i.id)
                         ORDER BY i.id""", (int(pid_s),)):
            if r["id"] in PROD["resumed"]:
                continue  # každé len raz za beh appky, nech sa chyba neopakuje dookola
            PROD["resumed"].add(r["id"])
            PROD["step"] = "Dokončujem prerušené video"
            try:
                idea_produce_first(r["id"], {})
            except Exception as e:
                PROD["log"].append(f"dokončenie {r['id']}: {e}")
                continue
        if bool(c.get("from_long")) and int(c.get("short") or 0) and int(c.get("long") or 0):
            k = max(1, round(int(c["short"]) / int(c["long"])))
            for r in db.q("""SELECT i.id FROM ideas i WHERE i.project_id=? AND i.format='long'
                             AND EXISTS (SELECT 1 FROM videos v JOIN scripts s ON s.id=v.script_id WHERE s.idea_id=i.id
                                         AND v.created_at > datetime('now','localtime','-3 days'))
                             AND NOT EXISTS (SELECT 1 FROM ideas t WHERE t.parent_id=i.id)""", (int(pid_s),)):
                if -r["id"] in PROD["resumed"]:
                    continue
                PROD["resumed"].add(-r["id"])
                PROD["step"] = "Dokončujem Shorts z dlhého videa"
                try:
                    idea_teasers(r["id"], {"count": k, "produce": True})
                except Exception as e:
                    PROD["log"].append(f"Shorts {r['id']}: {e}")


def dt_now():
    import datetime as _d
    return _d.datetime.now().strftime("%d.%m. %H:%M")


def _local_voice_setup():
    """Raz: projekty, ktoré sú len po anglicky, dostanú lokálny hlas (Oliver 14.11.: Xplained lokálne, ostatné jazyky Google).
    Model hlasu sa stiahne na pozadí; kým nie je, hovorí doterajší hlas."""
    if not db.get_setting("local_voice_set", False):
        for p in db.q("SELECT id, languages, voices FROM projects"):
            try:
                langs, v = json.loads(p["languages"] or "[]"), json.loads(p.get("voices") or "{}")
            except Exception:
                continue
            if langs == ["en"] and not str(v.get("en") or "").startswith(("local:", "edge:")):
                v["en"] = "local:am_michael"
                db.run("UPDATE projects SET voices=? WHERE id=?", (json.dumps(v), p["id"]))
        db.set_setting("local_voice_set", True)
    if any("local:" in (p.get("voices") or "") for p in db.q("SELECT voices FROM projects")):
        voices.local_ensure()


def _autostart_setup():
    """Mac: appka sa zapne sama po prihlásení (po reštarte Macu). Vypína sa nastavením autostart = false."""
    if sys.platform != "darwin" or os.environ.get("SM_NO_BROWSER") != "1":
        return  # len appka spustená ikonkou na Macu (nie ručne z Terminálu ani na inom systéme)
    f = Path.home() / "Library/LaunchAgents/sk.n2n.socialmanager.plist"
    if not db.get_setting("autostart", True):
        f.unlink(missing_ok=True)
        return
    from xml.sax.saxutils import escape
    run = db.BASE_DIR / "mac" / "run.sh"
    body = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>sk.n2n.socialmanager</string>
<key>ProgramArguments</key><array><string>/bin/bash</string><string>{escape(str(run))}</string></array>
<key>RunAtLoad</key><true/>
<key>StandardOutPath</key><string>{escape(str(db.DATA_DIR / "spustanie.log"))}</string>
<key>StandardErrorPath</key><string>{escape(str(db.DATA_DIR / "spustanie.log"))}</string>
</dict></plist>
"""
    if not f.exists() or f.read_text(encoding="utf-8") != body:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body, encoding="utf-8")


# ---------- Denné krátke video v štýle kino na každom kanáli (3.12.2026, Oliver: „aby dnes na každom kanáli vyšli takéto videá“) ----------
# Nezávisí od dlhých videí ani od presných modelov: každý kanál s YouTube účtom dostane na dnes (a večer aj na zajtra) jedno krátke.
# Berie najprv hotové scenáre (najlacnejšie: len kreslenie na lacnom modeli), potom schválené nápady, až nakoniec si vypýta nové nápady.
KDAILY = {"running": False, "log": [], "done": 0, "fail": 0, "step": [], "last": ""}


def _kd_cfg():
    c = db.get_setting("kino_daily", {}) or {}
    return {"on": c.get("on", True), "hour": int(c.get("hour", 16)), "projects": c.get("projects") or [], "match": c.get("match", "xplained"),
            "workers": int(c.get("workers", 3)),
            # 5.12.2026 (Oliver): najlepšie kanály dostanú 2 krátke denne (druhé o hour2), slabé sa z "projects" vynechajú
            "twice": c.get("twice") or [], "hour2": int(c.get("hour2", int(c.get("hour", 16)) + 3))}


def _kd_accounts(cfg):
    out = []
    for a in db.q("SELECT a.id, a.project_id, a.lang, p.name FROM accounts a JOIN projects p ON p.id=a.project_id WHERE a.platform='youtube' AND COALESCE(p.grp,'')!='Brainrot'"):
        if (a["project_id"] in cfg["projects"]) if cfg["projects"] else (cfg["match"] in (a["name"] or "").lower()):
            out.append(a)
    return out


def _kd_count(aid, day):
    """Koľko kino krátkych má účet na daný deň. Dlhé video ani zastavený príspevok (hold) sa neráta,
    inak kanál ostane bez krátkeho (23.12.2026: takto chýbalo na 17 kanáloch)."""
    return db.one("""SELECT COUNT(*) n FROM posts p JOIN videos v ON v.id=p.video_id
                     LEFT JOIN scripts s ON s.id=v.script_id LEFT JOIN ideas i ON i.id=s.idea_id
                     WHERE p.account_id=? AND substr(p.scheduled_at,1,10)=? AND p.status NOT IN ('failed','cancelled','hold')
                     AND COALESCE(i.format,'short')!='long' AND v.qa LIKE '%"style": "kino"%'""", (aid, day))["n"]


def _kd_need(a, cfg):
    return 2 if a["project_id"] in cfg["twice"] else 1


def _kd_has(aid, day, need=1):
    return _kd_count(aid, day) >= need


TEASERS_PER_LONG = 3


def _kd_teaser(pid, aid, used):
    """Krátke ako návnada na dlhé video (Oliver 4.12.): kúsok z najnovšieho dlhého kino videa, ktoré je na tomto kanáli
    (zverejnené alebo naplánované). 0 = nie je z čoho."""
    try:
        lg = db.one("""SELECT i.id FROM ideas i JOIN scripts s ON s.idea_id=i.id JOIN videos v ON v.script_id=s.id JOIN posts p ON p.video_id=v.id
                       WHERE i.project_id=? AND i.format='long' AND p.account_id=? AND p.status NOT IN ('failed','cancelled','hold')
                       AND v.qa LIKE '%"style": "kino"%' AND substr(COALESCE(p.scheduled_at,''),1,10) <= date('now','localtime','+1 day')
                       ORDER BY p.id DESC LIMIT 1""", (pid, aid))
        if not lg:
            return 0
        # Oliver 21.12.: dlhé video a k nemu 3 krátke, potom ďalšie dlhé; po 3 krátkych z neho sa už neberie
        made = db.one("""SELECT COUNT(DISTINCT i.id) n FROM ideas i JOIN scripts s ON s.idea_id=i.id JOIN videos v ON v.script_id=s.id
                         JOIN posts p ON p.video_id=v.id WHERE i.parent_id=? AND p.account_id=? AND p.status!='failed'""", (lg["id"], aid))["n"]
        if made >= TEASERS_PER_LONG:
            return 0
        q = ("SELECT i.id FROM ideas i WHERE i.project_id=? AND i.parent_id=? AND COALESCE(i.format,'short')!='long' AND i.status NOT IN ('rejected') AND "
             + used + " ORDER BY i.id LIMIT 1")
        r = db.one(q, (pid, lg["id"], aid))
        if not r and (db.one("SELECT COUNT(*) n FROM ideas WHERE parent_id=?", (lg["id"],)) or {}).get("n", 0) < 6:
            content.run_task("teasers", {"idea_id": lg["id"], "count": 3})
            r = db.one(q, (pid, lg["id"], aid))
        if not r:
            return 0
        if not db.one("SELECT 1 x FROM scripts WHERE idea_id=? AND is_source=1", (r["id"],)):
            content.run_task("scripts", {"idea_ids": [r["id"]]})
        return r["id"]
    except Exception as e:
        print("kino_daily: návnada na dlhé video:", e)
        return 0


def _kd_posted_titles(aid):
    """Názvy videí, ktoré na účte už vyšli alebo sú naplánované (12.12.2026: rovnaký názov 1-2 dni po prvom mal ~0 pozretí)."""
    rows = db.q("""SELECT COALESCE(v.title,'') vt, COALESCE(i.title,'') it FROM posts p JOIN videos v ON v.id=p.video_id
                   LEFT JOIN scripts s ON s.id=v.script_id LEFT JOIN ideas i ON i.id=s.idea_id
                   WHERE p.account_id=? AND p.status!='failed'""", (aid,))
    return [t for r in rows for t in (r["vt"], r["it"]) if t]


def _kd_title_dup(aid, iid, titles=None):
    """True, keď nápad má rovnaký alebo takmer rovnaký názov ako video, ktoré na účte už vyšlo. Takýto nápad sa zamietne."""
    r = db.one("SELECT title FROM ideas WHERE id=?", (iid,))
    if not r or not content.title_seen(r["title"], _kd_posted_titles(aid) if titles is None else titles):
        return False
    db.run("UPDATE ideas SET status='rejected' WHERE id=? AND status!='done'", (iid,))
    return True


def _kd_pick(pid, aid):
    """Vráti (nápad, hotové kino video alebo 0). Poradie: hotové kino video bez termínu > scenár s hlasom > scenár > schválený nápad > nové nápady.
    12.12.2026: nápad s názvom, ktorý na kanáli už vyšiel (zdvojené návnady), sa preskočí a zamietne."""
    used = """NOT EXISTS (SELECT 1 FROM posts p JOIN videos v ON v.id=p.video_id JOIN scripts s2 ON s2.id=v.script_id
                          WHERE s2.idea_id=i.id AND p.account_id=? AND p.status!='failed')"""
    base = "FROM ideas i WHERE i.project_id=? AND COALESCE(i.format,'short')!='long' AND i.status NOT IN ('rejected') AND (i.due_date IS NULL OR i.due_date='') AND " + used
    titles = _kd_posted_titles(aid)

    def first(rows):
        for x in rows:
            if not _kd_title_dup(aid, x["id"], titles):
                return x
        return None

    ready = """SELECT i.id, v.id vid FROM ideas i JOIN scripts s ON s.idea_id=i.id JOIN videos v ON v.script_id=s.id
                  WHERE i.project_id=? AND COALESCE(i.format,'short')!='long' AND i.status NOT IN ('rejected') AND v.status='ready' AND COALESCE(v.removed,0)=0 AND v.qa LIKE '%"style": "kino"%'
                  AND NOT EXISTS (SELECT 1 FROM posts p WHERE p.video_id=v.id AND p.status!='failed') AND """ + used
    # Oliver 21.12.: najprv 3 krátke z posledného dlhého videa kanála (dlhé -> 3 krátke -> ďalšie dlhé), až potom zásoba
    for _ in range(3):
        t = _kd_teaser(pid, aid, used)
        if not t or not _kd_title_dup(aid, t, titles):
            break
    if t:
        r = db.one(ready + " AND i.id=? ORDER BY v.id DESC LIMIT 1", (pid, aid, t))
        return t, (r["vid"] if r else 0)
    r = first(db.q(ready + " ORDER BY v.id LIMIT 200", (pid, aid)))
    if r:
        return r["id"], r["vid"]
    if idealoop.active(pid):   # 28.12.2026: nápad z kolobehu má prednosť pred starou zásobou scenárov
        idealoop.ensure(pid, "short")
        r = first(db.q("SELECT i.id " + base + """ AND i.source='loop' AND i.status='approved'
                   AND NOT EXISTS (SELECT 1 FROM scripts s WHERE s.idea_id=i.id) ORDER BY i.id LIMIT 20""", (pid, aid)))
        if r:
            content.run_task("scripts", {"idea_ids": [r["id"]]})
            return r["id"], 0
    r = first(db.q("SELECT i.id " + base + """ AND EXISTS (SELECT 1 FROM scripts s WHERE s.idea_id=i.id AND s.is_source=1)
               ORDER BY (SELECT MAX(s.voice_path!='') FROM scripts s WHERE s.idea_id=i.id) DESC, COALESCE(i.score,0) DESC, i.id DESC LIMIT 200""", (pid, aid)))
    if r:
        return r["id"], 0
    for attempt in range(2):
        r = first(db.q("SELECT i.id " + base + " AND i.status='approved' ORDER BY COALESCE(i.score,0) DESC, i.id LIMIT 200", (pid, aid)))
        if r:
            content.run_task("scripts", {"idea_ids": [r["id"]]})
            return r["id"], 0
        if attempt:
            break
        before = {x["id"] for x in db.q("SELECT id FROM ideas WHERE project_id=?", (pid,))}
        content.run_task("ideas", {"project_id": pid, "count": 12, "format": "short"})
        content.approve_new(pid, before)
    return 0, 0


def _kd_one(a, day, cfg, slot=0):
    """Jedno kino krátke pre účet na daný deň (slot 1 = druhé video dňa o hour2). Vráti True, keď je naplánované."""
    import datetime as _dt
    import random
    pid, aid = a["project_id"], a["id"]
    if _kd_has(aid, day, slot + 1):
        return True
    for attempt in range(2):   # keď prvý nápad nevyjde v štýle kino, skúsi sa ešte jeden
        iid, vid = _kd_pick(pid, aid)
        if not iid:
            KDAILY["log"].append(f"{a['name']}: nie je z čoho vyrobiť krátke")
            return False
        if not vid:
            try:
                content.shorten_short(iid)
            except Exception:
                pass
            r = idea_produce_first(iid, {})
            if (r or {}).get("style") != "kino" or not ((r or {}).get("qa") or {}).get("ok"):
                KDAILY["log"].append(f"{a['name']}: nápad {iid} nevyšiel v novom štýle ({'; '.join((((r or {}).get('qa') or {}).get('why')) or [])[:120]})")
                db.run("UPDATE ideas SET status='rejected' WHERE id=? AND status!='done'", (iid,))
                continue
            vid = r["video_id"]
        now = _dt.datetime.now()
        when = _dt.datetime.combine(_dt.date.fromisoformat(day), _dt.time(min(23, cfg["hour2"] if slot else cfg["hour"]))) + _dt.timedelta(minutes=random.randint(0, 25))
        if when < now + _dt.timedelta(minutes=20):
            when = now + _dt.timedelta(minutes=25 + random.randint(0, 10))
        from . import planner
        db.run("INSERT INTO posts(video_id,account_id,scheduled_at,privacy,status) VALUES(?,?,?,?,?)",
               (vid, aid, when.strftime("%Y-%m-%d %H:%M:%S"), "public", planner.post_status(vid)))
        return True
    return False


def _kd_run():
    import datetime as _dt
    cfg = _kd_cfg()
    if KDAILY["running"] or not cfg["on"] or not kino.enabled() or db.get_setting("paused", False):
        return
    if not anim.available():   # 21.12.: bez prehliadača by kino videá skončili ako „hold“ a AI by sa míňala naprázdno
        anim.ensure_installed()
        KDAILY["log"] = (KDAILY["log"] + ["Chýba prehliadač na skladanie videí, doinštalovávam ho"])[-30:]
        return
    now = _dt.datetime.now()
    days = [now.date().isoformat()] if now.hour < 23 else []
    if now.hour >= 15:   # popoludní sa pripraví aj zajtrajšok, aby ráno nič nechýbalo
        days.append((now.date() + _dt.timedelta(days=1)).isoformat())
    todo = [(a, d, k) for d in days for k in (0, 1) for a in _kd_accounts(cfg) if k < _kd_need(a, cfg) and _kd_count(a["id"], d) <= k]   # najprv všetkým prvé, potom druhé
    if not todo:
        return
    KDAILY.update(running=True, done=0, fail=0, total=len(todo), log=KDAILY["log"][-30:])
    lock = threading.Lock()

    def work():
        while True:
            with lock:
                if not todo or db.get_setting("paused", False) or not _kd_cfg()["on"]:
                    return
                a, d, k = todo.pop(0)
            KDAILY["step"].append(a["name"])
            try:
                ok = _kd_one(a, d, cfg, k)
            except Exception as e:
                ok = False
                KDAILY["log"].append(f"{a['name']}: {str(e)[:150]}")
            finally:
                KDAILY["step"] = [x for x in KDAILY["step"] if x != a["name"]]
            KDAILY["done" if ok else "fail"] += 1

    try:
        ths = [threading.Thread(target=work, daemon=True) for _ in range(max(1, min(6, cfg["workers"])))]
        for th in ths:
            th.start()
            time.sleep(3)
        for th in ths:
            th.join()
    finally:
        KDAILY.update(running=False, last=dt_now())


def _kd_loop():
    time.sleep(120)
    while True:
        try:
            _kd_run()
        except Exception as e:
            print("denné kino krátke:", e)
        time.sleep(20 * 60)


@app.get("/api/kino/daily")
def kino_daily_status():
    import datetime as _dt
    cfg, day = _kd_cfg(), _dt.date.today().isoformat()
    accs = _kd_accounts(cfg)
    return {"cfg": cfg, "state": KDAILY, "channels": len(accs), "today": sum(1 for a in accs if _kd_has(a["id"], day, _kd_need(a, cfg))),
            "missing": [a["name"] for a in accs if not _kd_has(a["id"], day, _kd_need(a, cfg))]}


@app.post("/api/kino/daily/run")
def kino_daily_run():
    threading.Thread(target=_kd_run, daemon=True).start()
    return {"ok": True}


@app.post("/api/kino3d/test")
def kino3d_test(data: dict = Body(default={})):
    """Ukážka 3D videa zo scenára {script_id}: urobí len súbor, do videí ani do plánu nič nepridá.
    Zoznam záberov aj snímky ostanú, takže rovnaké video sa potom v appke zloží bez AI a bez vykresľovania. {install: true} najprv stiahne Blender."""
    T = kino3d.TEST
    if T["running"]:
        raise HTTPException(409, "Ukážka sa už robí")
    sid = int(data.get("script_id") or 0)
    s = db.one("SELECT * FROM scripts WHERE id=?", (sid,))
    if not s:
        raise HTTPException(404, "Scenár neexistuje")
    if not kino3d.python() and not data.get("install"):
        raise HTTPException(400, "Chýba Blender (install: true ho stiahne)")

    def work():
        T.update(running=True, step="pripravujem", error="", file="", script=sid)
        try:
            if not kino3d.install():
                raise RuntimeError("Blender sa nedá nainštalovať, chýba Python 3.13")
            if not s["voice_path"] or not Path(s["voice_path"]).exists() or voices.stale(s["voice_path"], s.get("voice_engine") or "", s["voiceover"], s["lang"]):
                script_voice(sid, {})
            q = db.one("SELECT * FROM scripts WHERE id=?", (sid,))
            pr = db.one("SELECT name, color, design_colors FROM projects WHERE id=?", (q["project_id"],)) or {}
            acc = brand.accent(json.loads(pr.get("design_colors") or "[]") or [pr.get("color") or "#FF6B00"], pr.get("color"))
            brand.use_font(q["project_id"], q["voiceover"] or "", letters_only=True)
            bo, lg = brand.opts(q["project_id"]), brand.video_logo(q["project_id"], dark_bg=True)
            out = kino3d.test_file(sid)
            if not kino3d.make(q, out, acc, pr.get("name") or "", brand.logo_data_uri(lg, 680, 176) if lg and bo["logo_corner"] else None, lambda x: T.update(step=x)):
                raise RuntimeError("3D video neprešlo kontrolou, podrobnosti sú v logu")
            audio.finish(out, q["voice_path"], kino.CUTS.pop(str(out), []), q["idea_id"], True, events=explainer.EVENTS.pop(str(out), None), long=False)
            T.update(file=f"/api/kino3d/file/{sid}", step="hotovo")
        except Exception as e:
            T.update(error=str(e)[:300], step="nepodarilo sa")
        finally:
            brand.clear_font()
            T["running"] = False
    threading.Thread(target=work, daemon=True).start()
    return {"ok": True}


@app.get("/api/kino3d")
def kino3d_status():
    return {"cfg": kino3d.cfg(), "blender": bool(kino3d.python()), "test": kino3d.TEST, "things": len(kino3d.library()), "own": len(kino3d.saved()), "google": cloud3d.status()}


def _google_page(body):
    return HTMLResponse('<!doctype html><html lang="sk"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Grafika od Googlu</title><style>'
                        'body{background:#000;color:#fff;font:18px/1.5 system-ui;max-width:560px;margin:12vh auto;padding:0 20px}a.b,button{display:inline-block;background:#FF6B00;color:#000;'
                        'font:600 18px system-ui;border:0;border-radius:10px;padding:12px 20px;text-decoration:none;cursor:pointer}input{width:100%;box-sizing:border-box;font:16px system-ui;'
                        'padding:12px;border-radius:10px;border:1px solid #555;background:#111;color:#fff;margin:8px 0 14px}</style><h1>Grafika od Googlu</h1>' + body)


@app.get("/api/kino3d/google")
def kino3d_google():
    """Stránka, kde Oliver raz povolí bezplatnú grafiku Google Colab."""
    if cloud3d.on():
        return _google_page("<p>Hotovo, grafika od Googlu je pripojená. Stránku môžeš zavrieť.</p>")
    try:
        url = cloud3d.login_start()
    except Exception as e:
        return _google_page(f"<p>Nepodarilo sa: {_esc(str(e)[:200])}</p>")
    if not url:
        return _google_page("<p>Hotovo, grafika od Googlu je pripojená. Stránku môžeš zavrieť.</p>")
    return _google_page(f'<p>1. Vyber Google účet, na ktorom <b>nie sú žiadne naše YouTube kanály</b> (teda nie firemný N2N ani ten s Brainrot kanálmi), a povoľ prístup. Google ti potom ukáže kód.</p><p>Google automatické vykresľovanie zadarmo výslovne nepovoľuje ani nezakazuje, preto radšej účet bez kanálov. Vždy použi len tento jeden.</p><p><a class="b" target="_blank" rel="noopener noreferrer" href="{_esc(url)}">Povoliť v Googli</a></p>'
                        '<form method="post"><p>2. Kód vlož sem:</p><input name="code" type="password" autocomplete="off" required><button>Pripojiť</button></form>')


@app.post("/api/kino3d/google")
def kino3d_google_code(request: Request, code: str = Form("")):
    if (request.headers.get("origin") or "").rstrip("/") != str(request.base_url).rstrip("/"):   # len zo stránky appky
        raise HTTPException(403, "Otvor stránku priamo v appke")
    try:
        cloud3d.login_finish(code)
    except Exception as e:
        return _google_page(f'<p>{_esc(str(e)[:200])}</p><p><a class="b" href="/api/kino3d/google">Skúsiť znova</a></p>')
    return _google_page("<p>Hotovo, grafika od Googlu je pripojená. Stránku môžeš zavrieť.</p>")


@app.get("/api/kino3d/file/{sid}")
def kino3d_file(sid: int):
    f = kino3d.test_file(sid)
    if not f.exists():
        raise HTTPException(404)
    return FileResponse(f, media_type="video/mp4")


def _produce_loop():
    import time as _t
    _t.sleep(90)
    while True:
        before = db.one("SELECT COUNT(*) n FROM videos")["n"]
        try:
            _produce_once()
        except Exception as e:
            print("denná výroba:", e)
        made = db.one("SELECT COUNT(*) n FROM videos")["n"] > before
        _t.sleep(15 if made else 300)  # kým je čo robiť, ďalšie kolo hneď


@app.post("/api/storage/clean")
def storage_clean():
    """Ručné upratanie (inak beží samo každých 30 minút)."""
    nightly.clean()
    return nightly.status()


@app.get("/api/produce")
def produce_status():
    return dict({k: v for k, v in PROD.items() if k not in ("resumed", "refills")}, config=db.get_setting("auto_produce", {}) or {},
                night=nightly.status(), scripts=dict(SCRIPTS, waiting=db.one(
                    """SELECT COUNT(*) n FROM ideas WHERE COALESCE(ahead,0)=1""")["n"]))


@app.post("/api/autopilot")
def autopilot(params: dict = Body(...)):
    import threading
    if AUTO["running"]:
        raise HTTPException(400, "Autopilot už beží")
    threading.Thread(target=_autopilot, args=(params,), daemon=True).start()
    return {"ok": True}


@app.get("/api/autopilot")
def autopilot_status():
    return AUTO


# ---------------- Videá ----------------
def _add_video(project_id, path, original, lang="", script=None):
    size = os.path.getsize(path)
    dur = media.duration(path)
    if not lang:
        lang = media.guess_lang(original)
    title = desc = tags = cap = ""
    sid = None
    if script:
        title, desc, tags, cap, sid = script["title"], script["description"], script["hashtags"], script["caption"], script["id"]
    else:
        title = Path(original).stem.replace("_", " ").replace("-", " ")[:90]
    return db.run("""INSERT INTO videos(project_id,lang,title,description,hashtags,caption,file_path,original_name,size,duration,script_id)
                     VALUES(?,?,?,?,?,?,?,?,?,?,?)""", (project_id, lang, title, desc, tags, cap, path, original, size, dur, sid))


@app.post("/api/videos/upload")
async def videos_upload(project_id: int = Form(...), lang: str = Form(""), files: list[UploadFile] = File(...)):
    ids = []
    for f in files:
        ext = Path(f.filename).suffix.lower()
        if ext not in VIDEO_EXT:
            continue
        dest = VIDEO_DIR / f"{datetime.now():%Y%m%d%H%M%S}_{secrets.token_hex(3)}{ext}"
        with open(dest, "wb") as out:
            while chunk := await f.read(1024 * 1024 * 8):
                out.write(chunk)
        ids.append(_add_video(project_id, str(dest), f.filename, lang))
    return {"created": len(ids)}


@app.post("/api/videos/import-folder")
def videos_import(data: dict = Body(...)):
    """Pridá všetky videá z priečinka (bez kopírovania - šetrí miesto). Jazyk uhádne z názvu, napr. video_de.mp4."""
    folder = Path(data["path"].strip().strip('"')).expanduser()
    if not folder.is_dir():
        raise HTTPException(400, "Priečinok neexistuje")
    dirs = set(db.get_setting("import_dirs", []))
    dirs.add(str(folder.resolve()))
    db.set_setting("import_dirs", sorted(dirs))
    existing = {r["file_path"] for r in db.q("SELECT file_path FROM videos")}
    n = 0
    for f in sorted(folder.rglob("*") if data.get("recursive", True) else folder.iterdir()):
        if f.suffix.lower() in VIDEO_EXT and str(f.resolve()) not in existing:
            # podpriečinok s názvom jazyka (napr. /de/) má prednosť
            lang = data.get("lang") or (f.parent.name.lower() if f.parent.name.lower() in languages.LANGUAGES else "")
            _add_video(int(data["project_id"]), str(f.resolve()), f.name, lang)
            n += 1
    return {"created": n}


@app.post("/api/videos/{vid}/release")
def video_release(vid: int):
    """Ručne pustí zadržané video (neprešlo kontrolou pred zverejnením) do plánovania."""
    db.run("UPDATE videos SET status='ready' WHERE id=? AND status='hold'", (vid,))
    return {"ok": True}


@app.post("/api/videos/{vid}/hold")
def video_hold(vid: int, data: dict = Body(default={})):
    """Zadrží hotové video (napr. skúšobné), aby ho plánovač nezobral; dôvod sa ukáže v knižnici."""
    why = str((data or {}).get("why") or "Zadržané ručne").strip()[:200]
    db.run("UPDATE videos SET status='hold', qa=? WHERE id=? AND status='ready'", (json.dumps({"ok": False, "why": [why]}, ensure_ascii=False), vid))
    return {"ok": True}


@app.get("/api/videos")
def videos(project_id: int = 0, lang: str = "", status: str = "", fmt: str = ""):
    sql = f"""SELECT v.*, (SELECT GROUP_CONCAT(a.platform || ':' || CASE WHEN {FUTURE} THEN 'future' ELSE p.status END) FROM posts p JOIN accounts a ON a.id=p.account_id
             WHERE p.video_id=v.id) posts, {db.fmt_sql('v')} fmt FROM videos v WHERE 1=1"""
    args = []
    if project_id:
        sql += " AND v.project_id=?"
        args.append(project_id)
    if lang:
        sql += " AND v.lang=?"
        args.append(lang)
    rows = db.q(sql + " ORDER BY v.id DESC", args)
    if fmt in ("short", "long"):
        rows = [r for r in rows if r["fmt"] == fmt]
    if status == "unposted":
        rows = [r for r in rows if not r["posts"]]
    return rows


# ---------- Popisky a hashtagy pre siete (bez AI) ----------
def _caption_preview(video):
    from . import captions
    out = {}
    for pl in captions.RULES:
        acc = db.one("SELECT * FROM accounts WHERE project_id=? AND platform=? AND lang=? AND country!='' ORDER BY id LIMIT 1",
                     (video.get("project_id"), pl, video.get("lang") or ""))
        b = captions.build(video, pl, acc)
        out[pl] = {"title": b["title"], "text": b["text"], "len": len(b["text"]), "visible": captions.RULES[pl]["hook"],
                   "country": (acc or {}).get("country") or ""}
    return out


@app.get("/api/videos/{vid}/captions")
def video_captions(vid: int):
    v = db.one("SELECT * FROM videos WHERE id=?", (vid,))
    if not v:
        raise HTTPException(404, "Video neexistuje")
    return _caption_preview(v)


@app.get("/api/scripts/{sid}/captions")
def script_captions(sid: int):
    s = db.one("SELECT * FROM scripts WHERE id=?", (sid,))
    if not s:
        raise HTTPException(404, "Scenár neexistuje")
    v = {k: s[k] for k in ("project_id", "lang", "title", "description", "hashtags", "caption")}
    v.update({"id": s["idea_id"] or 0, "script_id": sid})
    return _caption_preview(v)


@app.get("/api/projects/{pid}/hashtags")
def project_hashtags(pid: int):
    from . import captions
    p = db.one("SELECT * FROM projects WHERE id=?", (pid,)) or {}
    return {"bank": captions.bank(pid), "brand": captions.brand_tags(p) if p else []}


@app.post("/api/projects/{pid}/hashtags")
def project_hashtags_build(pid: int):
    from . import captions
    r = captions.build_bank(pid, force=True)
    return {**r, "bank": captions.bank(pid)}


@app.put("/api/videos/{vid}")
def video_update(vid: int, data: dict = Body(...)):
    for f in ("title", "description", "hashtags", "caption", "lang", "project_id"):
        if f in data:
            db.run(f"UPDATE videos SET {f}=? WHERE id=?", (data[f], vid))
    return {"ok": True}


@app.post("/api/videos/bulk")
def videos_bulk(data: dict = Body(...)):
    ids = data.get("ids", [])
    if data.get("action") == "delete":
        for i in ids:
            v = db.one("SELECT file_path FROM videos WHERE id=?", (i,))
            _yt_unplan("p.video_id=?", (i,))
            if v and str(Path(v["file_path"]).resolve()).startswith(str(VIDEO_DIR.resolve())):
                Path(v["file_path"]).unlink(missing_ok=True)
            db.run("DELETE FROM posts WHERE video_id=? AND status!='done'", (i,))
            db.run("DELETE FROM videos WHERE id=?", (i,))
    elif data.get("action") == "set":
        for i in ids:
            video_update(i, data.get("fields", {}))
    elif data.get("action") == "ai-meta":
        n = 0
        for i in ids:
            content.run_task("meta", {"video_id": i, "about": data.get("about", "")})
            n += 1
        return {"done": n}
    return {"ok": True}


# ---------------- Účty ----------------
@app.get("/api/accounts")
def accounts():
    import time as _t
    rows = db.q("SELECT a.id, a.platform, a.name, a.external_id, a.project_id, a.lang, a.country, a.tokens, p.name project_name "
                "FROM accounts a LEFT JOIN projects p ON p.id=a.project_id ORDER BY a.platform, a.name")
    for r in rows:
        try:
            r["broken"] = bool(json.loads(r["tokens"] or "{}").get("broken"))
        except Exception:
            r["broken"] = False
        exp = linkedin.expiry(r.pop("tokens")) if r["platform"] == "linkedin" else 0
        r["days_left"] = max(0, int((exp - _t.time()) / 86400)) if exp else None
        r["org"] = (r["external_id"] or "").startswith("urn:li:organization")
    return rows


@app.post("/api/connect-project")
def connect_project(data: dict = Body(...)):
    """Projekt, do ktorého pôjdu novo pripojené účty (stránka Účty a siete v projekte)."""
    pid = int(data.get("project_id") or 0)
    if pid and db.one("SELECT id FROM projects WHERE id=?", (pid,)):
        db.set_setting("connect_project", pid)
    return {"ok": True}


@app.put("/api/accounts/{aid}")
def account_update(aid: int, data: dict = Body(...)):
    if data.get("name"):
        db.run("UPDATE accounts SET name=? WHERE id=?", (data["name"], aid))
    if "project_id" in data:
        if data.get("project_id"):  # účet vždy patrí pod konkrétny projekt
            db.run("UPDATE accounts SET project_id=? WHERE id=?", (data["project_id"], aid))
    if "country" in data:
        c = (data.get("country") or "").upper()
        db.run("UPDATE accounts SET country=? WHERE id=?", (c, aid))
        cl = languages.COUNTRY_LANGS.get(c, [])
        cur = (db.one("SELECT lang FROM accounts WHERE id=?", (aid,)) or {}).get("lang", "")
        if cl and "lang" not in data and cur not in cl:  # krajina určí jazyk videí
            db.run("UPDATE accounts SET lang=? WHERE id=?", (cl[0], aid))
    if "lang" in data:
        db.run("UPDATE accounts SET lang=? WHERE id=?", (data.get("lang") or "", aid))
    return {"ok": True}


@app.delete("/api/accounts/{aid}")
def account_delete(aid: int):
    _yt_unplan("p.account_id=?", (aid,))
    db.run("DELETE FROM posts WHERE account_id=? AND status!='done'", (aid,))
    db.run("DELETE FROM accounts WHERE id=?", (aid,))
    return {"ok": True}


@app.post("/api/accounts/youtube/client")
async def yt_client(file: UploadFile = File(...)):
    try:
        data = json.loads((await file.read()).decode("utf-8"))
    except Exception:
        raise HTTPException(400, "Toto nie je JSON súbor z Google Cloud.")
    c = data.get("installed") or data.get("web")
    if not c or not c.get("client_id"):
        raise HTTPException(400, "V súbore chýba client_id - stiahni JSON OAuth klienta (typ Desktop app).")
    n = youtube.add_client(data)
    return {"ok": True, "projects": n}


@app.get("/api/accounts/youtube/connect")
def yt_connect(project_id: int = 0, lang: str = ""):
    st = "yt:" + secrets.token_urlsafe(12)
    idx = youtube.pick_client(project_id)
    _oauth_states[st] = {"project_id": project_id or None, "lang": lang, "client": idx}
    return RedirectResponse(youtube.auth_url(st, idx))


@app.get("/api/gdrive/connect")
def gdrive_connect():
    """Pripojenie Google Disku: kópie videí na pozretie (Social Manager/skupina/deň/Dlhé|Krátke)."""
    st = "gd:" + secrets.token_urlsafe(12)
    _oauth_states[st] = {}
    return RedirectResponse(gdrive.auth_url(st))


@app.get("/api/gdrive")
def gdrive_status():
    return {**gdrive.status(), "pending": len(gdrive.pending(500)) if gdrive.connected() else 0}


@app.post("/api/gdrive/sync")
def gdrive_sync_now():
    gdrive.sync_bg()
    return gdrive.status()


@app.post("/api/accounts/meta")
def meta_connect(data: dict = Body(...)):
    tok = (data.get("token") or "").strip()
    pid = data.get("project_id") or None
    if not tok:  # bez tokenu: použi uložený token a načítaj nové stránky a Instagramy
        for a in db.q("SELECT project_id, tokens FROM accounts WHERE platform='facebook' ORDER BY id"):
            tok = json.loads(a["tokens"] or "{}").get("user_token", "")
            if tok:
                pid = pid or a["project_id"]
                break
        if not tok:
            raise HTTPException(400, "Zatiaľ nie je uložený žiadny Meta token. Vlož ho do políčka.")
    ids = meta.connect(tok, pid, data.get("lang", ""))
    return {"created": len(ids)}


@app.post("/api/accounts/instagram")
def instagram_connect(data: dict = Body(...)):
    """Instagram bez Facebook stránky: token vygenerovaný pri účte v Meta appke (Instagram API, Unified login)."""
    pid = data.get("project_id") or None
    if not pid:
        raise HTTPException(400, "Vyber projekt, do ktorého Instagram patrí.")
    if not (data.get("token") or "").strip():
        raise HTTPException(400, "Vlož token z Meta appky.")
    # číslo účtu: niektoré tokeny z „Unified login“ neprezradia, ku ktorému Instagramu patria
    ig_id = str(data.get("ig_id") or (db.get_setting("ig_ids", {}) or {}).get(str(pid)) or "").strip()
    if ig_id and not ig_id.isdigit():
        raise HTTPException(400, "Číslo Instagram účtu môže mať len číslice.")
    aid = meta.connect_instagram(data["token"], int(pid), data.get("lang", ""), ig_id or None)
    return {"id": aid, "name": db.one("SELECT name FROM accounts WHERE id=?", (aid,))["name"]}


@app.post("/api/accounts/tiktok/creds")
def tt_creds(data: dict = Body(...)):
    db.set_setting("tt_client_key", data["client_key"].strip())
    db.set_setting("tt_client_secret", data["client_secret"].strip())
    if data.get("mode"):
        db.set_setting("tt_mode", data["mode"])
    return {"ok": True}


@app.post("/api/accounts/linkedin/creds")
def li_creds(data: dict = Body(...)):
    pre = "li_org_" if data.get("org") else "li_"
    db.set_setting(pre + "client_id", data["client_id"].strip())
    db.set_setting(pre + "client_secret", data["client_secret"].strip())
    return {"ok": True}


@app.get("/api/accounts/linkedin/connect")
def li_connect(project_id: int = 0, lang: str = "", org: int = 0):
    st = "li:" + secrets.token_urlsafe(12)
    _oauth_states[st] = {"project_id": project_id or None, "lang": lang, "org": bool(org)}
    return RedirectResponse(linkedin.auth_url(st, bool(org)))


@app.post("/api/accounts/ttb/creds")
def ttb_creds(data: dict = Body(...)):
    db.set_setting("ttb_app_id", data["app_id"].strip())
    db.set_setting("ttb_secret", data["secret"].strip())
    return {"ok": True}


@app.post("/api/accounts/ttb/verify_url")
def ttb_verify_url():
    """TikTok: overenie, že verejná adresa (tunel) patrí nám - inak TikTok video nestiahne (chyba 40002)."""
    return tiktok_business.verify_property()


@app.get("/api/accounts/ttb/connect")
def ttb_connect(project_id: int = 0, lang: str = ""):
    st = "ttb:" + secrets.token_urlsafe(12)
    _oauth_states[st] = {"project_id": project_id or None, "lang": lang}
    return RedirectResponse(tiktok_business.auth_url(st))


@app.post("/api/accounts/ttb/paste")
def ttb_paste(data: dict = Body(...)):
    """Ak presmerovanie nefunguje: vložíš adresu, na ktorej si skončil, a appka si z nej vezme kód."""
    import urllib.parse as up
    q = up.parse_qs(up.urlparse(data["url"].strip()).query)
    code = (q.get("auth_code") or q.get("code") or [""])[0]
    if not code:
        raise HTTPException(400, "V adrese nie je auth_code.")
    st = (q.get("state") or [""])[0]
    info = _oauth_states.pop(st, {})
    ids = tiktok_business.callback(code, info.get("project_id") or data.get("project_id"), info.get("lang", ""))
    return {"created": len(ids)}


@app.get("/api/accounts/tiktok/connect")
def tt_connect(project_id: int = 0, lang: str = ""):
    st = "tt:" + secrets.token_urlsafe(12)
    _oauth_states[st] = {"project_id": project_id or None, "lang": lang}
    return RedirectResponse(tiktok.auth_url(st))


# ---------------- Publikovanie ----------------
def _slots(start, times, per_day, days_skip=None):
    """Generuje časy publikovania: od 'start', v zadaných hodinách, max per_day za deň."""
    times = sorted(times)[:per_day] or ["18:00"]
    day = start.date()
    while True:
        for t in times:
            h, m = map(int, t.split(":"))
            dt = datetime.combine(day, datetime.min.time()).replace(hour=h, minute=m)
            if dt >= start:
                yield dt
        day += timedelta(days=1)


def _lang_ok(a, v):
    if a["platform"] == "linkedin" and linkedin.is_org(a) and not a["lang"]:
        # jedna firemná stránka pre všetky krajiny: idú len vybrané jazyky, nech sa stránka nezahltí
        return not v["lang"] or v["lang"] in linkedin.page_langs()
    return not a["lang"] or not v["lang"] or a["lang"] == v["lang"]


@app.post("/api/posts/schedule")
def schedule(data: dict = Body(...)):
    """Naplánuje veľa videí naraz. Každé video ide na účty svojho projektu a jazyka (alebo na vybrané účty)."""
    video_ids = data.get("video_ids", [])
    platforms = set(data.get("platforms") or ["youtube", "facebook", "instagram", "tiktok", "linkedin"])
    account_ids = data.get("account_ids") or []
    start = datetime.fromisoformat(data["start"]) if data.get("start") else datetime.now() + timedelta(minutes=1)
    times = data.get("times") or ["09:00", "13:00", "18:00"]
    per_day = int(data.get("per_day") or len(times))
    privacy = data.get("privacy", "public")
    immediately = data.get("now", False)
    status = "review" if db.get_setting("require_approval", True) and not data.get("approved") else "queued"
    all_acc = db.q("SELECT * FROM accounts")
    per_account = {}
    skipped = []
    for vid in video_ids:
        v = db.one("SELECT * FROM videos WHERE id=?", (vid,))
        if not v:
            continue
        if account_ids:
            targets = [a for a in all_acc if a["id"] in account_ids]
        else:
            targets = [a for a in all_acc if a["platform"] in platforms
                       and (not a["project_id"] or a["project_id"] == v["project_id"])
                       and _lang_ok(a, v)]
        if not targets:
            skipped.append(v["title"] or v["original_name"])
        for a in targets:
            per_account.setdefault(a["id"], []).append(vid)
    # pokračuj za posledným naplánovaným postom daného účtu, nech sa nenahromadia
    created = 0
    for aid, vids in per_account.items():
        last = db.one("SELECT MAX(scheduled_at) m FROM posts WHERE account_id=? AND status IN ('queued','review')", (aid,))["m"]
        st = start
        if last and not immediately and not data.get("start"):
            st = max(start, datetime.fromisoformat(last) + timedelta(minutes=1))
        gen = _slots(st, times, per_day)
        for vid in vids:
            jit = int(db.get_setting("jitter_min", 10) or 0)
            when = datetime.now() if immediately else next(gen) + timedelta(minutes=random.randint(0, jit) if jit else 0)
            db.run("INSERT INTO posts(video_id,account_id,scheduled_at,privacy,status) VALUES(?,?,?,?,?)",
                   (vid, aid, when.strftime("%Y-%m-%d %H:%M:%S"), privacy, status))
            created += 1
    return {"created": created, "skipped": skipped, "review": status == "review"}


# ---------------- Kontrola pred zverejnením ----------------
def _review_rows():
    return db.q(f"""SELECT p.id post_id, p.scheduled_at, a.platform, a.name account, v.id video_id, v.lang, v.title,
                          v.caption, v.hashtags, CASE WHEN COALESCE(v.removed,0)=1 AND COALESCE(v.preview_path,'')!='' THEN v.preview_path ELSE v.file_path END file_path,
                          v.project_id, v.original_name, s.idea_id, s.is_source, COALESCE(p.stash_id,'') stash_id, {db.fmt_sql('v')} fmt
                   FROM posts p JOIN videos v ON v.id=p.video_id JOIN accounts a ON a.id=p.account_id
                   LEFT JOIN scripts s ON s.id=v.script_id WHERE p.status='review' ORDER BY p.scheduled_at""")


@app.get("/api/review")
def review_list():
    """Na schválenie: zoskupené podľa nápadu (originál + všetky jazyky), aby sa schvaľovalo jedným klikom."""
    groups = {}
    for r in _review_rows():
        key = f"i{r['idea_id']}" if r["idea_id"] else f"v{r['video_id']}"
        g = groups.setdefault(key, {"key": key, "project_id": r["project_id"], "first": r["scheduled_at"], "fmt": r["fmt"],
                                    "langs": {}, "accounts": set(), "posts": 0, "platforms": set()})
        g["posts"] += 1
        g["accounts"].add(r["account"])
        g["platforms"].add(r["platform"])
        L = g["langs"].setdefault(r["lang"] or "-", {"lang": r["lang"], "video_id": r["video_id"], "title": r["title"] or r["original_name"],
                                                       "caption": r["caption"], "hashtags": r["hashtags"], "file": r["file_path"],
                                                       "source": bool(r["is_source"]), "posts": 0, "yt": ""})
        if r["stash_id"] and not L["yt"]:
            L["yt"] = f"https://studio.youtube.com/video/{r['stash_id']}/edit"
        L["posts"] += 1
    out = []
    for g in groups.values():
        langs = sorted(g["langs"].values(), key=lambda x: (not x["source"], x["lang"] or ""))
        out.append({"key": g["key"], "project_id": g["project_id"], "first": g["first"], "posts": g["posts"], "fmt": g["fmt"],
                    "accounts": len(g["accounts"]), "platforms": sorted(g["platforms"]), "langs": langs,
                    "title": langs[0]["title"]})
    return out


def _review_ids(keys):
    ids = []
    for r in _review_rows():
        key = f"i{r['idea_id']}" if r["idea_id"] else f"v{r['video_id']}"
        if keys == "all" or key in keys:
            ids.append(r["post_id"])
    return ids


@app.post("/api/review/approve")
def review_approve(data: dict = Body(...)):
    """Schváli a pustí von. Čo už malo byť zverejnené, pôjde hneď (rozložené po minútach)."""
    keys = data.get("keys")
    if keys != "all" and not (isinstance(keys, list) and keys):
        return {"approved": 0}  # prázdny výber neschváli nič (predtým schválil všetko)
    ids = _review_ids(keys)
    now = datetime.now()
    for i, pid in enumerate(ids):
        row = db.one("SELECT scheduled_at FROM posts WHERE id=?", (pid,))
        when = row["scheduled_at"]
        if datetime.fromisoformat(when) < now:
            when = (now + timedelta(minutes=i // 3, seconds=random.randint(0, 50))).strftime("%Y-%m-%d %H:%M:%S")
        db.run("UPDATE posts SET status='queued', scheduled_at=? WHERE id=?", (when, pid))
    return {"approved": len(ids)}


@app.post("/api/review/reject")
def review_reject(data: dict = Body(...)):
    """Vráti na úpravu: zruší naplánovanie (videá ostanú, po oprave ich naplánuješ znova)."""
    ids = _review_ids(data.get("keys") or [])
    for pid in ids:
        r = db.one("SELECT p.stash_id, p.account_id FROM posts p WHERE p.id=?", (pid,))
        if r and r["stash_id"]:  # súkromne odložené na YouTube: zmazať, nech tam nestraší
            try:
                acc = db.one("SELECT * FROM accounts WHERE id=?", (r["account_id"],))
                youtube.delete_video(acc, r["stash_id"])
            except Exception as e:
                print("YouTube zmazanie:", e)
        db.run("DELETE FROM posts WHERE id=?", (pid,))
    return {"rejected": len(ids)}


@app.get("/api/posts")
def posts(status: str = "", limit: int = 1000, project_id: int = 0):
    where = "1=1"
    args = ()
    if status == "queued":   # naplánované = čaká v appke alebo už leží na sieti s časom zverejnenia
        where = f"(p.status='queued' OR {FUTURE})"
    elif status == "done":   # zverejnené = naozaj verejné (čas zverejnenia už prešiel)
        where = f"(p.status='done' AND NOT {FUTURE})"
    elif status:
        where = "p.status=?"
        args = (status,)
    if project_id:  # len tento projekt: inak by pri veľa kanáloch staršie zverejnené videá vypadli za hranicu zoznamu
        where += " AND v.project_id=?"
        args += (int(project_id),)
    return _posts(where, "p.scheduled_at DESC" if status in ("done", "failed") else "p.scheduled_at", limit, args)


@app.post("/api/posts/mark-hold")
def posts_mark_hold(data: dict = Body(...)):
    """Len v appke: posty (napr. staré videá, ktoré už niekto ručne prepol na súkromné) dostanú stav 'hold',
    aby neblokovali miesta v pláne. Na YouTube sa nič nemení. Pôvodný stav sa zapamätá v posts_hold."""
    keep = db.get_setting("posts_hold", {}) or {}
    n, errors = 0, []
    for i in data.get("ids") or []:
        p = db.one("SELECT p.*, a.platform FROM posts p JOIN accounts a ON a.id=p.account_id WHERE p.id=?", (int(i),))
        if p and p["status"] != "hold":
            if data.get("unschedule") and p["status"] == "done" and p["platform"] == "youtube" and (p["external_id"] or p["stash_id"]):
                try:   # zruší plán zverejnenia na YouTube (video ostane súkromné), ako hold-all
                    youtube.unschedule(db.one("SELECT * FROM accounts WHERE id=?", (p["account_id"],)), p["external_id"] or p["stash_id"])
                    if not p["stash_id"]:
                        db.run("UPDATE posts SET stash_id=? WHERE id=?", (p["external_id"], p["id"]))
                except Exception as e:
                    errors.append([p["id"], str(e)[:200]])
                    continue
            keep[str(p["id"])] = p["status"]
            db.run("UPDATE posts SET status='hold', updated_at=? WHERE id=?", (scheduler.now_str(), p["id"]))
            n += 1
    db.set_setting("posts_hold", keep)
    return {"held": n, "errors": errors}


@app.post("/api/posts/hold-all")
def posts_hold_all(data: dict = Body(default={})):
    """Zastaví všetko, čo ešte nie je verejné: posty dostanú stav 'hold' (pôvodný sa zapamätá v posts_hold) a
    videám s nastaveným publishAt na YouTube sa plán zruší, ostanú súkromné. Nič sa nemaže. project_ids voliteľne."""
    now = scheduler.now_str()
    ids = data.get("project_ids") or []
    rows = db.q("""SELECT p.*, a.platform, v.project_id vpid FROM posts p JOIN accounts a ON a.id=p.account_id
                   JOIN videos v ON v.id=p.video_id WHERE p.status IN ('review','queued','failed')
                   OR (p.status='done' AND p.scheduled_at>?)""", (now,))
    keep = db.get_setting("posts_hold", {}) or {}
    held, unsched, errors = 0, 0, []
    for p in rows:
        if ids and p["vpid"] not in ids:
            continue
        if p["status"] == "done" and p["platform"] == "youtube" and (p["external_id"] or p["stash_id"]):
            acc = db.one("SELECT * FROM accounts WHERE id=?", (p["account_id"],))
            try:
                youtube.unschedule(acc, p["external_id"] or p["stash_id"])
                unsched += 1
                if not p["stash_id"]:
                    db.run("UPDATE posts SET stash_id=? WHERE id=?", (p["external_id"], p["id"]))
            except Exception as e:
                errors.append([p["id"], str(e)[:200]])
                continue
        keep[str(p["id"])] = p["status"]
        db.run("UPDATE posts SET status='hold', updated_at=? WHERE id=?", (now, p["id"]))
        held += 1
    db.set_setting("posts_hold", keep)
    return {"held": held, "unscheduled": unsched, "errors": errors}


@app.post("/api/posts/{pid}/retry")
def post_retry(pid: int):
    db.run("UPDATE posts SET status='queued', attempts=0, error='', scheduled_at=? WHERE id=?",
           (scheduler.now_str(), pid))
    return {"ok": True}


@app.post("/api/posts/{pid}/move")
def post_move(pid: int, data: dict = Body(...)):
    db.run("UPDATE posts SET scheduled_at=? WHERE id=? AND status='queued'",
           (datetime.fromisoformat(data["when"]).strftime("%Y-%m-%d %H:%M:%S"), pid))
    return {"ok": True}


@app.delete("/api/posts/{pid}")
def post_delete(pid: int):
    _yt_unplan("p.id=?", (pid,))
    db.run("DELETE FROM posts WHERE id=? AND status!='uploading'", (pid,))
    return {"ok": True}


@app.get("/api/yt-thumbs")
def yt_thumbs():
    """1.104.0: ktoré YouTube kanály prijímajú vlastné náhľady a ktoré nie (a prečo)."""
    st = db.get_setting("yt_thumb_state", {}) or {}
    return {"state": st, "fail": db.get_setting("yt_thumb_fail", {}) or {},
            "uploaded": len(db.get_setting("thumb2_up", []) or []),
            "blocked": sorted({v.get("name") or k for k, v in st.items() if v.get("ok") is False}),
            "ok": sorted({v.get("name") or k for k, v in st.items() if v.get("ok")})}


@app.get("/api/update")
def update_check():
    try:
        r = updater.check_github(apply=False)
    except Exception as e:
        r = {"error": str(e)}
    return dict(r, version=updater.version(), repo=db.get_setting("update_repo", "") or updater.DEFAULT_REPO)


_RSTAT = {"t": 0, "v": {}}


def _render_status():
    """Zaťaženie Macu pri skladaní videí. Pomalé zisťovanie pamäte a teploty (systémové príkazy) najviac raz za 30 s."""
    from . import explainer
    import time as _t
    if _t.time() - _RSTAT["t"] > 30:
        _RSTAT.update(v=_render_status_slow(), t=_t.time())
    return dict(_RSTAT["v"], active=explainer._lock.active, limit=explainer._lock.limit())


def _render_status_slow():
    from . import explainer
    out = {"active": explainer._lock.active, "limit": explainer._lock.limit(), "cpus": os.cpu_count()}
    try:
        out["load"] = [round(x, 2) for x in os.getloadavg()]
    except Exception:
        pass
    try:
        import subprocess as sp
        if sys.platform == "darwin":
            r = sp.run(["memory_pressure", "-Q"], capture_output=True, text=True, timeout=5, stdin=sp.DEVNULL).stdout
            m = re.search(r"(\d+)%", r)
            if m:
                out["mem_free_pct"] = int(m.group(1))
            t = sp.run(["pmset", "-g", "therm"], capture_output=True, text=True, timeout=5, stdin=sp.DEVNULL).stdout
            m = re.search(r"CPU_Speed_Limit\s*=\s*(\d+)", t)
            if m:
                out["cpu_speed_limit"] = int(m.group(1))
        else:
            mi = open("/proc/meminfo").read()
            tot = int(re.search(r"MemTotal:\s+(\d+)", mi).group(1)); av = int(re.search(r"MemAvailable:\s+(\d+)", mi).group(1))
            out["mem_free_pct"] = round(100 * av / tot)
    except Exception:
        pass
    return out


def _busy():
    """Čo nesmie prerušiť reštart. 17.11. (1.95.0): mesačná výroba a prerábanie sem nepatria: skladanie videa beží
    v samostatnom procese, ktorý reštart prežije, a po štarte si ho appka prevezme (výroba aj prerábanie pokračujú samy)."""
    return (any(not j.get("done") for j in list(JOBS.values())) or PROD["running"] or bool(scheduler.state.get("current"))
            or AUTO.get("running") or SCRIPTS["running"] or _remap_state["running"]
            or brand._fix_state["running"] or brainrot.STATE["running"])


_UPD_WAIT = {"on": False}


@app.post("/api/update/github")
def update_github(data: dict = Body(default={})):
    """17.11.: aktualizácia na požiadanie už nepreruší rozrobené videá. Keď appka niečo skladá, výroba dokončí
    rozrobené (nové nezačne), potom sa appka aktualizuje a reštartuje a výroba aj prerábanie pokračujú samy.
    {"now": true} = reštart hneď (len v núdzi)."""
    if data.get("now") or not _busy():
        r = updater.check_github(apply=True)
        if r.get("updated"):
            updater.restart()
        return r
    if _UPD_WAIT["on"]:
        return {"waiting": True, "note": "aktualizácia už čaká na dokončenie rozrobených videí"}
    _UPD_WAIT["on"] = True

    def wait_then_update():
        updated = False
        _drain(True)
        try:
            for _ in range(180 * 4):      # najviac 3 hodiny
                if not _busy():
                    break
                time.sleep(15)
            if not _busy():
                r = updater.check_github(apply=True)
                if r.get("updated"):
                    updated = True
                    updater.restart()
        except Exception as e:
            print("aktualizácia po dokončení:", e)
        finally:
            _UPD_WAIT["on"] = False
            if not updated:
                _drain(False)
    threading.Thread(target=wait_then_update, daemon=True).start()
    return {"waiting": True, "note": "aktualizácia sa nainštaluje hneď, ako sa dokončia rozrobené videá"}


@app.post("/api/update/zip")
async def update_zip(file: UploadFile = File(...)):
    try:
        ver = updater.apply_zip(await file.read())
    except Exception as e:
        raise HTTPException(400, str(e))
    updater.restart()
    return {"updated": ver}


# ---------------- Komentáre (samostatný modul) ----------------
from . import comments  # noqa: E402
app.include_router(comments.router)
from . import messages  # noqa: E402
app.include_router(messages.router)
from . import radar_api  # noqa: E402
app.include_router(radar_api.router)
from . import profiles  # noqa: E402
app.include_router(profiles.router)
from . import channel_seo  # noqa: E402
app.include_router(channel_seo.router)
app.include_router(brainrot.router)
from . import events  # noqa: E402
app.include_router(events.router)
from . import recipe as recipe_api  # noqa: E402
app.include_router(recipe_api.router)
app.include_router(story.router)
from . import dashboard as dash_page  # noqa: E402
app.include_router(dash_page.router)
from . import inspire  # noqa: E402
app.include_router(inspire.router)
from . import stories  # noqa: E402
app.include_router(stories.router)
from . import weather  # noqa: E402
app.include_router(weather.router)
from . import audio  # noqa: E402
app.include_router(audio.router)
try:
    if os.environ.get("SM_VERIFY") != "1":  # skúška novej verzie pred aktualizáciou nič nemení
        inspire.fix_refrigerant_name()   # „PROLINE R290“ nie je názov, R290 je chladivo (jednorazová oprava textov)
except Exception as _e:
    print("oprava R290:", _e)
try:
    if os.environ.get("SM_VERIFY") != "1":
        from . import cleanup
        cleanup.remove_old_paid_clips()   # 15.12.: zvyšky starej časti na platený clipping (jednorazovo)
except Exception as _e:
    print("upratanie:", _e)
app.include_router(brand.router)


def main():
    import sys
    import threading

    import faulthandler
    import logging
    import uvicorn
    log_path = db.DATA_DIR / "chyby.log"
    if log_path.exists() and log_path.stat().st_size > 2_000_000:
        log_path.write_text("")
    _crash = open(log_path, "a", buffering=1)
    faulthandler.enable(_crash)
    logging.basicConfig(filename=str(log_path), level=logging.WARNING, format="%(asctime)s %(name)s %(message)s")
    _default_hook = sys.excepthook

    def _hook(t, v, tb):
        logging.getLogger("app").error("Pád appky", exc_info=(t, v, tb))
        _default_hook(t, v, tb)
    sys.excepthook = _hook
    threading.excepthook = lambda a: logging.getLogger("app").error("Chyba vo vlákne", exc_info=(a.exc_type, a.exc_value, a.exc_traceback))
    # automatická aktualizácia pri spustení (ak je nastavený repozitár)
    if db.get_setting("auto_update", True) and os.environ.get("SM_SKIP_UPDATE") != "1":
        try:
            r = updater.check_github(apply=True)
            if r.get("updated"):
                print("Appka aktualizovaná na verziu", r["updated"], "- reštartujem…")
                sys.exit(3)
        except Exception as e:
            print("Aktualizáciu sa nepodarilo skontrolovať:", e)
    try:
        from . import anim
        anim.ensure_installed()  # animácie: Chromium sa stiahne raz na pozadí
    except Exception:
        pass
    try:
        inspire._db()
    except Exception:
        pass
    try:
        _local_voice_setup()  # anglické kanály hovoria lokálnym hlasom (zadarmo, bez limitu)
    except Exception as e:
        print("lokálny hlas:", e)
    try:
        from . import radar
        radar.start()  # trendy, konkurencia, čísla našich videí (na pozadí, bez AI)
    except Exception:
        pass
    updater.background_checker(_busy, drain=_drain,
                               user_active=lambda: time.time() - LAST_UI["t"] < 180)
    threading.Thread(target=_kill_orphans, daemon=True).start()
    _started = time.time()

    def _rj_cleanup():
        time.sleep(20 * 60)
        from . import explainer
        explainer.render_jobs_cleanup(_started)
    threading.Thread(target=_rj_cleanup, daemon=True).start()

    def _plan_refresh():
        """17.11.: mesačný plán sa prestavia sám každé 3 hodiny (nové modely, nové nápady, čo sa vyrobilo).
        Rovnaký začiatok a dĺžka plánu; vyrobené dni ostávajú na svojom mieste."""
        from . import monthplan
        time.sleep(300)
        while True:
            try:
                pl = db.get_setting("month_plan", {}) or {}
                if pl.get("start"):
                    monthplan.build(None, pl["start"], pl.get("days") or 30)
            except Exception as e:
                print("prestavanie plánu:", e)
            time.sleep(3 * 3600)
    threading.Thread(target=_plan_refresh, daemon=True).start()

    def _swap_loop():
        time.sleep(300)
        while True:
            try:
                if not _RERENDER.get("running") and not _RERENDER.get("drain"):
                    _rerender_resume()   # 19.11.: rozrobené prerábanie pokračuje, aj keď sa po reštarte samo nerozbehlo
                _swap_old_shorts()
                _pull_forward()
            except Exception as e:
                print("výmena krátkych:", e)
            time.sleep(20 * 60)
    threading.Thread(target=_swap_loop, daemon=True).start()
    threading.Thread(target=_mp_autoresume, daemon=True).start()
    threading.Thread(target=db.optimize, daemon=True).start()
    try:
        _autostart_setup()
    except Exception as e:
        print("automatický štart:", e)
    threading.Thread(target=_produce_loop, daemon=True).start()
    threading.Thread(target=_kd_loop, daemon=True).start()
    brainrot.start()   # skupina Brainrot: 5 krátkych denne na kanál (21.12.2026)
    threading.Thread(target=_script_ahead_loop, daemon=True).start()
    if os.environ.get("SM_NO_BROWSER") != "1":
        threading.Timer(1.5, lambda: webbrowser.open(f"http://localhost:{PORT}")).start()
    try:
        uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning", log_config=None)
    except BaseException as e:
        logging.getLogger("app").error("Server skončil: %r", e, exc_info=True)
        raise



# ---------- mapy dodatočne do hotových, ešte nenahratých videí (bez AI, bez nového hlasu) ----------
_remap_busy = threading.Lock()
_remap_state = {"running": False, "done": 0, "left": 0, "last": ""}


def _remap_pending(pid):
    done = set(db.get_setting(f"remap_done_{pid}", []) or [])
    rows = db.q("""SELECT v.* FROM videos v WHERE v.project_id=? AND v.script_id IS NOT NULL
                   AND NOT EXISTS (SELECT 1 FROM posts p WHERE p.video_id=v.id AND (COALESCE(p.stash_id,'')!=''
                        OR COALESCE(p.external_id,'')!='' OR p.status IN ('done','uploading')))""", (pid,))
    out = []
    for v in rows:
        if v["id"] in done or not v["file_path"] or not Path(v["file_path"]).exists():
            continue
        s = db.one("SELECT * FROM scripts WHERE id=?", (v["script_id"],))
        if not s or not s.get("voice_path") or not Path(s["voice_path"]).exists():
            continue
        try:
            scenes = json.loads(s["scenes"] or "[]")
            if any(explainer.board_of(sc).get("k") == "map" for sc in scenes):
                out.append(v)
        except Exception:
            pass
    return out


def remap(pids):
    """Na pozadí, po jednom: video sa zloží znova s mapami (rovnaký hlas a scenár), staré sa nahradí."""
    def run():
        if not _remap_busy.acquire(blocking=False):
            return
        _remap_state["running"] = True
        try:
            for pid in pids:
                for v in _remap_pending(pid):
                    if db.one("SELECT 1 FROM posts WHERE video_id=? AND (status='uploading' OR COALESCE(stash_id,'')!='')", (v["id"],)):
                        continue
                    try:
                        r = script_to_video(v["script_id"], {})
                        nv = db.one("SELECT * FROM videos WHERE id=?", (r["video_id"],))
                        old = Path(v["file_path"])
                        # nové video prevezme miesto starého (príspevky a plán ostanú)
                        db.run("UPDATE videos SET file_path=?, size=?, duration=? WHERE id=?", (nv["file_path"], nv["size"], nv["duration"], v["id"]))
                        db.run("DELETE FROM videos WHERE id=?", (nv["id"],))
                        for f in (old, old.with_suffix(".jpg")):
                            if f.exists() and str(f) != nv["file_path"]:
                                f.unlink()
                        _remap_state["done"] += 1
                        _remap_state["last"] = v.get("title") or ""
                    except Exception as e:
                        print("mapy do videa:", e)
                    db.set_setting(f"remap_done_{pid}", (db.get_setting(f"remap_done_{pid}", []) or []) + [v["id"]])
        finally:
            _remap_state["running"] = False
            _remap_busy.release()

    threading.Thread(target=run, daemon=True).start()


@app.post("/api/maps/remap")
def remap_api(data: dict = Body(default={})):
    """{"project_ids":[12,13], "dry": true} = len spočíta, koľko videí by dostalo mapy."""
    pids = [int(p) for p in data.get("project_ids", [])]
    left = {p: len(_remap_pending(p)) for p in pids}
    if not data.get("dry"):
        _remap_state["left"] = sum(left.values())
        remap(pids)
    return {"pending": left, "state": _remap_state}


@app.get("/api/maps/remap")
def remap_status():
    return _remap_state


if __name__ == "__main__":
    main()
