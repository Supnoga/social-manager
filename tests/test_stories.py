"""Denná story na Instagram: predvolene vypnutá, raz denne, nikdy dvakrát, z videa, ktoré už vyšlo. Instagram je napodobený."""
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import db, media, stories  # noqa: E402
from app.platforms import meta  # noqa: E402

NOW = datetime(2026, 12, 24, 17, 30)


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db")
    monkeypatch.setattr(db, "_con", None)
    monkeypatch.setattr(db._local, "con", None, raising=False)
    monkeypatch.setattr(stories, "DIR", tmp_path / "stories")
    monkeypatch.setattr(stories, "now", lambda: NOW)
    pid = db.run("INSERT INTO projects(name,color) VALUES('Hra','#FF6B00')")
    aid = db.run("INSERT INTO accounts(platform,name,external_id,project_id,lang,tokens) VALUES('instagram','@hra','9',?,'en',?)",
                 (pid, '{"ig_login": true, "ig_fb": true, "ig_token": "T", "ig_id": "9"}'))
    posts = []
    for i, d in enumerate((1, 2)):
        f = tmp_path / f"v{i}.mp4"
        f.write_bytes(b"x")
        v = db.run("INSERT INTO videos(project_id,title,file_path) VALUES(?,?,?)", (pid, f"video {i}", str(f)))
        t = (NOW - timedelta(days=d)).strftime("%Y-%m-%d %H:%M:%S")
        posts.append(db.run("INSERT INTO posts(video_id,account_id,scheduled_at,status,external_id,updated_at) VALUES(?,?,?,'done',?,?)",
                            (v, aid, t, f"m{i}", t)))
    calls = []
    monkeypatch.setattr(stories, "render", lambda src, out, *a: (Path(out).parent.mkdir(exist_ok=True), Path(out).write_bytes(b"s"), str(out))[2])
    monkeypatch.setattr(meta, "story_container", lambda a, p: calls.append("nahrate") or "c1")
    monkeypatch.setattr(meta, "ig_publish", lambda a, c: calls.append("vonku") or ("s1", "https://ig/s1"))
    yield {"pid": pid, "aid": aid, "posts": posts, "calls": calls}
    db._con.close()


def on(e, **kw):
    db.set_setting("stories", {str(e["pid"]): {"on": True, "time": "17:00", **kw}})


def test_off_by_default(env):
    assert stories._due(NOW) == []
    stories._run()
    assert env["calls"] == []


def test_once_a_day_newest_first(env):
    on(env)
    stories._run()
    stories._run()
    assert env["calls"] == ["nahrate", "vonku"]
    s = db.q("SELECT * FROM stories")
    assert [(x["post_id"], x["status"]) for x in s] == [(env["posts"][0], "done")]
    assert stories.pick(env["aid"])["post_id"] == env["posts"][1]   # zajtra ďalšie video


def test_waits_for_time_and_not_late_at_night(env):
    on(env, time="18:00")
    assert stories._due(NOW) == []
    assert stories._due(NOW.replace(hour=18)) and stories._due(NOW.replace(hour=23)) == []


def test_publish_error_never_repeats(env, monkeypatch):
    on(env)
    def boom(a, c):
        env["calls"].append("vonku")
        raise RuntimeError("spojenie spadlo")
    monkeypatch.setattr(meta, "ig_publish", boom)
    stories._run()
    monkeypatch.setattr(stories, "now", lambda: NOW + timedelta(hours=2))
    stories._run()
    assert env["calls"].count("vonku") == 1
    assert db.one("SELECT status FROM stories")["status"] == "failed"


def test_upload_error_retries_same_video(env, monkeypatch):
    on(env)
    n = []
    def cont(a, p):
        n.append(1)
        if len(n) == 1:
            raise RuntimeError("HTTP 500")
        return "c1"
    monkeypatch.setattr(meta, "story_container", cont)
    stories._run()
    assert db.one("SELECT status FROM stories")["status"] == "retry" and stories._due(NOW) == []
    monkeypatch.setattr(stories, "now", lambda: NOW + timedelta(minutes=20))
    stories._run()
    s = db.one("SELECT * FROM stories")
    assert (s["status"], s["post_id"]) == ("done", env["posts"][0])


def test_repeat_only_after_two_weeks(env):
    for p, days in zip(env["posts"], (15, 3)):
        db.run("INSERT INTO stories(account_id,post_id,day,status) VALUES(?,?,?,'done')",
               (env["aid"], p, (NOW - timedelta(days=days)).strftime("%Y-%m-%d")))
    assert stories.pick(env["aid"])["post_id"] == env["posts"][0]
    db.run("DELETE FROM stories WHERE post_id=?", (env["posts"][0],))
    db.run("INSERT INTO stories(account_id,post_id,day,status) VALUES(?,?,'2026-12-20','done')", (env["aid"], env["posts"][0]))
    assert stories.pick(env["aid"]) is None


def test_missing_file_comes_from_instagram(env, monkeypatch):
    Path(db.one("SELECT file_path FROM videos WHERE id=1")["file_path"]).unlink()
    monkeypatch.setattr(meta, "media_url", lambda a, m: "https://cdn/x.mp4")
    monkeypatch.setattr(stories, "client", lambda timeout=0: httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, content=b"abc"))))
    a = stories._accounts()[0]
    src, tmp = stories._source(a, stories.pick(env["aid"]))
    assert tmp and Path(src).read_bytes() == b"abc"


def test_meta_calls(monkeypatch, tmp_path):
    seen = []
    def srv(req):
        seen.append((req.method, req.url.path, req.content))
        if req.url.path.endswith("/media"):
            return httpx.Response(200, json={"id": "c1", "uri": "https://rupload.facebook.com/x/c1"})
        if req.url.path.endswith("/media_publish"):
            return httpx.Response(200, json={"id": "m1"})
        return httpx.Response(200, json={"status_code": "FINISHED", "permalink": "https://ig/m1"})
    monkeypatch.setattr(meta, "client", lambda timeout=0: httpx.Client(transport=httpx.MockTransport(srv)))
    f = tmp_path / "s.mp4"
    f.write_bytes(b"video")
    acc = {"id": 1, "tokens": '{"page_token": "T", "ig_id": "9"}'}
    cid = meta.story_container(acc, str(f))
    assert not any(p.endswith("media_publish") for _, p, _ in seen)
    assert b'"STORIES"' in seen[0][2] and b"resumable" in seen[0][2] and seen[1][2] == b"video"
    assert meta.ig_publish(acc, cid) == ("m1", "https://ig/m1")
    monkeypatch.setattr(meta, "text_for", lambda *a: ("", "popis"))
    seen.clear()
    assert meta.upload_instagram(acc, {"file_path": str(f)}) == ("m1", "https://ig/m1")
    assert b'"REELS"' in seen[0][2] and b"popis" in seen[0][2]


@pytest.mark.parametrize("size,dur,audio", [("1920x1080", 2, False), ("1080x1920", 4, True)])
def test_render(tmp_path, size, dur, audio):
    src = tmp_path / "in.mp4"
    cmd = [media.ffmpeg(), "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=s={size}:r=30:d={dur}"]
    if audio:
        cmd += ["-f", "lavfi", "-i", f"sine=d={dur}"]
    subprocess.run(cmd + ["-preset", "ultrafast", str(src)], check=True)
    out = stories.render(str(src), tmp_path / "out.mp4", "sk", "#F5B301")
    assert abs(media.duration(out) - max(3, dur)) < 0.2


def test_texts_for_every_offered_language():
    from app import languages
    assert set(languages.COUNTRIES) <= set(stories.TEXTS)
