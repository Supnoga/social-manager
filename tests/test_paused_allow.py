"""Pri zastavenej appke vyjde len výslovne povolený príspevok."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import db, scheduler  # noqa: E402


@pytest.fixture
def sent(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db")
    monkeypatch.setattr(db, "_con", None)
    monkeypatch.setattr(db._local, "con", None, raising=False)
    out = []
    monkeypatch.setattr(scheduler, "process_one", lambda p: out.append(p["id"]))
    ids = [db.run("INSERT INTO posts(video_id,account_id,scheduled_at,status) VALUES(1,1,?,?)", (t, s))
           for t, s in (("2020-01-01 10:00:00", "queued"), ("2020-01-01 10:00:00", "queued"),
                        ("2099-01-01 10:00:00", "queued"), ("2020-01-01 10:00:00", "hold"))]
    db.set_setting("paused", True)
    return out, ids


def test_nothing_without_permission(sent):
    out, _ = sent
    scheduler.tick()
    assert out == []


def test_only_allowed_and_due(sent):
    out, ids = sent
    db.set_setting("paused_allow", ids[1:])
    scheduler.tick()
    assert out == [ids[1]]


def test_stashed_is_released_not_uploaded(sent, monkeypatch):
    out, ids = sent
    released = []
    monkeypatch.setattr(scheduler, "release_one", lambda p: released.append(p["id"]))
    stash = [db.run("INSERT INTO posts(video_id,account_id,scheduled_at,status,stash_id) VALUES(1,1,?,'queued','yt1')", (t,))
             for t in ("2020-01-01 10:00:00", "2020-01-01 10:00:00", "2099-01-01 10:00:00")]
    db.set_setting("paused_allow", [ids[0], stash[0], stash[2]])
    scheduler.tick()
    assert released == [stash[0]]
    assert out == [ids[0]]
