"""Popis na YouTube: bez odkazov, s hashtagmi k téme videa (Oliver 28.12.2026)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import captions, db  # noqa: E402
from app.platforms import youtube  # noqa: E402


@pytest.fixture
def video(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db")
    monkeypatch.setattr(db, "_con", None)
    monkeypatch.setattr(db._local, "con", None, raising=False)
    monkeypatch.setattr(captions, "_is_long", lambda v: True)
    return {"id": 1, "project_id": 0, "lang": "en", "title": "Why planes fly", "caption": "Hook", "hashtags": "#Planes #Wings #Physics #shorts",
            "description": "Planes fly because of wings.\nWebsite: https://example.com/a?b=1\nRead www.example.com for more facts.\nhttps://example.com",
            "file_path": str(tmp_path / "v.mp4")}


def test_no_links_and_hashtags(video):
    text = captions.build(video, "youtube", {"id": 1, "external_id": "UC1", "name": "Flight Xplained"})["text"]
    assert "http" not in text and "www." not in text and "Website" not in text
    assert "Read for more facts." in text
    assert text.endswith("#Planes #Wings #Physics")


def test_plain_description_unchanged():
    t = "Line one.\n\n0:00 Start\n1:30 Wings: how"
    assert captions.no_links(t) == t


def test_related_goes_only_to_comment(monkeypatch):
    calls = []

    class C:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def post(self, url, **k):
            calls.append(url)

    monkeypatch.setattr(youtube, "spare_ok", lambda a, n: True)
    monkeypatch.setattr(youtube, "access_token", lambda a: "x")
    monkeypatch.setattr(youtube, "count_units", lambda a, n: None)
    monkeypatch.setattr(youtube, "client", lambda **k: C())
    youtube.add_related({"id": 1}, "v", "Related: X https://youtu.be/abc")
    assert len(calls) == 1 and calls[0].endswith("/commentThreads")
