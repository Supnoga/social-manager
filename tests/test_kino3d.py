"""Krátke 3D videá (app/kino3d.py): údaje od AI sa prekontrolujú, časy slov sa prepočítajú, zlé video neprejde. Bez AI a bez Blendera."""
import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import ai, kino3d as k3  # noqa: E402
from app.stage3d import shots as ready  # noqa: E402

W = [{"w": "Anchor", "s": .1, "e": .5}, {"w": "falls.", "s": .6, "e": 1.2}, {"w": "Cable", "s": 2.1, "e": 2.6}, {"w": "snaps.", "s": 3.0, "e": 3.6}]
PL = [(0, 2, W[:2]), (2, 4, W[2:])]
FILM = {"shots": [
    {"place": "seabed", "do": [{"t": "anchor", "id": "a", "at": [0, 0, 6], "go": [{"at": "@falls", "to": [0, 0, 0], "ease": "fall"}]}, {"fx": "dust", "at": [0, 0, 0], "t": "@falls+.5"}],
     "cam": {"on": "a", "shake": "@falls+.5"}},
    {"place": "seabed", "do": [{"t": "tin_can", "id": "c", "mv": "bob"}, {"rope": [["c", 0, 0, 1], [3, 0, 0]]}], "cam": {"on": "c"}}],
    "things": {"tin_can": {"d": "a tin can", "parts": [{"s": "cyl", "r": 1, "h": 2, "at": [0, 0, 1], "mat": "steel"}]}}}


@pytest.fixture(autouse=True)
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(k3, "STORE", tmp_path / "things.json")
    monkeypatch.setattr(k3, "WORK", tmp_path / "work")
    (tmp_path / "work").mkdir()


def test_words_become_times_and_new_thing_goes_along():
    f3, errs, new = k3.compile_film(FILM, PL, [[1.1], []], 4)
    assert not errs and list(new) == ["tin_can"] and "tin_can" in f3["things"]
    a = f3["shots"][0]
    assert a["do"][0]["go"][0]["at"] == .6 and a["do"][1]["t"] == 1.1 and a["cam"]["shake"] == 1.1 and a["cuts"] == [1.1]
    assert ("bang", 1.1) in k3.events(f3, W)


@pytest.mark.parametrize("change,want", [
    (lambda f: f["shots"][0]["do"][0].update(t="unicorn"), "unknown thing"),
    (lambda f: f["shots"][0]["do"][0]["go"][0].update(at="@never"), "not spoken"),
    (lambda f: f["shots"][0]["cam"].update(on="x"), "cam.on"),
    (lambda f: f["shots"][1]["do"][1].update(rope=[["zz", 0, 0, 0], [1, 1, 1]]), "not the id"),
    (lambda f: f["things"]["tin_can"]["parts"][0].update(s="python"), "unknown shape"),
    (lambda f: f["things"]["tin_can"]["parts"][0].update(h="1e9"), "measures"),
    (lambda f: f["shots"].pop(), "exactly 2")])
def test_wrong_data_is_refused(change, want):
    f = copy.deepcopy(FILM)
    change(f)
    f3, errs, _ = k3.compile_film(f, PL, [[], []], 4)
    assert f3 is None and want in " ".join(errs)


def flow(monkeypatch, answers, geo, look):
    asked = []

    def ask(p, why, **k):
        asked.append(why)
        return copy.deepcopy(answers.pop(0))
    monkeypatch.setattr(ai, "ask", ask)
    monkeypatch.setattr(k3, "geometry", lambda d: dict(geo.pop(0)))
    monkeypatch.setattr(k3, "blind", lambda f: "")
    monkeypatch.setattr(k3, "stills", lambda d, f: ("a", "b", {}))
    monkeypatch.setattr(k3, "_look", lambda *a: {k: v if isinstance(v, tuple) else (v, True) for k, v in look.pop(0).items()})
    s = {"id": 7, "title": "x", "idea_id": 0}
    return k3.film_for(s, PL, W, 4, "Ocean Xplained"), asked


def test_good_film_costs_one_call_and_is_reused(monkeypatch):
    f3, asked = flow(monkeypatch, [FILM], [{}], [{}])
    assert f3 and asked == ["kino3d"] and "tin_can" in k3.saved()
    f3, asked = flow(monkeypatch, [], [], [])
    assert f3 and asked == []


def test_bad_shot_is_changed_and_ugly_thing_not_kept(monkeypatch):
    fix = {"shots": {"2": dict(FILM["shots"][0], do=[{"t": "anchor", "id": "a", "mv": "shake"}], cam={"on": "a"})}}
    f3, asked = flow(monkeypatch, [FILM, fix], [{}, {}], [{2: "a heap of parts"}, {}])
    assert asked == ["kino3d", "kino3d-fix"] and f3["shots"][1]["do"][0]["t"] == "anchor" and not k3.saved()


