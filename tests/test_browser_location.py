"""Prehliadač na skladanie videí žije v dátach appky a po zmiznutí sa stiahne znova (28.12.2026)."""
import subprocess
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import anim, brainrot, db  # noqa: E402


def browser(root):
    d = Path(root) / "chromium_headless_shell-1"
    d.mkdir(parents=True)
    (d / "INSTALLATION_COMPLETE").write_text("")


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("PLAYWRIGHT_BROWSERS_PATH", "x")   # nech sa po teste vráti pôvodná hodnota
    monkeypatch.delenv("PLAYWRIGHT_BROWSERS_PATH")
    monkeypatch.delenv("SM_CHROMIUM", raising=False)
    monkeypatch.setattr(anim.Path, "home", lambda: tmp_path / "home")
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    monkeypatch.setattr(anim, "OWN_BROWSERS", tmp_path / "ms-playwright")
    monkeypatch.setattr(anim, "STATE", {"installing": False, "error": ""})
    (tmp_path / ".chromium_ok").write_text("ok")
    return tmp_path


def install(monkeypatch):
    calls = []

    def run(cmd, **k):
        if "install" in cmd and "chromium" in cmd:
            calls.append(k["env"]["PLAYWRIGHT_BROWSERS_PATH"])
            browser(k["env"]["PLAYWRIGHT_BROWSERS_PATH"])
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(anim.subprocess, "run", run)
    anim.ensure_installed()
    for t in threading.enumerate():
        if t is not threading.current_thread() and t.daemon:
            t.join(5)
    return calls


def test_missing_folder_is_noticed_and_reinstalled(home, monkeypatch):
    assert not anim.available()
    assert install(monkeypatch) == [str(home / "ms-playwright")]
    assert anim.available() and anim.os.environ["PLAYWRIGHT_BROWSERS_PATH"] == str(home / "ms-playwright")
    assert install(monkeypatch) == []


def test_old_place_works_until_own_copy_is_ready(home, monkeypatch):
    browser(home / "home/Library/Caches/ms-playwright")
    assert anim.available() and "PLAYWRIGHT_BROWSERS_PATH" not in anim.os.environ
    assert len(install(monkeypatch)) == 1
    assert anim.os.environ["PLAYWRIGHT_BROWSERS_PATH"] == str(home / "ms-playwright")


def test_brainrot_waits_instead_of_rejecting_ideas(monkeypatch):
    called = []
    monkeypatch.setattr(brainrot, "cfg", lambda: {"on": True})
    monkeypatch.setattr(brainrot.db, "get_setting", lambda k, d=None: d)
    monkeypatch.setattr(brainrot, "_todo", lambda: [({"id": 1, "name": "x"}, None, None, None)])
    monkeypatch.setattr(brainrot, "make_one", lambda p: called.append(p))
    monkeypatch.setattr(anim, "available", lambda: False)
    monkeypatch.setattr(anim, "ensure_installed", lambda: called.append("install"))
    brainrot.run()
    assert called == ["install"] and not brainrot.STATE["running"]
