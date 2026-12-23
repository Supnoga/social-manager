"""Zoznam záberov zo spoločnej knižnice (app/kino_film.py): kontrola, dokreslenie chýbajúcej veci, návrat k starému postupu. Bez AI a bez prehliadača."""
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import kino, kino_film as kf  # noqa: E402

PL = [(0, 2, [{"w": "Card", "s": .1, "e": .4}]), (2, 4, [{"w": "safe", "s": 2.1, "e": 2.4}])]
FILM = {"cast": {"a": {"skin": 1}}, "shots": [
    {"at": "shop", "do": [["who", "a", {"arms": "hold", "hold": ["thing", "ticketx", {}]}]]},
    {"at": "city", "do": [["pic", "stopwatch", {}], ["text", "SAFE", {"at": "@safe"}]]}],
    "need": [{"name": "ticketx", "kind": "thing", "look": "red ticket", "size": "300x200"}]}
CODE = "NEW['ticketx']=(o,t)=>{rrf(-150,-200,300,200,'#E23D2E')};"


def run(tmp_path, monkeypatch, answers, look=None, tests=None):
    monkeypatch.setattr(kf, "STORE", tmp_path / "things.json")
    asked, tests = [], list(tests or [])

    def ask(p, why, system, raw):
        asked.append(why)
        return copy.deepcopy(answers.pop(0))
    test = lambda code, **k: tests.pop(0) if tests else []
    out = kf.write({"id": 1, "title": "x", "lang": "en"}, PL, [], 4, "#fff", "Scam Xplained", ask, test, lambda c: look, kino.clean, kino.static_errors)
    return out, asked


def test_new_thing_is_drawn_once_and_kept(tmp_path, monkeypatch):
    out, asked = run(tmp_path, monkeypatch, [FILM, CODE])
    assert out.startswith(kf.MARK) and "NEW['ticketx']" in out and "pic('stopwatch')" in out
    assert asked == ["kino-film", "kino"] and "ticketx" in kf.saved()
    out, asked = run(tmp_path, monkeypatch, [FILM])   # druhé video ju už len použije
    assert asked == ["kino-film"] and "NEW['ticketx']" in out


def test_bad_list_is_fixed_or_given_up(tmp_path, monkeypatch):
    bad = copy.deepcopy(FILM)
    bad["shots"][1]["do"][0][1] = "qqqq"
    out, asked = run(tmp_path, monkeypatch, [bad, FILM, CODE])
    assert out and asked[:2] == ["kino-film", "kino-film-fix"]
    out, _ = run(tmp_path, monkeypatch, [bad, bad])
    assert out is None


def test_flagged_shot_changes_and_its_new_thing_is_not_kept(tmp_path, monkeypatch):
    fix = {"shots": {"1": {"at": "home", "do": [["who", "a", {}]]}, "2": {"at": "sea", "do": [["who", "a", {}]]}}}
    out, _ = run(tmp_path, monkeypatch, [FILM, CODE, fix], look={"bad": [{"shot": 1, "why": "ugly"}]})
    assert '"at": "home"' in out and '"at": "city"' in out and "ticketx" not in kf.saved()


def test_unsafe_code_is_refused(tmp_path, monkeypatch):
    out, _ = run(tmp_path, monkeypatch, [FILM, "NEW['ticketx']=(o,t)=>{fetch('x')};", "nothing"])
    assert out is None


def test_picture_is_reviewed_after_a_code_fix(tmp_path, monkeypatch):
    """23.12.2026: keď prvá skúška našla chybu, video išlo von bez kontroly obrazu."""
    monkeypatch.setattr(kf, "STORE", tmp_path / "things.json")
    good = lambda at: {"shots": {"2": {"at": at, "do": [["who", "a", {}]]}}}
    answers, asked, looks = [FILM, CODE, good("home"), good("sea")], [], []

    def ask(p, why, system, raw):
        asked.append(why)
        return copy.deepcopy(answers.pop(0))
    first = [True]

    def test(code, shots=None, still=None):
        if first and shots is not None:
            first.pop()
            shots.add(2)
            return ["shot 2 is empty"]
        return []

    def look(code):
        looks.append(code)
        return {"bad": [{"shot": 2, "why": "face covered"}]}
    out = kf.write({"id": 1, "title": "x", "lang": "en"}, PL, [], 4, "#fff", "Scam Xplained", ask, test, look, kino.clean, kino.static_errors)
    assert len(looks) == 1 and '"at": "home"' in looks[0]
    assert asked == ["kino-film", "kino", "kino-film-fix", "kino-film-fix"] and '"at": "sea"' in out


def test_people_pictures_are_refused():
    film = {"cast": {}, "shots": [{"at": "city", "do": [["pic", "person_biking", {}], ["pic", "bicycle", {}]]}]}
    errs = kf.problems(film, 1)
    assert len(errs) == 1 and "person_biking" in errs[0]
