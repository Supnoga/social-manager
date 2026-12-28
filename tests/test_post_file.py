"""Presný text a titulná snímka z <video>.post.json vedľa videa."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import captions, db  # noqa: E402
from app.platforms import meta, tiktok_business  # noqa: E402

POST = {"tiktok": {"text": "T text\n#one"}, "instagram": {"text": "I text\n#one"},
        "youtube": {"title": "YT", "text": "Desc\n#shorts", "tags": []}, "cover_ms": 39000}


@pytest.fixture
def video(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db")
    monkeypatch.setattr(db, "_con", None)
    monkeypatch.setattr(db._local, "con", None, raising=False)
    f = tmp_path / "clip.mp4"
    f.write_bytes(b"x")
    return {"id": 1, "project_id": 0, "lang": "en", "title": "Title", "caption": "Hook. Question?", "description": "D",
            "hashtags": "#a #b", "duration": 53, "file_path": str(f)}


def side(video, data):
    Path(video["file_path"]).with_suffix(".post.json").write_text(data, encoding="utf-8")


def test_text(video):
    assert captions.build(video, "tiktok")["text"] != POST["tiktok"]["text"]
    side(video, json.dumps(POST))
    assert captions.build(video, "tiktok")["text"] == POST["tiktok"]["text"]
    assert captions.build(video, "youtube") == POST["youtube"]


def test_broken_file_stops_publishing(video):
    side(video, "{")
    with pytest.raises(ValueError):
        captions.build(video, "tiktok")


@pytest.mark.parametrize("has", [True, False])
def test_cover(video, monkeypatch, has):
    if has:
        side(video, json.dumps(POST))
    sent = {}
    monkeypatch.setattr(meta, "_ig_container", lambda a, p, spec, *_: sent.update(ig=spec) or "c")
    monkeypatch.setattr(meta, "ig_publish", lambda a, c: ("1", ""))
    meta.upload_instagram({}, video)
    assert sent["ig"].get("thumb_offset") == (39000 if has else None)

    class Stop(Exception):
        pass

    class Client:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def post(self, url, headers=None, json=None):
            sent["tt"] = json["post_info"]
            raise Stop

    monkeypatch.setattr(tiktok_business, "access_token", lambda a: "x")
    monkeypatch.setattr(tiktok_business, "public_url", lambda v: "https://example.test/v.mp4")
    monkeypatch.setattr(tiktok_business, "client", lambda **k: Client())
    with pytest.raises(Stop):
        tiktok_business.upload({"external_id": "o"}, video)
    assert sent["tt"].get("thumbnail_offset") == (39000 if has else None)
