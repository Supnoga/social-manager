"""Pomocník od Googlu (app/cloud3d.py): Mac je hlavný, čo Google nedá, dorobí Mac, a požičaná grafika sa vždy vráti. Bez Googlu a bez Blendera."""
import io
import json
import sys
import tarfile
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import cloud3d as c, kino3d as k3  # noqa: E402

JPG = b"\xff\xd8x\xff\xd9"


def pack(path, files):
    with tarfile.open(path, "w") as a:
        for n, b in files.items():
            i = tarfile.TarInfo(n)
            i.size = len(b)
            a.addfile(i, io.BytesIO(b))


@pytest.fixture
def google(tmp_path, monkeypatch):
    calls, fail = [], {}
    monkeypatch.setattr(c, "HOME", tmp_path)
    monkeypatch.setattr(c, "on", lambda: True)
    monkeypatch.setattr(c.time, "sleep", lambda s: None)
    monkeypatch.setattr(c, "STATE", {"last": "", "frames": 0, "until": 0.0})
    plan = {}

    def run(*a, timeout=0):
        calls.append(a[0])
        if fail.get(a[0], 99) <= calls.count(a[0]):
            raise RuntimeError("no gpu")
        if a[0] == "exec" and "main({" in Path(a[4]).read_text():
            plan.update(json.loads(Path(a[4]).read_text().rsplit("main(", 1)[1].strip()[:-1]))
        if a[0] == "download":
            pack(a[4], {f"f{i:04d}.jpg": JPG for i in plan["todo"]})
        return ""
    monkeypatch.setattr(c, "_run", run)
    d = tmp_path / "film"
    d.mkdir()
    (d / "film.json").write_text("{}")
    return calls, fail, d


def test_all_frames_and_gpu_is_returned(google):
    calls, _, d = google
    o = d / "snimky"
    assert c.render(d, o, 250) == 250 and len(list(o.glob("*.jpg"))) == 250 and calls[-1] == "stop" and not c._busy.locked()


def test_finished_part_stays_and_google_gets_a_rest(google):
    calls, fail, d = google
    fail["download"] = 2
    o = d / "snimky"
    assert c.render(d, o, 250) == 120 and calls[-1] == "stop" and c.STATE["until"] > 0
    n = len(calls)
    assert c.render(d, o, 250) == 0 and len(calls) == n


def test_no_free_gpu_is_not_an_error(google):
    calls, fail, d = google
    fail["new"] = 1
    assert c.render(d, d / "snimky", 250) == 0 and "exec" not in calls and calls[-1] == "stop"


def test_unpack_takes_only_expected_whole_pictures(tmp_path):
    pack(tmp_path / "a.tar", {"f0001.jpg": JPG, "../evil.jpg": JPG, "f0002.jpg": b"\xff\xd8half", "f0009.jpg": JPG})
    assert c.unpack(tmp_path / "a.tar", tmp_path, [1, 2]) == 1 and [p.name for p in tmp_path.glob("*.jpg")] == ["f0001.jpg"]


@pytest.mark.parametrize("mac_busy", [False, True])
def test_google_helps_only_when_mac_is_busy(tmp_path, monkeypatch, mac_busy):
    asked, lock = [], threading.Lock()
    monkeypatch.setattr(k3, "_one", lock)

    def cloud(d, o, n):
        asked.append(n)
        o.mkdir(parents=True, exist_ok=True)
        (o / "f0000.jpg").write_bytes(JPG)
        lock.release()
    monkeypatch.setattr(k3.cloud3d, "render", cloud)
    done = []

    def mac(a, t):
        done.append(a[2])
        a[3].mkdir(parents=True, exist_ok=True)
        x, y = map(int, a[2].split(":"))
        for i in range(x, y):
            (a[3] / f"f{i:04d}.jpg").write_bytes(JPG)
    monkeypatch.setattr(k3, "_run", mac)
    if mac_busy:
        lock.acquire()
    k3.frames(tmp_path, 3)
    assert (asked, done) == (([3], ["1:3"]) if mac_busy else ([], ["0:3"]))


def test_python_of_blender_is_enough(tmp_path, monkeypatch):
    """29.12.2026: na Macu nebol systémový Python 3.13, len ten s Blenderom, a stránka hlásila chybu."""
    which = c.shutil.which
    monkeypatch.setattr(c.shutil, "which", lambda e: which(e) if e == sys.executable else None)
    monkeypatch.setattr(c.db, "get_setting", lambda k, d=None: {"python": sys.executable})
    monkeypatch.setattr(c.db, "DATA_DIR", tmp_path)
    assert Path(c._python()).exists()
    monkeypatch.setattr(c.db, "get_setting", lambda k, d=None: {})
    assert c._python() is None
