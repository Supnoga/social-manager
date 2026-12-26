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


@pytest.mark.parametrize("fmt", ["wyr", "sand", "sizecomp", "softbody"])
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


@pytest.mark.parametrize("auto,cfg,status", [([], {}, "review"), ([7], {}, "queued"), ([], {"7": True}, "queued"), ([], {"8": True}, "review")])
def test_schedule_respects_approval(base, auto, cfg, status):
    db.set_setting("brainrot", {"approved": cfg})
    db.set_setting("require_approval", True)
    db.set_setting("auto_approve_projects", auto)
    brainrot._schedule(1, 1, "2027-01-05", 9, 7)
    assert db.one("SELECT status FROM posts")["status"] == status
