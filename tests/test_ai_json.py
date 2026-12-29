"""Drobná chyba v odpovedi AI nesmie zastaviť výrobu (29.12.2026: „Expecting ',' delimiter“)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import ai, db, main  # noqa: E402


@pytest.mark.parametrize("text, want", [
    ('{"a": "He said "no", and left", "b": 1}', {"a": 'He said "no", and left', "b": 1}),
    ('{"a": "The "Vasa" sank.", "b": ["x "y" z", "w"]}', {"a": 'The "Vasa" sank.', "b": ['x "y" z', "w"]}),
    ('{"a": "one"\n "b": "two"}', {"a": "one", "b": "two"}),
    ('{"s": [{"a": 1} {"a": 2}]}', {"s": [{"a": 1}, {"a": 2}]}),
    ('{"a": [1, 2,], "b": 3,}', {"a": [1, 2], "b": 3}),
    ('```json\n{"a": "line\nbreak"}\n```', {"a": "line\nbreak"}),
    ('Here it is: {"a": "ok"} Enjoy!', {"a": "ok"}),
])
def test_small_mistakes_are_repaired(text, want):
    assert ai.extract_json(text) == want


@pytest.mark.parametrize("text", ["no json here", '{"a": "cut off in the mid', '{"a" 1}'])
def test_hopeless_answer_is_a_clear_error(text):
    with pytest.raises(ai.AIError):
        ai.extract_json(text)


@pytest.mark.parametrize("err, done", [("AI vrátila neplatný JSON", ["1", "2", "3"]), ("Dosiahnutý limit Max plánu.", ["1"])])
def test_one_bad_channel_does_not_stop_the_others(monkeypatch, err, done):
    seen = []

    def project(pid, c):
        seen.append(pid)
        if pid == "1":
            raise ai.AIError(err)
    monkeypatch.setattr(db, "get_setting", lambda k, d=None: {"auto_produce": {"1": {}, "2": {}, "3": {}}}.get(k, d))
    monkeypatch.setattr(main.nightly, "in_window", lambda: True)
    monkeypatch.setattr(main.nightly, "cfg", lambda: {"workers": 1})
    monkeypatch.setattr(main.nightly, "keep_awake", lambda x: None)
    monkeypatch.setattr(main.nightly, "awake_tick", lambda: None)
    monkeypatch.setattr(main.anim, "available", lambda: True)
    monkeypatch.setattr(main, "_prod_resume", lambda c: None)
    monkeypatch.setattr(main, "_prod_project", project)
    monkeypatch.setattr(main, "JOBS", {})
    monkeypatch.setattr(main, "PROD", dict(main.PROD, running=False, wait_until=0, log=[], drain=False))
    main._produce_once()
    assert seen == done and err in main.PROD["step"] and main.PROD["wait_until"] > 0 and not main.PROD["running"]
