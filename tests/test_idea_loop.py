"""Kolobeh nápadov (28.12.2026): fakty, výber naslepo, krátke z dlhého, výroba nikdy nestojí. Bez AI a bez internetu."""
import json
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import ai, content, db, idealoop as il, main, radar  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db")
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db, "_con", None)
    monkeypatch.setattr(db, "_local", threading.local())
    il._t()


def project(name="Ships Xplained", grp="Xplained"):
    return db.run("INSERT INTO projects(name,source_lang,languages,grp) VALUES(?,'en','[\"en\"]',?)", (name, grp))


def facts(n=30):
    il._save("dyk", [(f"Ship {i}", f"the ship number {i} survived 3 storms despite a hole in its hull, only {i} sailors knew") for i in range(n)])


def video(pid, title, views, stayed, ref=None):
    acc = db.run("INSERT INTO accounts(platform,name,project_id) VALUES('youtube','a',?)", (pid,))
    i = db.run("INSERT INTO ideas(project_id,title,hook,format,status,source_ref) VALUES(?,?,?,'short','scripted',?)", (pid, title, title, json.dumps(ref or {})))
    s = db.run("INSERT INTO scripts(project_id,idea_id,lang,is_source,title) VALUES(?,?,'en',1,?)", (pid, i, title))
    v = db.run("INSERT INTO videos(project_id,lang,title,file_path,script_id) VALUES(?,'en',?,?,?)", (pid, title, title, s))
    p = db.run("INSERT INTO posts(video_id,account_id,scheduled_at,status) VALUES(?,?,datetime('now','localtime','-2 day'),'done')", (v, acc))
    db.run("INSERT INTO post_stats(post_id,views,stayed_pct,error) VALUES(?,?,?,'')", (p, views, stayed))


def fake_ai(calls, order_best=("new",)):
    def ask(prompt, purpose, *a, **k):
        calls.append(purpose)
        if purpose == "loop-ideas":
            return {"ideas": [{"src": f"F{i + 1}", "twist": "survives", "title": f"Famous thing number {i} alpha{i} beta{i}", "claim": f"claim {i}", "frame": "pic", "wiki": "X"} for i in range(12)]
                    + [{"src": "F999", "title": "made up source", "claim": "x"}, {"src": "", "title": "no source", "claim": "x"}]}
        if purpose == "loop-judge":
            lines = [x.split(". ", 1) for x in prompt.split("IDEAS:")[1].split("First answer")[0].strip().split("\n")]
            key = lambda t: 0 if t.startswith("Good") else 2 if t.startswith("Bad") else 1
            ids = [int(n) for n, t in sorted(lines, key=lambda x: key(x[1]))]
            return {"order": ids, "test": {str(i): [1, 1, 1, 0] for i in ids}}
        if purpose == "loop-facts":
            return {"1": "no", "2": "ok", "3": "ok", "4": "ok", "5": "ok"}
        raise AssertionError(purpose)
    return ask


def test_wikipedia_text_becomes_plain_facts():
    w = ("* ... that '''[[RMS Olympic|the Olympic]]''' ''(pictured)'' rammed and sank a [[submarine]]? <!-- x -->\n"
         "* ... that {{convert|5|km}} of rope<ref>a</ref> held '''[[Bridge X]]'''?\nnonsense")
    assert il.parse_dyk(w) == [("RMS Olympic", "the Olympic rammed and sank a submarine"), ("Bridge X", "5 km of rope held Bridge X")]
    assert il.parse_unusual("| '''[[Bir Tawil]]'''\n| Land that [[Egypt]] does not want.\n|-") == [("Bir Tawil", "Bir Tawil: Land that Egypt does not want.")]
    m = il.parse_misconceptions("* The [[Great Wall of China]] is not visible from the Moon.<ref>x</ref> It is about as wide as a road, so nobody can see it.")
    assert m[0][0] == "Great Wall of China" and m[0][1].startswith("The Great Wall of China is not visible")


def test_facts_go_to_the_right_channel_and_do_not_repeat():
    ships, brain = project(), project("Brain Xplained")
    facts(50)
    il._save("dyk", [("Sleep", "a man stayed awake for 11 days and his brain recovered after only 14 hours")])
    il._save("dyk", [("Bad", "the captain of the ship committed a massacre of the whole crew in 1700")])
    P = lambda i: dict(content._project(i))
    a, b = il.pick_facts(P(ships), 20), il.pick_facts(P(ships), 20)
    assert len(a) == 20 and not {x["id"] for x in a} & {x["id"] for x in b}
    assert [x["item"] for x in il.pick_facts(P(brain), 20)] == ["Sleep"]
    assert not db.one("SELECT 1 x FROM facts WHERE item='Bad'")


def test_round_keeps_only_a_few_checked_ideas(monkeypatch):
    pid = project()
    facts()
    for i in range(12):   # 8 najlepších ide do zadania ako vzor, na skúšku sudcu ostanú iné
        video(pid, f"Good {i}", 3000 + i, 55)
        video(pid, f"Bad {i}", 100, 12)
    calls = []
    monkeypatch.setattr(ai, "ask", fake_ai(calls))
    monkeypatch.setattr(il, "article", lambda t, c, chars=1500: "Long enough source text about the famous thing that supports the claim fully.")
    dry = il.round_(pid, "long", save=False)
    assert dry["made"] == [] and len(dry["picked"]) == 2 and dry["candidates"] == 12 and dry["judge"]["anchors"] == "16/16"
    r = il.round_(pid, "long")
    rows = db.q("SELECT * FROM ideas WHERE source='loop'")
    assert len(rows) == len(r["made"]) == 2 and {x["status"] for x in rows} == {"approved"} and rows[0]["format"] == "long"
    assert "CHECKED SOURCE" in content.scripts_prompt({"idea_ids": [rows[0]["id"]]})
    db.run("INSERT INTO ideas(project_id,title,format,status,score) VALUES(?,'old',?,'approved',10)", (pid, "long"))
    assert main._prod_pick(pid, "long", 1)[0] == [rows[0]["id"]] or db.get_setting("precise_only", True)


