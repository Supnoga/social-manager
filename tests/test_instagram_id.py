"""Pripojenie Instagramu, keď token neprezradí číslo účtu: použije sa číslo zo žiadosti alebo z nastavenia projektu."""
import sys
from pathlib import Path

import pytest
from fastapi import HTTPException

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import db, main  # noqa: E402
from app.platforms import meta  # noqa: E402


@pytest.fixture
def seen(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db")
    monkeypatch.setattr(db, "_con", None)
    monkeypatch.setattr(db._local, "con", None, raising=False)
    pid = db.run("INSERT INTO projects(name,color) VALUES('Hra','#FF6B00')")
    ids = []

    def fake(token, project_id=None, lang="", ig_id=None):
        ids.append(ig_id)
        return db.run("INSERT INTO accounts(platform,name,external_id,project_id) VALUES('instagram','@hra','9',?)", (project_id,))
    monkeypatch.setattr(meta, "connect_instagram", fake)
    yield pid, ids
    db._con.close()


def test_number_from_request_wins(seen):
    pid, ids = seen
    db.set_setting("ig_ids", {str(pid): "111"})
    main.instagram_connect({"token": "EAAx", "project_id": pid, "ig_id": "222"})
    assert ids == ["222"]


def test_number_from_project_setting(seen):
    pid, ids = seen
    main.instagram_connect({"token": "EAAx", "project_id": pid})
    main.api_settings({"ig_ids": {str(pid): "111"}})
    main.instagram_connect({"token": "EAAx", "project_id": pid})
    assert ids == [None, "111"]


def test_number_must_be_digits(seen):
    pid, ids = seen
    with pytest.raises(HTTPException):
        main.instagram_connect({"token": "EAAx", "project_id": pid, "ig_id": "me/accounts"})
    assert ids == []
