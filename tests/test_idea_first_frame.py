"""Test nápadu a prvá snímka (26.12.2026): známka zo 4 odpovedí, výroba nestojí, kontrola prvej snímky naslepo. Bez AI a bez prehliadača."""
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import ai, content, db, explainer, kino, stats  # noqa: E402

PL = [(0, 2, [{"w": "Titanic", "s": .1, "e": .4}]), (2, 4, [{"w": "sinks", "s": 2.1, "e": 2.4}])]


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "t.db")
    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db, "_con", None)
    monkeypatch.setattr(db, "_local", threading.local())


def project(name="Ship Xplained"):
    return db.run("INSERT INTO projects(name,source_lang,languages,grp) VALUES(?,'en','[\"en\"]','Xplained')", (name,))


def test_score_comes_from_the_four_answers():
    assert [content.test_score(t) for t in ([1, 1, 1, 1], [1, 0, 1, 1], [0, 0, 1, 1], None, [1, 1])] == [9, 6, 3, None, None]


def test_ideas_keep_first_frame_and_production_never_runs_dry():
    pid = project()
    content.ideas_apply({"project_id": pid}, {"ideas": [
        {"title": "a", "test": [1, 1, 1, 1], "first_frame": "Titanic breaking in half", "score": 2}] + [{"title": t, "test": [1, 0, 1, 1]} for t in "bcde"]})
    ok = content.approve_new(pid, set())
    rows = db.q("SELECT title, score, status, first_frame FROM ideas WHERE project_id=? ORDER BY id", (pid,))
    assert (rows[0]["score"], rows[0]["status"], rows[0]["first_frame"]) == (9, "approved", "Titanic breaking in half")
    assert len(ok) == 3 and sum(r["status"] == "approved" for r in rows) == 3   # jeden prešiel, dva najlepšie z ostatných
    assert "IDEA TEST" in content.ideas_prompt({"project_id": pid}) and "IDEA TEST" not in content.ideas_prompt({"project_id": pid, "format": "long"})


def test_teasers_choose_from_candidates_and_save_the_picture():
    pid = project()
    lid = db.run("INSERT INTO ideas(project_id,title,format,score) VALUES(?,'Long','long',8)", (pid,))
    db.run("INSERT INTO scripts(project_id,idea_id,lang,is_source,title,voiceover) VALUES(?,?,'en',1,'Long','text')", (pid, lid))
    p = content.teasers_prompt({"idea_id": lid, "count": 3})
    assert "list 8 different candidate ideas" in p and "first_frame" in p
    r = content.teasers_apply({"idea_id": lid, "count": 3}, {"candidates": [{"idea": "x", "test": [0, 0, 0, 0]}], "scripts": [
        {"title": "Titanic: 2 halves", "voiceover": "v", "test": [1, 1, 1, 1], "first_frame": "Titanic breaking"}]})
    i = db.one("SELECT * FROM ideas WHERE id=?", (r["idea_ids"][0],))
    assert (i["score"], i["first_frame"], i["parent_id"]) == (9, "Titanic breaking", lid)
    assert "Titanic breaking" in kino.opening({"idea_id": i["id"]}) and kino.OPENING in kino.opening({"idea_id": i["id"], "_ab": "film"})
    assert kino.opening({"idea_id": lid}) == "" and kino.opening({"_ab": "film"}) == kino.OPENING


def test_empty_first_frame_is_sent_back(monkeypatch):
    monkeypatch.setattr(kino, "page", lambda *a, **k: "")
    monkeypatch.setattr(explainer, "capture_job", lambda job: ({0: .9, 1: .9}, {"first": .02} if job.get("first") else {}))
    bad = set()
    errs = kino.test("const SHOTS=[]", PL, [], 4, "#fff", shots=bad)
    assert len(errs) == 1 and "very first frame" in errs[0] and bad == {1}
    assert kino.test("const SHOTS=[]", PL, [], 4, "#fff", wide=True) == []


def test_reviewer_hears_what_the_stranger_saw(monkeypatch):
    asked = []

    def fake_test(*a, sheet=None, first=None, **k):
        Path(sheet).write_bytes(b"x")
        Path(first).write_bytes(b"x")
        return []

    def ask(p, why, **k):
        asked.append((why, p))
        return {"see": "grey box", "happens": "nothing", "about": "no idea"} if why == "kino-first" else {"bad": [{"shot": 1, "why": "w"}]}
    monkeypatch.setattr(kino, "test", fake_test)
    monkeypatch.setattr(ai, "ask", ask)
    r = kino._look("c", {"title": "Titanic: 2 halves"}, PL, PL, [], 4, "#fff", False, (0, 2))
    assert r["bad"] and [w for w, _ in asked] == ["kino-first", "kino-review"]
    assert "Titanic" not in asked[0][1] and "grey box" in asked[1][1] and "Titanic: 2 halves" in asked[1][1]


def test_winners_are_videos_where_people_stayed():
    pid = project()
    aid = db.run("INSERT INTO accounts(project_id,platform,name) VALUES(?,'youtube','x')", (pid,))
    for k in range(10):
        v = db.run("INSERT INTO videos(project_id,title,file_path,duration,status) VALUES(?,?,'x',25,'ready')", (pid, f"T{k}"))
        q = db.run("INSERT INTO posts(video_id,account_id,scheduled_at,status) VALUES(?,?,datetime('now'),'done')", (v, aid))
        db.run("INSERT INTO post_stats(post_id,views,error,stayed_pct) VALUES(?,?,'',?)", (q, 1000 + k, 50 if k < 5 else 30))
    t = stats.group_winners(pid)
    assert "T4" in t and "T9" not in t
