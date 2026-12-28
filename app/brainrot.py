"""Skupina Brainrot (Oliver 21.12.2026): kanály s vlastným formátom krátkych videí, 5 Shorts denne na kanál.

Projekt patrí sem, keď má skupinu „Brainrot“ a vyplnené pole format (meno modulu v app/formats/).
Kanál, ktorý ešte nemá Oliverovo áno na premenovanie, dostáva len skrytú zásobu (videá sa vyrobia, nič sa neplánuje).
Výroba ide po jednom videu, aby sa Mac nesekal. Nastavenie: settings „brainrot“."""
import datetime as dt
import json
import random
import secrets
import threading
import time
from pathlib import Path

from fastapi import APIRouter, Body

from . import anim, db, formats

router = APIRouter()
STATE = {"running": False, "log": [], "done": 0, "fail": 0, "step": "", "last": "",
         "drain": False}   # drain = čaká aktualizácia: rozrobené video sa dokončí, nové sa nezačne
DEFAULT = {"on": True, "per_day": 5, "hours": [9, 12, 15, 18, 21], "voice": "am_michael", "tempo": 1.3,
           "stock": 10, "publish": {}, "approved": {}}   # publish: {project_id: true} = smie sa plánovať na kanál; approved = ide von bez Kontroly


def cfg():
    c = dict(DEFAULT)
    c.update(db.get_setting("brainrot", {}) or {})
    return c


def _log(msg):
    STATE["log"] = (STATE["log"] + [f"{dt.datetime.now():%H:%M} {msg}"])[-40:]
    print("brainrot:", msg)


def projects():
    return [dict(p) for p in db.q("SELECT * FROM projects WHERE grp='Brainrot' AND COALESCE(format,'')!=''")]


def _style(p):
    return f"brainrot:{p['format']}"


def _account(pid):
    return db.one("SELECT * FROM accounts WHERE project_id=? AND platform='youtube' ORDER BY id LIMIT 1", (pid,))


def _count_day(aid, day, style):
    return db.one("""SELECT COUNT(*) n FROM posts p JOIN videos v ON v.id=p.video_id WHERE p.account_id=? AND substr(p.scheduled_at,1,10)=?
                     AND p.status NOT IN ('failed','cancelled') AND v.qa LIKE ?""", (aid, day, f'%"style": "{style}"%'))["n"]


def _stock(pid, style):
    """Hotové videá formátu, ktoré ešte nikde nie sú naplánované."""
    return db.q("""SELECT v.id FROM videos v WHERE v.project_id=? AND v.status='ready' AND v.qa LIKE ? AND COALESCE(v.removed,0)=0
                   AND NOT EXISTS (SELECT 1 FROM posts p WHERE p.video_id=v.id AND p.status NOT IN ('failed','cancelled')) ORDER BY v.id""",
                (pid, f'%"style": "{style}"%'))


_NO_IDEAS = {}   # projekt -> kedy najskôr znova pýtať nápady od AI


def _idea(p, mod):
    """Nepoužitý nápad projektu; keď sa minú, doplní ich formát (najprv SEED bez AI, potom ideas())."""
    q = """SELECT * FROM ideas i WHERE i.project_id=? AND COALESCE(i.format,'short')='short' AND i.status IN ('new','approved')
           AND NOT EXISTS (SELECT 1 FROM videos v WHERE v.project_id=i.project_id AND v.qa LIKE '%"idea": ' || i.id || ',%') ORDER BY i.id LIMIT 1"""
    r = db.one(q, (p["id"],))
    if r:
        return dict(r)
    have = {x["title"].strip().lower() for x in db.q("SELECT title FROM ideas WHERE project_id=?", (p["id"],))}
    new = [t for t in (getattr(mod, "SEED", []) or []) if t.strip().lower() not in have]
    if not new and hasattr(mod, "ideas") and time.time() > _NO_IDEAS.get(p["id"], 0):
        _NO_IDEAS[p["id"]] = time.time() + 2 * 3600   # keď AI nič použiteľné nedá alebo nejde internet, skúsiť znova až o 2 h
        new = [t for t in (mod.ideas(p, 20) or []) if t.strip().lower() not in have]
        if new:
            _NO_IDEAS.pop(p["id"], None)
    if not new and getattr(mod, "REPEAT", False):   # názvy sa minuli, ale obsah sa mení podľa id nápadu: pokračuje séria s číslom
        base = list(dict.fromkeys(t.strip() for t in mod.SEED))
        new = next((x for k in range(2, 500) if (x := [f"{t} #{k}" for t in base if f"{t} #{k}".lower() not in have])), [])
    for t in dict.fromkeys(t.strip() for t in new):   # generátor môže v jednej dávke zopakovať ten istý názov
        db.run("INSERT INTO ideas(project_id,title,format,status,why) VALUES(?,?,?,?,?)", (p["id"], t.strip(), "short", "approved", p["format"]))
    r = db.one(q, (p["id"],))
    return dict(r) if r else None


