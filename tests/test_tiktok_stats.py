"""Čísla z TikToku: práva v prihlásení a doplnenie odkazov k zverejneným videám."""
import sys
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import db, stats  # noqa: E402
from app.platforms import tiktok_business as tt  # noqa: E402

ACC = {"id": 1, "name": "@crew", "external_id": "o", "tokens": '{"api": "business"}'}


def at(t):
    return int(datetime.fromisoformat(t).timestamp())


@pytest.fixture(autouse=True)
def base(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db")
    monkeypatch.setattr(db, "_con", None)
    monkeypatch.setattr(db._local, "con", None, raising=False)


def vids(monkeypatch, *rows):
    monkeypatch.setattr(tt, "recent_videos", lambda a, n=20: [(i, at(t), f"https://www.tiktok.com/@crew/video/{i}") for i, t in rows])


def post(pid, when, url=""):
    return {"id": pid, "scheduled_at": when, "url": url, "external_id": f"p{pid}"}


def test_scopes_always_read_numbers():
    assert set(tt.READ_SCOPES) <= set(tt.scopes().split(","))
    db.set_setting("ttb_scopes", "video.publish,comment.list,video.list")
    s = tt.scopes().split(",")
    assert "comment.list" in s and "user.info.stats" in s and "user.insights" in s and s.count("video.list") == 1


def test_links_match_nearest_post(monkeypatch):
    vids(monkeypatch, ("11", "2026-12-28 10:01:00"), ("12", "2026-12-28 13:02:00"), ("13", "2026-12-20 09:00:00"))
    got = tt.missing_links(ACC, [post(1, "2026-12-28 10:00:00"), post(2, "2026-12-28 13:00:00"), post(3, "2026-12-28 16:00:00")])
    assert got == {1: "https://www.tiktok.com/@crew/video/11", 2: "https://www.tiktok.com/@crew/video/12"}


def test_ambiguous_and_known_are_left_alone(monkeypatch):
    vids(monkeypatch, ("11", "2026-12-28 10:01:00"), ("12", "2026-12-28 10:04:00"))
    assert tt.missing_links(ACC, [post(1, "2026-12-28 10:00:00")]) == {}
    known = post(2, "2026-12-28 10:00:00", "https://www.tiktok.com/@crew/video/12")
    assert tt.missing_links(ACC, [post(1, "2026-12-28 10:00:00"), known]) == {1: "https://www.tiktok.com/@crew/video/11"}


def test_stats_use_filled_links(monkeypatch):
    vids(monkeypatch, ("11", "2026-12-28 10:01:00"))
    monkeypatch.setattr(tt, "access_token", lambda a: "t")

    class C:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def get(self, *a, **k):
            r = type("R", (), {"status_code": 200})()
            r.json = lambda: {"data": {"videos": [{"item_id": "11", "video_views": 771, "likes": 5, "comments": 1, "shares": 2}]}}
            return r
    monkeypatch.setattr(stats, "client", lambda *a, **k: C())
    assert stats._tt(ACC, [post(1, "2026-12-28 10:00:00")]) == {"p1": (771, 5, 1, 2)}
