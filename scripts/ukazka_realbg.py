"""Ukážka „skutočné zábery v pozadí“ (2.12.2026) na už hotovom scenári. Nič nezapisuje do plánu ani na YouTube.
cd ~/Library/Application\ Support/SocialManager && <python appky> ukazka_realbg.py <script_id> ~/Desktop/ukazka
Vyrobí <out>-pred.mp4 (terajší vzhľad) a <out>-po.mp4 (so zábermi z Pixabay)."""
import json, sys, tempfile, subprocess
from pathlib import Path
import httpx
sys.path.insert(0, ".")
from app import db, explainer, brand, media, auto_visual

sid, out = int(sys.argv[1]), sys.argv[2]
s = db.one("SELECT * FROM scripts WHERE id=?", (sid,))
proj = db.one("SELECT color, design_colors, name FROM projects WHERE id=?", (s["project_id"],)) or {}
colors = json.loads(proj.get("design_colors") or "[]") or [proj.get("color") or "#FF6B00"]
acc = brand.accent(colors, proj.get("color"))
sc2 = explainer.localized_scenes(s)
scenes = json.loads(s["scenes"] or "[]")
brand.use_font(s["project_id"], (s["voiceover"] or "") + " " + " ".join(x.get("onscreen", "") for x in sc2), letters_only=True)
pred = Path(out + "-pred.mp4")
explainer.make(sc2, s["voice_path"], pred, acc, s["lang"], s["voiceover"], proj.get("name") or "", None, brand.current_font(),
               font_text=brand.current_text_font(), products=brand.product_images(s["project_id"]), wide=False, title=s.get("title") or "",
               guide=True)
total = media.duration(s["voice_path"])
times = explainer.timeline(sc2, media.word_times(s["voice_path"], s["voiceover"]), total)
key = (db.get_setting("pixabay_key", "") or "").strip()
ff = media.ffmpeg()
used = set()
def clip(q):
    d = httpx.get("https://pixabay.com/api/videos/", params={"key": key, "q": q[:100], "per_page": 20, "safesearch": "true"}, timeout=30).json()
    for v in d.get("hits", []):
        if v["id"] in used:
            continue
        c = [x for x in v["videos"].values() if x.get("url") and x.get("height", 0) >= 1080] or [x for x in v["videos"].values() if x.get("url")]
        if c:
            used.add(v["id"]); return min(c, key=lambda x: x.get("height", 0))["url"]
DIM = "eq=saturation=0.9:contrast=0.95,colorlevels=romax=0.4:gomax=0.4:bomax=0.4,vignette=PI/4.5"
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp); segs = []; dl = {}
    for i, (sc, (t0, t1)) in enumerate(zip(scenes, times)):
        b = explainer.board_of(sc, s["lang"])
        skip = (b.get("k") == "mech" and b.get("m") in auto_visual.PRECISE) or b.get("k") == "map"
        a = 0.0 if i == 0 else t0
        z = total if i == len(times) - 1 else times[i + 1][0]
        dur = max(.04, z - a); parts = max(1, round(dur / 3.0))
        q = str(sc.get("q") or sc.get("visual") or sc.get("onscreen") or "")
        urls = [] if skip or not key else [u for u in (clip(q), clip(q) if dur > 4.2 else None) if u]
        for c in range(parts):
            p = tmp / f"s{len(segs):04d}.mp4"; d = dur / parts
            if urls:
                u = urls[c % len(urls)]
                if u not in dl:
                    f = tmp / f"d{len(dl)}.mp4"; f.write_bytes(httpx.get(u, timeout=120, follow_redirects=True).content); dl[u] = f
                media._run_ff([ff, "-y", "-ss", f"{0.5 + c * 1.7:.2f}", "-stream_loop", "-1", "-i", str(dl[u]), "-t", f"{d:.3f}", "-vf",
                               f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1,{DIM}",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p", "-an", str(p)])
            else:
                media._run_ff([ff, "-y", "-f", "lavfi", "-i", "color=c=black:s=1080x1920:r=30", "-t", f"{d:.3f}", "-c:v", "libx264",
                               "-preset", "veryfast", "-pix_fmt", "yuv420p", str(p)])
            segs.append(p)
        print(i + 1, "skip" if skip else q, len(urls))
    (tmp / "l.txt").write_text("".join(f"file '{p}'\n" for p in segs))
    media._run_ff([ff, "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "l.txt"), "-c", "copy", str(tmp / "bg.mp4")])
    media._run_ff([ff, "-y", "-i", str(pred), "-stream_loop", "-1", "-i", str(tmp / "bg.mp4"), "-filter_complex",
                   "[0:v]format=gbrp[a];[1:v]scale=1080:1920,fps=30,format=gbrp[b];[a][b]blend=all_mode=lighten:shortest=1,format=yuv420p[v]",
                   "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "copy", out + "-po.mp4"])
print("hotovo", out)
