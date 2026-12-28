"""Skúška 3D videa mimo appky (nič v nej nemení): python tools/skuska3d.py DATA_PRIECINOK_APPKY BLENDER_PYTHON [ID_SCENARA] [--kontrola]
Z databázy appky len prečíta scenár s hlasom, video uloží do data/kino3d tohto priečinka. --kontrola = len zábery a náhľady, bez vykreslenia."""
import json
import sqlite3
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import audio, brand, db, explainer, kino, kino3d, media  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith("--")]
src = sqlite3.connect(f"file:{Path(args[0]) / 'app.db'}?mode=ro", uri=True)
src.row_factory = sqlite3.Row
for r in src.execute("SELECT key, value FROM settings WHERE key IN ('claude_path','model_cheap','kino_blind_model')"):
    db.run("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (r["key"], r["value"]))
db.set_setting("kino3d", {"projects": [], "python": args[1]})
q = "SELECT s.*, p.name pname, p.color, p.design_colors, i.first_frame FROM scripts s JOIN projects p ON p.id=s.project_id LEFT JOIN ideas i ON i.id=s.idea_id WHERE s.voice_path!='' AND "
if len(args) < 3:
    print("Scenáre s hlasom na Ocean Xplained, z ktorých ešte nie je video:")
    for r in src.execute(q + "p.name LIKE 'Ocean Xplained%' AND COALESCE(i.format,'short')!='long' AND i.status!='rejected' AND NOT EXISTS (SELECT 1 FROM videos v WHERE v.script_id=s.id) ORDER BY s.id DESC LIMIT 15"):
        print(r["id"], "|", r["title"], "|", (r["voiceover"] or "")[:300], "| prvá snímka:", r["first_frame"])
    sys.exit()
s = dict(src.execute(q + "s.id=?", (int(args[2]),)).fetchone())
opening = kino.opening
kino.opening = lambda x: ("\n\nPLANNED FIRST PICTURE (use it, or a clearly stronger one of the same thing; it must already stand like this at time 0): " + s["first_frame"]) if s["first_frame"] else ""
t0 = time.time()
kino3d.WORK.mkdir(parents=True, exist_ok=True)
if "--kontrola" in sys.argv:
    total, words = media.duration(s["voice_path"]), media.word_times(s["voice_path"], s["voiceover"])
    f3 = kino3d.film_for(s, kino.plan(words, total), words, total, s["pname"])
    if f3:
        d = kino3d._folder(s["id"], f3)
        kino3d.stills(d, f3)
        print("PREHĽAD", d / "zabery.jpg")
else:
    out = kino3d.test_file(s["id"])
    acc = brand.accent(json.loads(s["design_colors"] or "[]") or [s["color"]], s["color"])
    r = kino3d.make(s, out, acc, s["pname"], step=lambda x: print(round(time.time() - t0), "s:", x, flush=True))
    if r:
        audio.finish(out, s["voice_path"], kino.CUTS.get(str(out), []), s["idea_id"], True, events=explainer.EVENTS.get(str(out)), long=False)
    print("VIDEO", out if r else "nevyšlo")
print("trvanie", round(time.time() - t0), "s; AI:", json.dumps([dict(x) for x in db.q("SELECT purpose, model, input_tokens, output_tokens, cached, ok FROM ai_log ORDER BY id")]))
