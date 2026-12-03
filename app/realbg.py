"""Skutočné zábery v pozadí animovaných videí (2.12.2026, Oliver: videá sú vizuálne slabé).

Animované video sa vyrenderuje ako doteraz. Potom sa pod scény bez presného modelu stroja a bez mapy
podloží skutočný videozáber (Pexels/Pixabay zadarmo, podľa poľa scény „q“, ktoré už scenár má, bez AI).
Záber je stlmený, grafika, titulky a líška ostávajú navrchu (zmiešanie „svetlejšie vyhráva“).
Scény s presným modelom stroja a mapy ostávajú čisté. Bez kľúča Pexels/Pixabay sa nič nemení.
Predvolene VYPNUTÉ (Oliver 2.12.: zábery podľa kľúčových slov sú „strašne random“), zapína real_bg=true.
"""
import tempfile
from pathlib import Path

from . import db, footage, media

SCENES = {}   # cesta videa -> [{t0, t1, q, alt, skip}] z posledného skladania (plní explainer.make)
CUT = 3.0     # záber sa mení najneskôr každé ~3 s (pravidlá videí z rozboru konkurencie)
DIM = "eq=saturation=0.9:contrast=0.95,colorlevels=romax=0.4:gomax=0.4:bomax=0.4,vignette=PI/4.5"


def enabled():
    st = footage.status()
    return bool(db.get_setting("real_bg", False)) and (st["pexels"] or st["pixabay"])


def _clips(scenes, wide, pid):
    """Zábery pre scény: [[id, ...] alebo [] pre scénu bez záberu]."""
    used, out = set(), []
    for sc in scenes:
        ids = []
        if not sc.get("skip"):
            want = 1 if sc["t1"] - sc["t0"] <= CUT * 1.4 else 2
            for _ in range(want):
                r = footage.find(sc.get("q") or "", sc.get("alt") or "", used, pid=pid, video_only=True,
                                 orient="landscape" if wide else "portrait")
                if not r:
                    break
                used.add(r["id"])
                ids.append(r["id"])
                db.run("UPDATE footage SET used=used+1 WHERE id=?", (r["id"],))
        out.append(ids)
    return out


def apply(out, wide=False, pid=None):
    """Podloží zábery pod hotové animované video `out` (prepíše ho). Vráti počet scén so záberom."""
    scenes = SCENES.pop(str(out), None)
    if not scenes or not enabled():
        return 0
    shots = _clips(scenes, wide, pid)
    if not any(shots):
        return 0
    ff = media.ffmpeg()
    vw, vh = (1920, 1080) if wide else (1080, 1920)
    fps = 25 if (scenes[-1]["t1"] > 90) else 30
    total = media.duration(out) or scenes[-1]["t1"]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        segs, k = [], 0
        for i, (sc, ids) in enumerate(zip(scenes, shots)):
            t0 = 0.0 if i == 0 else sc["t0"]
            t1 = total if i == len(scenes) - 1 else scenes[i + 1]["t0"]
            dur = max(0.04, t1 - t0)
            rows = [db.one("SELECT * FROM footage WHERE id=?", (f,)) for f in ids]
            rows = [r for r in rows if r and Path(r["path"]).exists()]
            parts = max(1, round(dur / CUT)) if rows else 1
            for c in range(parts):
                d = dur / parts
                p = tmp / f"s{k:04d}.mp4"
                k += 1
                if rows:
                    r = rows[c % len(rows)]
                    fd = r["dur"] or media.duration(r["path"]) or d
                    start = min(max(0.0, fd - d - 0.2), 0.5 + c * 1.7) if fd > d else 0.0
                    media._run_ff([ff, "-y", "-ss", f"{start:.2f}", "-stream_loop", "-1", "-i", r["path"], "-t", f"{d:.3f}",
                                   "-vf", f"scale={vw}:{vh}:force_original_aspect_ratio=increase,crop={vw}:{vh},fps={fps},setsar=1,{DIM}",
                                   "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p", "-an", str(p)])
                else:   # presný model stroja alebo mapa: pod ňou čierna, scéna ostane bez zmeny
                    media._run_ff([ff, "-y", "-f", "lavfi", "-i", f"color=c=black:s={vw}x{vh}:r={fps}", "-t", f"{d:.3f}",
                                   "-c:v", "libx264", "-preset", "veryfast", "-crf", "30", "-pix_fmt", "yuv420p", str(p)])
                segs.append(p)
        lst = tmp / "list.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in segs))
        bg = tmp / "bg.mp4"
        media._run_ff([ff, "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(bg)])
        res = tmp / "out.mp4"
        media._run_ff([ff, "-y", "-i", str(out), "-stream_loop", "-1", "-i", str(bg), "-filter_complex",
                       f"[0:v]format=gbrp[a];[1:v]scale={vw}:{vh},fps={fps},format=gbrp[b];[a][b]blend=all_mode=lighten:shortest=1,format=yuv420p[v]",
                       "-map", "[v]", "-map", "0:a?", "-t", f"{total:.3f}", *media.h264(20), "-c:a", "copy",
                       "-movflags", "+faststart", str(res)])
        Path(res).replace(out)
    return sum(1 for s in shots if s)
