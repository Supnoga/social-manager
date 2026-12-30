"""Dlhšie video, ktoré Meta pri priamom nahraní nestihne spracovať, si Instagram stiahne z verejnej adresy."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.platforms import meta  # noqa: E402
from app.platforms.common import PlatformError  # noqa: E402

SPEC = {"media_type": "REELS", "caption": "x", "thumb_offset": 39000}


class R:
    def __init__(self, data, code=200):
        self.status_code, self._d, self.text = code, data, str(data)

    def json(self):
        return self._d


def run(monkeypatch, tmp_path, upload, url, states=()):
    calls, states = [], list(states)

    class C:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def post(self, u, **k):
            if "rupload" in u:
                return upload
            calls.append(k["json"])
            return R({"id": f"c{len(calls)}"})

        def get(self, u, **k):
            return R({"status_code": states.pop(0) if states else "FINISHED", "status": "2207077"})
    f = tmp_path / "v.mp4"
    f.write_bytes(b"x")
    monkeypatch.setattr(meta, "client", lambda **k: C())
    monkeypatch.setattr(meta, "ig_ctx", lambda a: (lambda p: "https://g/" + p, "tok", "ig"))
    return meta._ig_container({}, str(f), SPEC, url), calls


FAIL = R({"debug_info": {"type": "ProcessingFailedError"}}, 400)


def test_falls_back_to_public_address(monkeypatch, tmp_path):
    cid, calls = run(monkeypatch, tmp_path, FAIL, lambda: "https://pub/1.mp4")
    assert cid == "c2" and calls[1] == dict(SPEC, video_url="https://pub/1.mp4")


def test_short_video_uploads_directly(monkeypatch, tmp_path):
    cid, calls = run(monkeypatch, tmp_path, R({"success": True}), lambda: 1 / 0)
    assert cid == "c1" and len(calls) == 1


@pytest.mark.parametrize("resp,url", [(FAIL, None), (R({"error": "other"}, 400), lambda: "https://pub/1.mp4")])
def test_other_errors_stay_errors(monkeypatch, tmp_path, resp, url):
    with pytest.raises(PlatformError):
        run(monkeypatch, tmp_path, resp, url)


def test_rejected_after_direct_upload_tries_public_address(monkeypatch, tmp_path):
    cid, calls = run(monkeypatch, tmp_path, R({"success": True}), lambda: "https://pub/1.mp4", ["ERROR"])
    assert cid == "c2" and calls[1]["video_url"] == "https://pub/1.mp4"


def test_rejected_both_ways_says_so(monkeypatch, tmp_path):
    with pytest.raises(PlatformError, match="verejnej adresy"):
        run(monkeypatch, tmp_path, R({"success": True}), lambda: "https://pub/1.mp4", ["ERROR", "ERROR"])
