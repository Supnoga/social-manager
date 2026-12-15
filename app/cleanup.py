"""Jednorazové upratanie dát, ktoré po sebe nechala odstránená časť appky.

15.12.2026 (Oliver): starú časť na platený clipping (stránka /clip) odstrániť úplne, so všetkými zvyškami:
jej projekt so všetkým, čo k nemu patrí, pripojené účty (len odpojiť z appky, účty na sieťach ostávajú),
jej Google prístup, nastavenia a vlastný priečinok dát na Macu. Výroby videí sa to nedotkne.
"""
import json
import shutil
from pathlib import Path

from . import db

DONE = "cleanup_paid_clips_done"
ACC_NAMES = ("%nomoney%", "%no money%", "%momoney%")
PROJECT_LISTS = ("plan_projects", "focus_projects", "kino_storyboard_projects", "auto_approve_projects", "yt_project_client")
CLIENT_DAY_KEYS = ("yt_uploads", "yt_units", "yt_units_block", "yt_read_block")


def _tables_with(col):
    out = []
    for t in db.q("SELECT name FROM sqlite_master WHERE type='table'"):
        cols = [c["name"] for c in db.q(f"PRAGMA table_info('{t['name']}')")]
        if col in cols:
            out.append(t["name"])
    return out


def _cli(tok):
    try:
        return int(json.loads(tok or "{}").get("client", 0) or 0)
    except Exception:
        return 0


def _shift(v, idx):
    """Číslo Google prístupu po vyradení prístupu idx (vyššie sa posunú o 1 nižšie)."""
    return v - 1 if v > idx else v


def _drop_client(idx, keep_accounts):
    """Vyradí Google prístup idx, ak ho nepoužíva žiadny iný účet, a prečísluje ostatné (účty aj denné počítadlá)."""
    if idx <= 0:
        return
    for a in keep_accounts:
        if a["platform"] == "youtube" and _cli(a["tokens"]) == idx:
            return   # prístup používa aj iný kanál: nechať
    lst = db.get_setting("yt_clients") or []
    if idx >= len(lst):
        return
    lst.pop(idx)
    db.set_setting("yt_clients", lst)
    if lst:
        db.set_setting("yt_client", lst[0])
    for a in keep_accounts:
        c = _cli(a["tokens"])
        if a["platform"] == "youtube" and c > idx:
            t = json.loads(a["tokens"] or "{}")
            t["client"] = c - 1
            db.run("UPDATE accounts SET tokens=? WHERE id=?", (json.dumps(t), a["id"]))
    m = db.get_setting("yt_project_client") or {}
    db.set_setting("yt_project_client", {k: _shift(int(v or 0), idx) for k, v in m.items() if int(v or 0) != idx})
    for key in CLIENT_DAY_KEYS:
        days = db.get_setting(key)
        if not isinstance(days, dict):
            continue
        for day, val in list(days.items()):
            if isinstance(val, dict):
                days[day] = {str(_shift(int(k), idx)): n for k, n in val.items() if str(k).isdigit() and int(k) != idx}
            elif isinstance(val, list):
                days[day] = [str(_shift(int(k), idx)) for k in val if str(k).isdigit() and int(k) != idx]
        db.set_setting(key, days)


def remove_old_paid_clips():
    if db.get_setting(DONE):
        return
    pid = db.get_setting("clip_project_id")
    if not pid:
        r = db.one("SELECT id FROM projects WHERE name='Clipper'")
        pid = r["id"] if r else None
    pid = int(pid) if pid else None
    r = db.one("SELECT name FROM projects WHERE id=?", (pid,)) if pid else None
    if pid and r and "clip" not in (r["name"] or "").lower():
        pid = None   # poistka: iný projekt nikdy nemazať

    # účty (len odpojiť z appky)
    accs = db.q("SELECT id, platform, tokens FROM accounts WHERE project_id=?", (pid,)) if pid else []
    for pat in ACC_NAMES:
        accs += db.q("SELECT id, platform, tokens FROM accounts WHERE lower(name) LIKE ? OR lower(external_id) LIKE ?", (pat, pat))
    acc_ids = sorted({a["id"] for a in accs})
    clip_clients = {_cli(a["tokens"]) for a in accs if a["platform"] == "youtube"}
    if pid:
        clip_clients.add(int((db.get_setting("yt_project_client") or {}).get(str(pid), 0) or 0))

    if acc_ids:
        marks = ",".join("?" * len(acc_ids))
        if "post_stats" in _tables_with("post_id"):
            db.run(f"DELETE FROM post_stats WHERE post_id IN (SELECT id FROM posts WHERE account_id IN ({marks}))", acc_ids)
        for t in _tables_with("account_id"):
            db.run(f"DELETE FROM {t} WHERE account_id IN ({marks})", acc_ids)
        db.run(f"DELETE FROM accounts WHERE id IN ({marks})", acc_ids)

    # projekt so všetkým, čo k nemu patrí
    if pid:
        vids = [r["id"] for r in db.q("SELECT id FROM videos WHERE project_id=?", (pid,))]
        if vids:
            marks = ",".join("?" * len(vids))
            db.run(f"DELETE FROM post_stats WHERE post_id IN (SELECT id FROM posts WHERE video_id IN ({marks}))", vids)
            db.run(f"DELETE FROM posts WHERE video_id IN ({marks})", vids)
        for t in _tables_with("project_id"):
            db.run(f"DELETE FROM {t} WHERE project_id=?", (pid,))
        db.run("DELETE FROM projects WHERE id=?", (pid,))
        for key in PROJECT_LISTS:
            v = db.get_setting(key)
            if isinstance(v, dict) and str(pid) in v:
                v.pop(str(pid))
                db.set_setting(key, v)
            elif isinstance(v, list) and (pid in v or str(pid) in v):
                db.set_setting(key, [x for x in v if str(x) != str(pid)])
        plan = db.get_setting("month_plan")
        if isinstance(plan, dict) and str(pid) in (plan.get("projects") or {}):
            plan["projects"].pop(str(pid))
            db.set_setting("month_plan", plan)

    # Google prístup, ktorý mala len táto časť
    keep = db.q("SELECT id, platform, tokens FROM accounts")
    for idx in sorted(clip_clients, reverse=True):
        _drop_client(idx, keep)
        keep = db.q("SELECT id, platform, tokens FROM accounts")

    # nastavenia
    db.run("DELETE FROM settings WHERE key='clip_project_id' OR key LIKE 'clipper%' OR key LIKE 'clip\\_%' ESCAPE '\\'")

    # súbory na Macu: vlastný priečinok dát, model na prepis reči, skúšobné súbory v Stiahnutých
    home = Path.home()
    paths = [db.DATA_DIR / "clipper", home / "Downloads" / "clipper-loga", home / "Downloads" / "clipper-test-zdroj-ted.mp4"]
    paths += list((home / ".cache" / "huggingface" / "hub").glob("models--Systran--faster-whisper*"))
    for p in paths:
        try:
            if p.is_dir():
                shutil.rmtree(p, ignore_errors=True)
            elif p.exists():
                p.unlink()
        except Exception as e:
            print("upratanie:", p, e)

    db.set_setting(DONE, {"project": pid, "accounts": acc_ids, "clients": sorted(clip_clients)})
    print("upratanie: odstránené zvyšky platenej clippingovej časti", pid, acc_ids)
