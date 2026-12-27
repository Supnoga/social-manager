"""Projekt pustený bez Kontroly: von ide sám len s videom, ktoré prešlo kontrolou appky."""
import json
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import db, planner  # noqa: E402

OK = {"ok": True, "style": "kino"}


@pytest.fixture
def base(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db")
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db, "_con", None)
    monkeypatch.setattr(db, "_local", threading.local())
    db.set_setting("require_approval", True)
    db.set_setting("auto_approve_projects", [4])


def _video(pid, status="ready", qa=OK, fmt="short"):
    i = db.run("INSERT INTO ideas(project_id,title,format) VALUES(?,?,?)", (pid, f"T{pid}{fmt}", fmt))
    s = db.run("INSERT INTO scripts(project_id,idea_id,lang) VALUES(?,?,'en')", (pid, i))
    return db.run("INSERT INTO videos(project_id,file_path,script_id,status,qa) VALUES(?,'x.mp4',?,?,?)",
                  (pid, s, status, json.dumps(qa) if qa else ""))


@pytest.mark.parametrize("pid,status,qa,want", [
    (4, "ready", OK, "queued"), (5, "ready", OK, "review"), (4, "hold", OK, "review"),
    (4, "ready", {"ok": False, "style": "kino"}, "review"), (4, "ready", {"ok": True}, "review"), (4, "ready", None, "review")])
def test_post_status(base, pid, status, qa, want):
    assert planner.post_status(_video(pid, status, qa)) == want


@pytest.mark.parametrize("own", [{"long_every": 1}, {}])
def test_planner_uses_it(base, own):
    vids = {}
    for pid in (4, 5):
        db.run("INSERT INTO projects(id,name,platforms) VALUES(?,?,'[\"youtube\"]')", (pid, f"P{pid}"))
        db.run("INSERT INTO accounts(project_id,platform,name) VALUES(?,'youtube','A')", (pid,))
        vids[pid] = _video(pid, fmt="long")
    db.set_setting("plan_projects", {str(p): {"days": list(range(7)), "hours": [18], "long_hours": [14], **own} for p in (4, 5)})
    planner.plan_week([4, 5], 3)
    got = {r["video_id"]: r["status"] for r in db.q("SELECT video_id, status FROM posts")}
    assert got == {vids[4]: "queued", vids[5]: "review"}
