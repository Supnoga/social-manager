"""Denné krátke: kanál má na deň hotovo, len keď má naozaj krátke video, ktoré môže vyjsť."""
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import db, main  # noqa: E402

DAY = "2026-12-23"


@pytest.fixture
def post(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db")
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db, "_con", None)
    monkeypatch.setattr(db, "_local", threading.local())

    def add(fmt, status):
        i = db.run("INSERT INTO ideas(project_id,title,format) VALUES(1,'T',?)", (fmt,))
        s = db.run("INSERT INTO scripts(project_id,idea_id,lang) VALUES(1,?,'en')", (i,))
        v = db.run("INSERT INTO videos(project_id,file_path,script_id,qa) VALUES(1,'x.mp4',?,?)", (s, '{"ok": true, "style": "kino"}'))
        db.run("INSERT INTO posts(video_id,account_id,scheduled_at,status) VALUES(?,1,?,?)", (v, DAY + " 16:00:00", status))
    return add


def test_long_or_held_video_does_not_replace_the_daily_short(post):
    post("long", "review")
    post("short", "hold")
    post("short", "failed")
    assert not main._kd_has(1, DAY)
    post("short", "review")
    assert main._kd_has(1, DAY) and not main._kd_has(1, DAY, 2)