def test_one_broken_repair_does_not_lose_the_others(monkeypatch):
    good = dict(FILM["shots"][0], do=[{"t": "anchor", "id": "a", "mv": "shake"}], cam={"on": ["a", "gone"]})
    fix = {"shots": {"1": dict(good, do=[{"t": "unicorn", "id": "a"}]), "2": good}}
    f3, _ = flow(monkeypatch, [FILM, fix], [{}, {}], [{1: "x", 2: "y"}, {}])
    assert f3["shots"][1]["cam"]["on"] == ["a"] and f3["shots"][0]["do"][0]["t"] == "anchor" and len(f3["shots"][0]["do"]) == 2


def test_worse_repair_is_not_used_and_small_things_cost_nothing(monkeypatch):
    fix = {"shots": {"2": dict(FILM["shots"][1], do=[{"t": "crab", "id": "c", "mv": "bob"}])}}
    f3, _ = flow(monkeypatch, [FILM, fix, fix], [{}, {1: "off"}, {1: "off"}], [{2: "x"}, {2: "x"}, {2: "x"}])
    assert f3["shots"][1]["do"][0]["t"] == "tin_can"


def test_small_remarks_do_not_cost_a_repair(monkeypatch):
    f3, asked = flow(monkeypatch, [FILM], [{}], [{2: ("could be nicer", False)}])
    assert f3 and asked == ["kino3d"]


def test_video_that_stays_bad_is_given_up(monkeypatch):
    fix = {"shots": {}}
    f3, _ = flow(monkeypatch, [FILM, fix, fix], [{1: "out", 2: "out"}] * 3, [{}, {}, {}])
    assert f3 is None and not (k3.WORK / "7.json").exists()


def test_library_is_valid():
    lib = k3.library()
    assert len(lib) >= 60
    for n, v in lib.items():
        assert v.get("parts") or (k3.DIR / "models" / f"{v['model']}.npz").exists(), n
        for p in v.get("parts") or []:
            if not isinstance(p.get("mat"), str) or p["mat"] != "earth":
                assert not k3.bad_part(p), (n, k3.bad_part(p))
    json.loads(k3.EXAMPLE[k3.EXAMPLE.index('{"shots"'):])


def test_off_by_default_and_never_for_long(monkeypatch):
    monkeypatch.setattr(k3, "python", lambda: "/x")
    monkeypatch.setattr(k3, "cfg", lambda: {"projects": [5]})
    assert k3.enabled(5) and not k3.enabled(6) and not k3.enabled(5, True)
    monkeypatch.setattr(k3, "cfg", lambda: {})
    assert not k3.enabled(5)


def test_guide_knows_diving_things_and_beat():
    g, lib = k3.guide(), k3.library()
    for t in ("penguin_swim", "freediver", "dive_sled", "plate", "heart"):
        assert t in lib and t + " (" in g
    assert lib["depth_line"]["line"] and "beat" in k3.MVS and "never ask for them" in k3.LOOK


def test_side_things_from_geometry_do_not_reject(monkeypatch):
    f3, asked = flow(monkeypatch, [FILM], [{1: "small: ice_floe: cut off", 2: "small: x goes through y"}], [{}])
    assert f3 and asked == ["kino3d"]


def test_geometry_puts_serious_first(monkeypatch, tmp_path):
    rows = [{"shot": 1, "why": "side", "soft": 1}, {"shot": 1, "why": "hero"}, {"shot": 2, "why": "side", "soft": 1}]
    monkeypatch.setattr(k3, "_run", lambda *a: "CHECK " + json.dumps(rows) + "\n")
    assert k3.geometry(tmp_path) == {1: "hero; side", 2: "small: side"}


def info(n):
    v = k3.library()[n]
    return {"lo": v["box"][0], "hi": v["box"][1], "flex": v.get("flex"), "real": v.get("real"), "go": v.get("go"), "spots": {"eye": [[-.1, -.5, 0], .2]} if n == "squid" else {}}


@pytest.mark.parametrize("kind", list(ready.KINDS))
@pytest.mark.parametrize("a,b", [("squid", "plate"), ("person", "whale"), ("cargo_ship", "eiffel_tower")])
def test_every_ready_shot_gives_valid_data(kind, a, b):
    for place in k3.PLACES:
        for dur in (.9, 3.2, 6):
            for i in range(2):
                sh = {"shot": kind, "a": a, "b": b, "place": place, "n": 5, "n2": 2, "ratio": 2, "of": "eye", "a_": 0, "b_": dur, "at": .5 if i else None}
                if kind in ("compare", "meet"):
                    sh.pop("of")
                s = ready.expand(sh, info, i)
                ids = {x["id"] for x in s["do"] if x.get("id")}
                on = s["cam"]["on"]
                assert s["place"] in k3.PLACES and (isinstance(on, str) and on in ids or all(isinstance(x, (int, float)) or x in ids for x in on))
                for x in s["do"]:
                    assert "rope" in x or x.get("fx") in k3.FX or x["t"] in k3.library()
                    assert all(g["at"] >= 0 and g["d"] > 0 for g in x.get("go", []))
                json.dumps(s)


