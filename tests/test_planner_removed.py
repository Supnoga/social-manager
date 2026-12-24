"""Video, ktorého súbor už appka zmazala, sa nesmie znova naplánovať ani rátať do zásoby."""
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import db, main, planner  # noqa: E402


def test_deleted_file_is_not_planned(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db")
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db, "_con", None)
    monkeypatch.setattr(db, "_local", threading.local())
    ids = []
    for removed in (1, 0):
        i = db.run("INSERT INTO ideas(project_id,title,format) VALUES(1,?,'long')", (f"T{removed}",))
        s = db.run("INSERT INTO scripts(project_id,idea_id,lang) VALUES(1,?,'en')", (i,))
        ids.append(db.run("INSERT INTO videos(project_id,file_path,script_id,removed) VALUES(1,'x.mp4',?,?)", (s, removed)))
    acc = {"id": 1, "project_id": 1, "platform": "youtube", "lang": ""}
    assert [v["id"] for v in planner._candidates(acc, {1: ["youtube"]})] == [ids[1]]
    assert main._prod_supply(1, "long") == 1
    db.run("INSERT INTO posts(video_id,account_id,scheduled_at,status,stash_id) VALUES(?,1,'2099-01-01 14:00:00','queued','yt')", (ids[0],))
    assert main._prod_supply(1, "long") == 2      # súkromne na YouTube: ešte vyjde
