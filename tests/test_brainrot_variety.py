"""Po sebe idúce videá jedného Brainrot kanála nesmú vyzerať rovnako (Oliver 28.12.2026)."""
import pytest

from app.formats import _canvas, colormix, colorwar, press, quiz, softbody


@pytest.mark.parametrize("mod,key,kinds", [(softbody, "test", 12), (colorwar, "mode", 5), (press, "mode", 4), (colormix, "mode", 3)])
def test_neighbours_differ(monkeypatch, tmp_path, mod, key, kinds):
    seen = []

    def fake(name, data, out, **k):
        seen.append(data)
        return {"title": "Video", "description": "", "duration": 20}
    monkeypatch.setattr(_canvas, "render", fake)
    for i in range(100, 140):
        assert mod.make({"id": i, "title": mod.SEED[0]}, tmp_path / "v.mp4")["ok"]
    got = [d[key] for d in seen]
    assert len(set(got)) == kinds
    assert all(a != b for a, b in zip(got, got[1:]))
    looks = [tuple((k, str(v)) for k, v in d.items() if k not in ("seed", "title", "colors")) for d in seen]
    assert len(set(looks)) >= 12


def test_quiz_games(monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr(_canvas, "render", lambda n, d, o, **k: seen.append(d) or {"title": "Q", "description": "", "duration": 30})
    for i in (0, 2, 3):
        assert quiz.make({"id": i, "title": "Space Quiz"}, tmp_path / "v.mp4")["ok"]
    assert [d["mode"] for d in seen] == ["cups", "flags", "odd"]
    names = seen[1]["names"]
    assert all(x in names for x in quiz.EASY + quiz.MEDIUM)


def test_sizecomp_modes(monkeypatch, tmp_path):
    from app.formats import sizecomp
    seen = []
    monkeypatch.setattr(_canvas, "render", lambda n, d, o, **k: seen.append((n, d.get("mode"))) or {"title": "S", "description": "", "duration": 30})
    for i in range(30, 42):
        assert sizecomp.make({"id": i, "title": sizecomp.SEED[0]}, tmp_path / "v.mp4")["ok"]
    assert all(a != b for a, b in zip(seen, seen[1:]))
    assert len(set(seen)) == 3


def test_domino_palettes_differ():
    from app.formats import domino
    pals = [domino.spec_for({"id": i, "title": "What will these dominoes reveal?"})["palette"] for i in range(20)]
    assert all(a != b for a, b in zip(pals, pals[1:]))
    js = (domino.HERE / "scene.js").read_text(encoding="utf-8")
    assert all(f"  {p}: {{ bg:" in js for p in domino.PALETTES)
