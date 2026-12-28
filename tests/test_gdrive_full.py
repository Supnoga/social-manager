"""Videá na Google Disku v plnej kvalite: z Macu sa zmaže len overená kópia a pred zverejnením sa vráti. Disk je napodobený."""
import hashlib
import json
import os
import sys
import threading
import time
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import db, gdrive, nightly, scheduler  # noqa: E402


class Drive:
    def __init__(self):
        self.files, self.n, self.sessions, self.corrupt, self.limit = {}, 0, {}, False, 10 ** 13

    def __call__(self, req):
        u, path = req.url, req.url.path
        if path.endswith("/about"):
            return httpx.Response(200, json={"storageQuota": {"limit": str(self.limit), "usage": "0"}})
        if path.startswith("/up/"):
            sid = path.split("/")[-1]
            fid, buf = self.sessions[sid]
            buf += req.content
            total = int(req.headers["Content-Range"].split("/")[1])
            if len(buf) < total:
                return httpx.Response(308)
            self.files[fid]["data"] = bytes(buf[:-1]) if self.corrupt else bytes(buf)
            return httpx.Response(200, json={"id": fid, **self.meta(fid)})
        if "/upload/" in path:
            self.n += 1
            if req.method == "PATCH":
                fid = path.split("/")[-1]
                if fid not in self.files:
                    return httpx.Response(404, json={})
            else:
                fid = f"f{self.n}"
                self.files[fid] = {"data": b"", "name": json.loads(req.content)["name"]}
            self.sessions[str(self.n)] = (fid, bytearray())
            return httpx.Response(200, headers={"Location": f"https://www.googleapis.com/up/{self.n}"})
        fid = path.split("/")[-1]
        if fid not in self.files:
            return httpx.Response(404, json={})
        if u.params.get("alt") == "media":
            d, rng = self.files[fid]["data"], req.headers.get("range")
            if rng:
                a = int(rng.split("=")[1].split("-")[0])
                return httpx.Response(206, content=d[a:], headers={"content-range": f"bytes {a}-{len(d) - 1}/{len(d)}"})
            return httpx.Response(200, content=d)
        return httpx.Response(200, json=self.meta(fid))

    def meta(self, fid):
        d = self.files[fid]["data"]
        return {"md5Checksum": hashlib.md5(d).hexdigest(), "size": str(len(d)), "trashed": self.files[fid].get("trashed", False)}


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db")
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db, "MEDIA_DIR", tmp_path / "media")
    monkeypatch.setattr(db, "_con", None)
    monkeypatch.setattr(db, "_local", threading.local())
    d = Drive()
    monkeypatch.setattr(gdrive, "client", lambda timeout=120: httpx.Client(transport=httpx.MockTransport(d), follow_redirects=True))
    monkeypatch.setattr(gdrive, "_h", lambda: {})
    monkeypatch.setattr(gdrive, "_folder", lambda parent, name: f"{parent}/{name}")
    monkeypatch.setattr(gdrive, "_cache", {"full": None})
    monkeypatch.setattr(gdrive, "_used", {})
    db.set_setting("gdrive_token", {"refresh_token": "x"})
    pid = db.run("INSERT INTO projects(name) VALUES('Routes Xplained')")
    aid = db.run("INSERT INTO accounts(project_id,platform,name) VALUES(?,?,?)", (pid, "youtube", "Routes Xplained"))

    def video(data=b"v" * 9_000_000, age=3600):
        f = tmp_path / "media" / "videos" / f"{os.urandom(4).hex()}.mp4"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)
        os.utime(f, (time.time() - age,) * 2)
        vid = db.run("INSERT INTO videos(project_id,title,file_path,original_name,status) VALUES(?,?,?,?,'ready')", (pid, "T", str(f), f.name))
        return vid, f
    return d, aid, video


def row(vid):
    return db.one("SELECT * FROM videos WHERE id=?", (vid,))


def test_round_trip_keeps_exact_file(env):
    d, _, video = env
    vid, f = video(os.urandom(9_000_000))
    data, mt = f.read_bytes(), f.stat().st_mtime
    assert gdrive.sync() == 1 and not f.exists()
    assert gdrive.available(row(vid)) and abs(gdrive.mtime(f) - mt) < 1 and row(vid)["removed"] in (0, None)
    st, head, body = gdrive.stream(str(f), "bytes=5-")
    assert st == 206 and b"".join(body) == data[5:] and "content-range" in head
    assert gdrive.fetch(row(vid)) and f.read_bytes() == data and abs(f.stat().st_mtime - mt) < 1
    gdrive.sync()
    assert f.exists()               # práve sa používa: ostáva
    gdrive._used.clear()
    gdrive.sync()
    assert not f.exists() and len(d.files) == 1