def make_one(p):
    """Vyrobí jedno video formátu projektu. Vráti id videa alebo 0."""
    mod = formats.get(p["format"])
    if not mod:
        _log(f"{p['name']}: neznámy formát {p['format']}")
        return 0
    idea = _idea(p, mod)
    if not idea:
        _log(f"{p['name']}: nie sú nápady")
        return 0
    c = cfg()
    out = db.MEDIA_DIR / "videos" / f"brainrot{p['id']}_{idea['id']}_{secrets.token_hex(3)}.mp4"
    STATE["step"] = f"{p['name']}: {idea['title'][:60]}"
    r = mod.make(idea, out, {"project": p, "voice": c["voice"], "tempo": float(c["tempo"])}) or {}
    if not out.exists():
        db.run("UPDATE ideas SET status='rejected' WHERE id=?", (idea["id"],))
        _log(f"{p['name']}: nápad {idea['id']} nevyšiel ({'; '.join(r.get('why') or [])[:120]})")
        return 0
    from . import media
    qa = {"ok": bool(r.get("ok")), "why": r.get("why") or [], "style": _style(p), "idea": idea["id"]}
    vid = db.run("""INSERT INTO videos(project_id,lang,title,description,hashtags,caption,file_path,original_name,size,duration,qa,status)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                 (p["id"], "en", (r.get("title") or idea["title"])[:100], r.get("description") or "", r.get("hashtags") or "", "",
                  str(out), out.name, out.stat().st_size, media.duration(out), json.dumps(qa, ensure_ascii=False), "ready" if qa["ok"] else "hold"))
    db.run("UPDATE ideas SET status='done' WHERE id=?", (idea["id"],))
    return vid if qa["ok"] else 0


def _schedule(vid, aid, day, hour, pid=0):
    now = dt.datetime.now()
    when = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(min(23, hour))) + dt.timedelta(minutes=random.randint(0, 25))
    if when < now + dt.timedelta(minutes=20):
        when = now + dt.timedelta(minutes=25 + random.randint(0, 10))
    free = cfg()["approved"].get(str(pid))   # len výslovne pustený Brainrot kanál ide bez Kontroly
    status = "review" if db.get_setting("require_approval", True) and not free else "queued"
    db.run("INSERT INTO posts(video_id,account_id,scheduled_at,privacy,status) VALUES(?,?,?,?,?)",
           (vid, aid, when.strftime("%Y-%m-%d %H:%M:%S"), "public", status))


def _todo():
    """Zoznam (projekt, deň, poradie) čo chýba. Zásoba do cfg.stock: kanál bez povolenia hocikedy, pustený kanál len v noci
    (22–8), aby cez deň plánoval z hotových videí a Mac nebrzdil zverejňovanie."""
    c, now, out, fill = cfg(), dt.datetime.now(), [], []
    days = [now.date().isoformat()] + ([(now.date() + dt.timedelta(days=1)).isoformat()] if now.hour >= 15 else [])
    for p in projects():
        acc = _account(p["id"])
        if acc and c["publish"].get(str(p["id"])):
            for d in days:
                have = _count_day(acc["id"], d, _style(p))
                hours = c["hours"][:c["per_day"]]
                for k in range(have, min(c["per_day"], len(hours))):
                    if d == days[0] and hours[k] < now.hour - 1:
                        continue   # zmeškaná hodina dnes: nedobiehať
                    out.append((p, d, hours[k], acc))
            if 8 <= now.hour < 22:
                continue
        if len(_stock(p["id"], _style(p))) < int(c["stock"]):
            fill.append((p, None, None, None))
    return out + fill


def run():
    c = cfg()
    if STATE["running"] or STATE["drain"] or not c["on"] or db.get_setting("paused", False):
        return
    todo = _todo()
    if not todo:
        return
    if not anim.available():   # 28.12.: bez prehliadača by sa nápady len zahodili ako nevydarené
        anim.ensure_installed()
        STATE["step"] = "Chýba prehliadač na skladanie videí, doinštalovávam ho"
        return
    STATE.update(running=True, done=0, fail=0)
    try:
        for p, day, hour, acc in todo:
            if STATE["drain"] or not cfg()["on"] or db.get_setting("paused", False):
                break
            try:
                if day:
                    st = _stock(p["id"], _style(p))
                    vid = st[0]["id"] if st else make_one(p)
                    if vid:
                        _schedule(vid, acc["id"], day, hour, p["id"])
                else:
                    vid = make_one(p)
                STATE["done" if vid else "fail"] += 1
            except Exception as e:
                STATE["fail"] += 1
                _log(f"{p['name']}: {str(e)[:160]}")
    finally:
        STATE.update(running=False, step="", last=f"{dt.datetime.now():%Y-%m-%d %H:%M}")


def loop():
    time.sleep(180)
    while True:
        try:
            run()
        except Exception as e:
            print("brainrot:", e)
        time.sleep(15 * 60)


def start():
    threading.Thread(target=loop, daemon=True).start()


@router.get("/api/brainrot")
def status():
    c = cfg()
    ps = []
    for p in projects():
        acc = _account(p["id"])
        ps.append({"id": p["id"], "name": p["name"], "format": p["format"], "publish": bool(c["publish"].get(str(p["id"]))),
                   "stock": len(_stock(p["id"], _style(p))),
                   "today": _count_day(acc["id"], dt.date.today().isoformat(), _style(p)) if acc else 0})
    return {"cfg": c, "state": STATE, "projects": ps, "formats": formats.names()}


@router.post("/api/brainrot")
def update(data: dict = Body(...)):
    c = db.get_setting("brainrot", {}) or {}
    for k in ("on", "per_day", "hours", "voice", "tempo", "stock", "publish", "approved"):
        if k in data:
            c[k] = data[k]
    db.set_setting("brainrot", c)
    return status()


@router.post("/api/brainrot/run")
def run_now():
    threading.Thread(target=run, daemon=True).start()
    return {"ok": True}


@router.post("/api/brainrot/project")
def set_project(data: dict = Body(...)):
    """Zaradí projekt do skupiny Brainrot s daným formátom: {"project_id": 59, "format": "in_this_town"}."""
    db.run("UPDATE projects SET grp='Brainrot', format=? WHERE id=?", (data.get("format") or "", int(data["project_id"])))
    return status()
