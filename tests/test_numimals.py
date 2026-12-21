import json
from pathlib import Path

from app.formats import numimals as N


def test_titles_unique_and_map_back():
    assert len(N.animals()) >= 30
    assert len({t.lower() for t in N.SEED}) == len(N.SEED)
    for t in N.SEED:
        a, v = N._find({"title": t})
        assert N.title(a, v) == t


def test_animals_well_formed():
    for a in json.loads((Path(N.DIR) / "animals.json").read_text()):
        assert a["num"] and a["name"] and len(a["box"]) == 4
        assert any(i["k"] == "num" for i in a["items"])
        assert all(i["k"] in ("num", "line", "env") and i["d"].startswith("M") for i in a["items"])


def test_unknown_title_is_rejected():
    r = N.make({"title": "something else"}, "/tmp/x.mp4", {})
    assert r["ok"] is False and r["why"]