def test_damaged_copy_never_replaces_original(env):
    d, _, video = env
    vid, f = video()
    d.corrupt = True
    assert gdrive.sync() == 0 and f.exists() and gdrive.waiting(vid)


def test_copy_deleted_or_trashed_on_drive_keeps_original(env):
    d, _, video = env
    vid, f = video()
    gdrive._used[vid] = time.time()
    gdrive.sync()
    assert f.exists()
    gdrive._used.clear()
    next(iter(d.files.values()))["trashed"] = True
    gdrive.sync()
    assert f.exists()


def test_old_small_copy_is_not_a_backup_and_gets_replaced(env):
    d, _, video = env
    vid, f = video()
    d.files["small"] = {"data": b"small", "name": "x"}
    db.set_setting("gdrive_done", {str(vid): "small"})
    assert gdrive.waiting(vid)
    want = f.read_bytes()
    gdrive.sync()
    assert d.files["small"]["data"] == want and len(d.files) == 1 and not f.exists()


def test_rebuilt_video_is_uploaded_again(env):
    d, _, video = env
    vid, f = video()
    gdrive.sync()
    f.write_bytes(b"new" * 1000)
    os.utime(f, (time.time() - 700,) * 2)
    assert gdrive.waiting(vid)
    gdrive.sync()
    assert not f.exists() and next(iter(d.files.values()))["data"] == b"new" * 1000


def test_video_about_to_be_published_stays(env):
    _, aid, video = env
    vid, f = video()
    db.run("INSERT INTO posts(video_id,account_id,scheduled_at,privacy,status) VALUES(?,?,?,?,?)", (vid, aid, "2026-01-01 10:00:00", "public", "queued"))
    assert gdrive.sync() == 1 and f.exists() and not gdrive.waiting(vid)


def test_full_drive_and_fresh_file_keep_original(env):
    d, _, video = env
    _, f = video()
    _, g = video(age=5)
    d.limit = 1000
    assert gdrive.sync() == 0 and f.exists() and "miesto" in gdrive.STATE["error"]
    d.limit = 10 ** 13
    assert gdrive.sync() == 1 and not f.exists() and g.exists()


def test_publishing_takes_the_video_from_drive(env, monkeypatch):
    d, aid, video = env
    vid, f = video()
    want = f.read_bytes()
    pid = db.run("INSERT INTO posts(video_id,account_id,scheduled_at,privacy,status) VALUES(?,?,?,?,?)", (vid, aid, "2030-01-01 10:00:00", "public", "queued"))
    gdrive.sync()
    assert not f.exists()
    db.run("UPDATE posts SET scheduled_at='2026-01-01 10:00:00'")
    seen = []
    monkeypatch.setitem(scheduler.UPLOADERS, "youtube", lambda acc, v, priv: (seen.append(Path(v["file_path"]).read_bytes()) or ("yt1", "u")))
    monkeypatch.setattr(scheduler.youtube, "quota_ok", lambda *a, **k: True)
    monkeypatch.setattr(scheduler.youtube, "add_related", lambda *a, **k: None)
    post = lambda: db.one("SELECT * FROM posts WHERE id=?", (pid,))
    good = dict(d.files)
    idle = lambda: [time.sleep(.05) for _ in range(100) if gdrive._fetch_lock.locked()] + [time.sleep(.1)]
    d.files.clear()                  # Disk práve neodpovedá: nič sa nepokazí, skúsi sa neskôr
    scheduler.process_one(post())
    assert post()["status"] == "queued" and post()["attempts"] == 0 and not seen
    idle()
    d.files.update(good)
    gdrive.prefetch()                # stiahne sa na pozadí, plánovač nečaká
    idle()
    assert f.exists()
    scheduler.process_one(post())
    assert seen == [want] and post()["status"] == "done"
    nightly.clean()
    assert not f.exists() and row(vid)["removed"] == 1


def test_review_plays_from_drive(env):
    from fastapi.testclient import TestClient
    from app import main
    _, _, video = env
    vid, f = video(os.urandom(300_000))
    want = f.read_bytes()
    gdrive.sync()
    c = TestClient(main.app, base_url="http://localhost:8765")
    r = c.get("/api/file", params={"path": str(f)}, headers={"Range": "bytes=100-"})
    assert not f.exists() and r.status_code == 206 and r.content == want[100:] and r.headers["content-type"] == "video/mp4"
    assert c.get("/api/file", params={"path": str(f) + "x"}).status_code == 404