def test_ready_shot_from_ai_is_checked_and_timed():
    ok = {"shots": [{"shot": "drop", "a": "anchor", "b": "car", "place": "land", "at": "@falls"}, {"shot": "dive", "a": "penguin", "place": "land"}]}
    f3, errs, _ = k3.compile_film(ok, PL, [[], []], 4)
    assert not errs and f3["shots"][0]["kind"]["at"] == .6 and f3["shots"][1]["place"] == "deep"
    for bad, want in (({"shot": "teleport", "a": "car"}, "unknown shot kind"), ({"shot": "compare", "a": "car", "place": "land"}, "unknown thing"), ({"shot": "depths", "a": "car", "b": "car"}, "ratio")):
        assert want in " ".join(k3.compile_film({"shots": [bad, ok["shots"][1]]}, PL, [[], []], 4)[1])


def test_true_size_compare_and_eye():
    s = ready.expand({"shot": "compare", "a": "whale", "b": "bus", "place": "deep", "a_": 0, "b_": 3}, info)
    long = {x["id"]: x["size"] * max(b - a for a, b in zip(*k3.library()[x["t"]]["box"])) for x in s["do"]}
    assert abs(long["a"] / long["b"] - 25 / 12) < .01
    e = ready.expand({"shot": "detail", "a": "squid", "of": "eye", "place": "deep", "a_": 0, "b_": 3}, info)
    assert e["cam"]["spot"][:3] == [-.1, -.5, 0]


def test_guide_is_short():
    g = k3.guide()
    assert len(g) < 24000 and all(f"- {k} (" in g for k in ready.KINDS)


def test_taper_as_one_number_and_night():
    p = {"s": "box", "size": [1, 1, 1], "taper": .6, "bevel": "x"}
    assert not k3.bad_part(p) and p["taper"] == [.6, .6] and "bevel" not in p
    f3, errs, _ = k3.compile_film({"shots": [{"shot": "dive", "a": "squid", "place": "midnight"}, {"shot": "dark", "a": "squid", "place": "midnight"}]}, PL, [[], []], 4)
    assert not errs and f3["shots"][0]["place"] == "midnight"
    s = ready.expand({"shot": "dive", "a": "squid", "place": "midnight", "a_": 0, "b_": 3}, info)
    assert s["place"] == "deep" and s["dark"] and any(x.get("t") == "glow_specks" for x in s["do"])


def test_dark_words_and_deep_animals_get_black_water():
    ws = [{"w": "nearly", "s": .1, "e": .4}, {"w": "black", "s": .5, "e": .9}]
    f3, _, _ = k3.compile_film({"shots": [{"shot": "hero", "a": "whale", "place": "deep"}, {"shot": "hero", "a": "whale", "place": "deep"}]}, [(0, 2, ws), (2, 4, W[2:])], [[], []], 4)
    assert [s["place"] for s in f3["shots"]] == ["midnight", "deep"]
    f3, _, _ = k3.compile_film({"shots": [{"shot": "hero", "a": "whale", "place": "deep"}, {"shot": "hero", "a": "squid", "place": "deep"}]}, PL, [[], []], 4)
    assert [s["place"] for s in f3["shots"]] == ["midnight"] * 2


def test_one_side_shot_left_is_accepted_after_a_repair(monkeypatch):
    f3, asked = flow(monkeypatch, [FILM, {"shots": {"2": FILM["shots"][1]}}], [{}, {}], [{2: "x"}, {2: "x"}])
    assert f3 and asked == ["kino3d", "kino3d-fix"]


def test_accepted_shot_is_not_rejected_later(monkeypatch):
    fix = {"shots": {"1": dict(FILM["shots"][0], cam={"on": "a"}), "2": dict(FILM["shots"][1], cam={"on": "zzz"})}}
    f3, asked = flow(monkeypatch, [FILM, fix], [{}, {}], [{1: "bad", 2: ("nicer", False)}, {2: "suddenly bad"}])
    assert f3 and asked == ["kino3d", "kino3d-fix"] and "shake" not in f3["shots"][0]["cam"] and f3["shots"][1]["cam"]["on"] == "c"