def test_unreliable_judge_passes_nothing(monkeypatch):
    pid = project()
    for i in range(3):
        video(pid, f"Good {i}", 3000 + i, 55)
        video(pid, f"Bad {i}", 100, 12)
    n = []

    def ask(prompt, purpose, *a, **k):
        n.append(k.get("model"))
        lines = [x.split(". ", 1) for x in prompt.split("IDEAS:")[1].split("First answer")[0].strip().split("\n")]
        return {"order": [int(a) for a, t in sorted(lines, key=lambda x: not x[1].startswith("Bad"))], "test": {}}
    monkeypatch.setattr(ai, "ask", ask)
    passed, info = il.judge([f"idea {i}. x" for i in range(10)], 2)
    assert passed == [] and not info["ok"] and n == ["sonnet", "sonnet"]   # druhý pokus, potom radšej nič


def test_off_or_other_group_changes_nothing(monkeypatch):
    pid, other = project(), project("Domino", "Brainrot")
    monkeypatch.setattr(ai, "ask", lambda *a, **k: pytest.fail("AI sa nemá volať"))
    assert il.ensure(pid, "short") == 0 and not il.active(pid)
    db.set_setting("idea_loop", {"on": True})
    assert il.active(pid) and not il.active(other) and il.ensure(other, "short") == 0


def test_failed_round_does_not_stop_production_and_waits(monkeypatch):
    pid = project()
    facts()
    db.set_setting("idea_loop", {"on": True})
    n = []

    def boom(*a, **k):
        n.append(1)
        raise ai.AIError("limit")
    monkeypatch.setattr(ai, "ask", boom)
    assert il.ensure(pid, "short") == 0 and il.ensure(pid, "short") == 0 and len(n) == 1 and "limit" in il.STATE["error"]


def test_teasers_are_written_for_the_chosen_ideas(monkeypatch):
    pid = project()
    lid = db.run("INSERT INTO ideas(project_id,title,format,score) VALUES(?,'Titanic lifeboats','long',8)", (pid,))
    db.run("INSERT INTO scripts(project_id,idea_id,lang,is_source,title,voiceover) VALUES(?,?,'en',1,'Titanic lifeboats','text')", (pid, lid))
    seen = []

    def ask(prompt, purpose, *a, **k):
        seen.append(purpose)
        if purpose == "loop-teasers":
            return {"ideas": [{"title": f"Thing{i} word{i} item{i}", "claim": f"claim {i}", "twist": "scale", "fact": ""} for i in range(10)]}
        if purpose == "loop-judge":
            return {"order": list(range(1, 11)), "test": {str(i): [1, 1, 1, 1] for i in range(1, 11)}}
        assert "exactly these chosen ideas" in prompt and "STEP 1" not in prompt and '"candidates"' not in prompt
        return {"scripts": [{"title": f"Final{i} text{i}", "voiceover": "v", "test": [1, 1, 1, 1], "first_frame": "f"} for i in range(3)]}
    monkeypatch.setattr(ai, "ask", ask)
    db.set_setting("idea_loop", {"on": True})
    r = content.run_task("teasers", {"idea_id": lid, "count": 3})
    assert r["created"] == 3 and seen == ["loop-teasers", "loop-judge", "teasers"]
    assert json.loads(db.one("SELECT source_ref FROM ideas WHERE id=?", (r["idea_ids"][0],))["source_ref"])["twist"] == "scale"
    assert "STEP 1: list 8" in content.teasers_prompt({"idea_id": lid})


def test_learning_counts_what_kept_viewers():
    pid = project()
    for i in range(6):
        video(pid, f"a{i}", 1000, 50, {"twist": "myth", "kind": "fact"})
        video(pid, f"b{i}", 1000, 20, {"twist": "price", "kind": "hit"})
        video(pid, f"c{i}", 1000, 35, {"twist": "scale", "kind": "winner"})
    t = [x["key"] for x in il.lessons() if x["by"] == "twist"]
    assert t == ["myth", "scale", "price"] and "myth (50 % stayed" in il.lessons_text()


def test_collect_reads_archive_and_lists_once(monkeypatch):
    pages = []

    def api(**p):
        if p["action"] == "query":
            return {"query": {"allpages": [{"title": p["apprefix"] + " history"}]}}
        pages.append(p["page"])
        t = "* ... that '''[[Ship]]''' of " + p["page"][-20:].replace("/", " ") + " crossed the ocean without a captain?"
        return {"parse": {"title": p["page"], "wikitext": t}}
    monkeypatch.setattr(il, "_api", api)
    monkeypatch.setattr(il.time, "sleep", lambda s: None)
    r = il.collect()
    assert r["total"] >= 36 and not r["errors"]
    k = len(pages)
    il.collect()
    assert len(pages) - k == 3   # dva posledné mesiace a jeden starší
    assert "facts" in radar.JOBS
