"""Krátke videá ako príbeh (29.12.2026): vypnuté nič nemení, zapnuté píše lepší model bez schém, slabý text sa raz opraví. Bez AI."""
import json
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import ai, content, db, recipe, story  # noqa: E402
from app.formats import numimals, quiz, wyr  # noqa: E402

GOOD = story.EXAMPLES.split('1. "')[1].split('"\n')[0]
LIST = ("The Titanic weighed 46,000 tons, as much as 230 blue whales. The ship had 16 compartments. The hull was made of 2,000 plates. "
        "The rudder weighed 100 tons. The engines burned 600 tons of coal. The ship carried 2,200 people. The Titanic weighed 46,000 tons.")


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db")
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db, "_con", None)
    monkeypatch.setattr(db, "_local", threading.local())


def long_idea(grp="Xplained"):
    pid = db.run("INSERT INTO projects(name,source_lang,languages,grp) VALUES('Ship Xplained','en','[\"en\"]',?)", (grp,))
    lid = db.run("INSERT INTO ideas(project_id,title,format,score) VALUES(?,'Long','long',8)", (pid,))
    db.run("INSERT INTO scripts(project_id,idea_id,lang,is_source,title,voiceover) VALUES(?,?,'en',1,'Long','LONG TEXT')", (pid, lid))
    return pid, lid


def reply(vo, title="The Warship That Sank Before It Sailed"):
    return {"title": title, "voiceover": vo, "test": [1, 1, 1, 1], "first_frame": "a ship tipping over", "hook": "h", "scenes": [{"visual": "ship"}],
            "description": "d", "caption": "c", "post": {"keywords": ["vasa"]}, "hashtags": "#a #b #c"}


def test_checks_tell_a_story_from_a_list():
    assert story.problems(GOOD) == []
    assert {"zvrat", "spojenie viet", "koniec", "čísla"} <= {k for k, _ in story.problems(LIST)}
    assert story.bad_title("You Won't Believe This Ship") and not story.bad_title("Why Plane Windows Have a Tiny Hole")


def test_off_by_default_and_only_for_xplained(monkeypatch):
    _, lid = long_idea()
    _, other = long_idea("N2N")
    asked = []
    monkeypatch.setattr(ai, "ask", lambda p, why, kind="creative", **k: asked.append((why, k.get("model"))) or {"scripts": [reply(GOOD)]})
    monkeypatch.setattr(content, "_teaser_picks", lambda p: [])
    content.run_task("teasers", {"idea_id": lid, "count": 1})
    db.set_setting("story", True)
    content.run_task("teasers", {"idea_id": other, "count": 1})
    assert [w for w, _ in asked] == ["teasers", "teasers"]


def test_story_is_written_fixed_once_and_marked(monkeypatch):
    pid, lid = long_idea()
    db.set_setting("story", True)
    asked = []

    def ask(p, why, kind="creative", model=None, **k):
        asked.append((why, model, p))
        return {"scripts": [{"n": 0, "voiceover": GOOD, "scenes": [{"visual": "new"}]}]} if why == "story-fix" else {"scripts": [reply(LIST)]}
    monkeypatch.setattr(ai, "ask", ask)
    r = content.run_task("teasers", {"idea_id": lid, "count": 1, "picks": []})
    assert [a[:2] for a in asked] == [("story", "claude-opus-5-6"), ("story-fix", "claude-opus-5-6")]
    assert '"anim"' not in asked[0][2] and "LONG TEXT" in asked[0][2]
    s = db.one("SELECT * FROM scripts WHERE idea_id=?", (r["idea_ids"][0],))
    assert s["voiceover"] == GOOD and json.loads(s["scenes"]) == [{"visual": "new"}] and json.loads(s["post"]) == {"keywords": ["vasa"], "story": 1}
    assert recipe.is_story(s) and not [k for k, ok, _, _ in recipe.script_checks(s, False) if not ok]
    assert content.shorten_short(r["idea_ids"][0]) is False and len(asked) == 2   # hotový príbeh už nikto neprepisuje


def test_old_stock_is_retold_but_drawn_video_stays(monkeypatch):
    pid, lid = long_idea()
    db.set_setting("story", True)
    ids = []
    for kino in ("", "{\"codes\":[]}"):
        i = db.run("INSERT INTO ideas(project_id,title,format,parent_id) VALUES(?,'Titanic: 46,000 Tons','short',?)", (pid, lid))
        db.run("INSERT INTO scripts(project_id,idea_id,lang,is_source,title,voiceover,scenes,kino) VALUES(?,?,'en',1,'Titanic: 46,000 Tons',?,'[]',?)", (pid, i, LIST, kino))
        ids.append(i)
    monkeypatch.setattr(ai, "ask", lambda p, why, **k: {"scripts": [reply(GOOD)]})
    assert [content.shorten_short(i) for i in ids] == [True, False]
    assert db.one("SELECT voiceover FROM scripts WHERE idea_id=?", (ids[0],))["voiceover"] == GOOD


def test_brainrot_texts():
    assert quiz._topic("Only Geniuses Pass This Ocean Quiz") == "Ocean" and quiz._topic(quiz.TEMPLATES[0].format(t="Human Body")) == "Human Body"
    assert not any("1%" in t or "Genius" in t for t in quiz.SEED)
    assert wyr._title("Have a clone", "Have a time pause button", 1) == "Have a clone or a time pause button? Both Have a Catch"
    assert wyr._title("Fly", "Be invisible", 0) == "Would You Rather: Fly or be invisible? (There's a Catch)"
    owl = next(a for a in numimals.animals() if a["name"].lower() == "owl")
    assert all(" a owl" not in numimals.texts(owl, k)["title"].lower() for k in range(1, 7))


def test_story_can_be_switched_on_from_the_app():
    from app import main
    main.api_settings({"story": True, "model_story": "claude-sonnet-5-6"})
    assert db.get_setting("story", False) is True and story.model() == "claude-sonnet-5-6"


def test_every_fourth_long_video_keeps_the_old_way_for_comparison():
    pid, _ = long_idea()
    longs = [db.run("INSERT INTO ideas(project_id,title,format) VALUES(?,'L','long')", (pid,)) for _ in range(8)]
    kids = [db.run("INSERT INTO ideas(project_id,title,format,parent_id) VALUES(?,'S','short',?)", (pid, x)) for x in longs]
    db.set_setting("story", {"on": True, "control": 4})
    assert [story.for_ideas([x]) for x in longs].count(False) == 2
    assert [story.for_ideas([x]) for x in kids] == [story.for_ideas([x]) for x in longs]   # krátke idú so svojím dlhým
    db.set_setting("story", {"on": False, "control": 4})
    assert not story.on() and story.brainrot_model() is None
