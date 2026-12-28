"""Brainrot: nápady sa nesmú minúť a pustený kanál si v noci dopĺňa zásobu."""
import datetime as dt
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import brainrot, db, formats  # noqa: E402


@pytest.fixture
def base(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db")
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db, "_con", None)
    monkeypatch.setattr(db, "_local", threading.local())


@pytest.mark.parametrize("fmt", ["wyr", "sand", "sizecomp", "softbody", "flagrace"])
def test_ideas_never_run_out(base, fmt):
    pid = db.run("INSERT INTO projects(name,grp,format) VALUES('X','Brainrot',?)", (fmt,))
    p = {"id": pid, "name": "X", "format": fmt}
    seen = set()
    for _ in range(60):   # viac než pevný zoznam názvov
        i = brainrot._idea(p, formats.get(fmt))
        assert i and i["title"].lower() not in seen
        seen.add(i["title"].lower())
        db.run("UPDATE ideas SET status='used' WHERE id=?", (i["id"],))


@pytest.mark.parametrize("hour,fills", [(12, False), (23, True)])
def test_published_channel_fills_stock_only_at_night(base, monkeypatch, hour, fills):
    pid = db.run("INSERT INTO projects(name,grp,format) VALUES('X','Brainrot','sand')")
    db.run("INSERT INTO accounts(project_id,platform,name) VALUES(?,'youtube','X')", (pid,))
    db.set_setting("brainrot", {"publish": {str(pid): True}})

    class Now(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 28, hour, 0)
    monkeypatch.setattr(brainrot.dt, "datetime", Now)
    todo = brainrot._todo()
    assert any(d is None for _, d, _, _ in todo) is fills
    assert any(d for _, d, _, _ in todo)
    if fills:
        assert todo[-1][1] is None   # najprv plán, až potom zásoba


@pytest.mark.parametrize("auto,cfg,status", [([], {}, "review"), ([7], {}, "review"), ([], {"7": True}, "queued"), ([], {"8": True}, "review")])
def test_schedule_respects_approval(base, auto, cfg, status):
    db.set_setting("brainrot", {"approved": cfg})
    db.set_setting("require_approval", True)
    db.set_setting("auto_approve_projects", auto)
    brainrot._schedule(1, 1, "2027-01-05", 9, 7)
    assert db.one("SELECT status FROM posts")["status"] == status


def test_wyr_redo_keeps_questions(base):
    from app.formats import wyr
    a = wyr._pick(1, {}, 5)
    b = wyr._pick(2, {}, 6)
    assert wyr._pick(1, {}, 5) == a and not {wyr._key(q) for q in a} & {wyr._key(q) for q in b}


def test_flag_series_redo_keeps_episode(base, monkeypatch, tmp_path):
    from app.formats import flagrace as f

    class Page:
        def __init__(self, d, js, data):
            self.data = data

        def ev(self, js, arg=None):
            names = [c["n"] for c in self.data["countries"]]
            return {"lines": [], "order": [[names[0]]], "winner": names[1], "T": 1, "fx": [], "frames": 1, "at": {}}

        def film(self, n, out):
            pass

        def close(self):
            pass
    monkeypatch.setattr(f._kit, "Page", Page)
    monkeypatch.setattr(f._kit, "say", lambda *a, **k: [])
    monkeypatch.setattr(f._kit, "synth", lambda *a, **k: None)
    monkeypatch.setattr(f._kit, "mux", lambda *a, **k: None)
    ctx = {"project": {"id": 72}}
    r1, r2, r3 = (f.make({"id": i}, tmp_path / "x.mp4", ctx) for i in (1, 2, 3))
    assert [r["title"][:14] for r in (r1, r2, r3)] == ["Episode 1: 195", "Episode 2: 194", "Episode 3: 193"]
    assert f.make({"id": 2}, tmp_path / "x.mp4", ctx) == r2
    assert f.make({"id": 4}, tmp_path / "x.mp4", ctx)["title"].startswith("Episode 4: 192")


def test_update_waits_for_brainrot(base, monkeypatch):
    """Reštart kvôli aktualizácii počká na rozrobené Brainrot video a ďalšie sa pri čakaní nezačne."""
    from app import main
    monkeypatch.setitem(brainrot.STATE, "drain", False)
    monkeypatch.setitem(brainrot.STATE, "running", False)
    idle = main._busy()
    made, busy = [], []

    def make_one(p):
        made.append(p["id"])
        busy.append(main._busy())
        main._drain(True)   # aktualizácia príde počas prvého videa
        return 1
    monkeypatch.setattr(brainrot, "make_one", make_one)
    monkeypatch.setattr(brainrot.anim, "available", lambda: True)
    monkeypatch.setattr(brainrot, "_todo", lambda: [({"id": i, "name": "X"}, None, None, None) for i in (1, 2, 3)])
    try:
        brainrot.run()
        assert idle is False and busy == [True]
        assert made == [1] and main._busy() is False
        brainrot.run()
        assert made == [1]       # kým sa čaká, nič nové
    finally:
        main._drain(False)
    assert brainrot.STATE["drain"] is False


def test_empty_ideas_wait_then_recover(base, monkeypatch):
    """Keď AI nedá použiteľný nápad, nepýtame sa každých 15 minút, ale po čase znova; úspech čakanie zruší."""
    from app.formats import top5
    monkeypatch.setattr(brainrot, "_NO_IDEAS", {})
    calls, answer = [], []
    monkeypatch.setattr(top5, "ideas", lambda p, n: calls.append(1) or list(answer))
    p = {"id": 1, "name": "X", "format": "top5"}
    assert brainrot._idea(p, top5) is None and brainrot._idea(p, top5) is None and len(calls) == 1
    brainrot._NO_IDEAS[1] = 0
    answer.append("Top 5 New")
    assert brainrot._idea(p, top5)["title"] == "Top 5 New" and len(calls) == 2 and not brainrot._NO_IDEAS


def test_top5_asks_only_for_pictures_we_have(base, monkeypatch):
    from app import ai, kino_lib
    from app.formats import top5
    seen = {}
    monkeypatch.setattr(ai, "ask", lambda prompt, purpose, **k: seen.update(k, prompt=prompt) or {"videos": []})
    assert top5.ideas({"id": 1}, 20) == []
    assert seen["use_cache"] is False and "elephant" in seen["prompt"]
    assert set(top5._pic_list()) <= set(kino_lib._pics()["n"])
