"""Povinná kontrola receptu (6.12.2026) na KAŽDOM videe pred zverejnením. Bez AI a zadarmo (ffmpeg + text scenára).

Recept: https://claude.ai/artifact/BAtyYHAQrbKH2zAArfdkCY. Čo sa dá opraviť samo, opraví sa hneď:
- zvuk (hlasitosť, skutočná špička) opraví audio.finish pred touto kontrolou; tu sa už len zmeria,
- zlé zábery prekreslí kino._review (lacný pohľad AI na snímky) a kinoMotion (stojaci obraz, zlé čísla),
- zlý názov a scenár Shortu prepíše content.shorten_short (jedno lacné volanie).
Výsledok ide do videos.qa["recipe"] a do súboru recipe-log.jsonl (GET /api/recipe). Video sa kvôli nej nezadrží:
zadržanie ostáva na pôvodnej kontrole (čierne/prázdne video), aby sa nezmenil počet vydaných videí.
"""
import json
import re
import subprocess
import time

from fastapi import APIRouter

from . import db

router = APIRouter()
LOG = db.MEDIA_DIR / "recipe-log.jsonl"

BANNED = ("here's the strange part", "here is the surprise", "stay with me", "you will understand", "you will learn", "most of us picture", "here is the strange part", "most people think", "imagine", "think of", "full video linked",
          "here's the thing", "tell us in the comments", "next in this series", "in this video")
INVENTED = re.compile(r"\b(?:Picture|Meet|Say hello to|This is|Take|Consider)\s+([A-Z][a-zà-ž]+)(?:,|\s+(?:standing|sitting|walking|who|in|at|a|an|the))")
TITLE_BAD = ("you", "your", "you're", "actually", "really", "secret")


def _sentences(text):
    return [x.strip() for x in re.split(r"(?<=[.!?…])\s+", (text or "").strip()) if x.strip()]


def _words(s):
    return [w for w in re.findall(r"[^\s]+", s or "") if re.search(r"\w", w)]


def is_story(s):
    try:
        return bool((json.loads(s.get("post") or "{}") or {}).get("story"))
    except (ValueError, TypeError, AttributeError):
        return False


def script_checks(s, long):
    """Pravidlá receptu na texte (scenár, názov, popis, hashtagy). Vráti [(kľúč, ok, hodnota, cieľ)]."""
    vo = s.get("voiceover") or ""
    sents = _sentences(vo)
    n = len(_words(vo))
    first = len(_words(sents[0])) if sents else 0
    low = vo.lower()
    title = (s.get("title") or "").strip()
    tw = [x.strip(".,:;!?'\"").lower() for x in title.split()]
    tags = re.findall(r"#\w+", s.get("hashtags") or "")
    out = []
    if long:
        words = vo.split()
        q = vo.count("?")
        sub = [i for i, w in enumerate(words) if w.lower().startswith("subscrib")]
        tail = " ".join(words[-120:]).lower()
        out += [("vymyslená postava", not INVENTED.search(vo), (INVENTED.search(vo) or [""])[0], "žiadne vymyslené mená"),
                ("otázky", q <= max(3, n // 500), q, "~1 za 4-5 min"),
                ("odber v 2.-3. min", bool(sub) and all(260 <= i <= 520 for i in sub), [round(i / 2.6 / 60, 1) for i in sub], "raz, 2.-3. min"),
                ("koniec bez výzvy a série", not re.search(r"in the comments|next in this series|subscribe|one sentence", tail), "", "bez výzvy na konci"),
                ("popis slov", 120 <= len(_words(s.get("description") or "")) <= 330, len(_words(s.get("description") or "")), "150-300"),
                ("slová", n >= 1900, n, "≥ 1900 (nad 8 min)"),
                ("prvá veta slov", 6 <= first <= 15, first, "~13, max 15"),
                ("slov v prvých 30 s", len(_words(" ".join(vo.split()[:80]))) <= 80, min(n, 80), "≤ 80"),
                ("názov znakov", 35 <= len(title) <= 60, len(title), "35-60"),
                ("názov bez ? a !", not re.search(r"[?!]", title), title, "bez ? a !")]
    elif is_story(s):   # 29.12.2026: krátke písané ako príbeh majú vlastné pravidlá (story.py)
        from . import story
        bad_ = dict(story.problems(vo))
        out += [(k, k not in bad_, bad_.get(k, ""), "pravidlá príbehu") for k in ("dĺžka textu", "prvá veta", "spojenie viet", "zvrat", "koniec", "čísla", "otázky", "frázy")]
        out += [("názov", not story.bad_title(title), title, "18-66 znakov, bez you/your/secret"),
                ("hashtagy", len(tags) == 3, len(tags), "presne 3")]
    else:
        q = vo.count("?")
        you = len(re.findall(r"\byou(r|'re)?\b", low))
        nums = len(re.findall(r"\d[\d.,]*", vo))
        out += [("slová", 55 <= n <= 80, n, "60-75 (20-26 s)"),
                ("prvá veta slov", 8 <= first <= 13, first, "9-12"),
                ("otázky", q == 0, q, "0"),
                ("you", you <= 2, you, "≤ 2"),
                ("čísla", nums >= 2, nums, "≥ 2"),
                ("druhá veta nezačína But", not (len(sents) > 1 and sents[1].lower().startswith("but")), sents[1][:40] if len(sents) > 1 else "", "nie But"),
                ("názov znakov", 36 <= len(title) <= 62, len(title), "40-60"),
                ("názov bez you/really/secret", not any(x in TITLE_BAD for x in tw), title, "bez you/your/actually/really/secret"),
                ("hashtagy", len(tags) == 3, len(tags), "presne 3")]
    bad = [b for b in BANNED if b in low]
    out.append(("zakázané frázy", not bad, ", ".join(bad), "žiadne"))
    desc = (s.get("description") or "").lower()
    out.append(("popis bez 'full video'", "full video" not in desc, "", "bez odkazu na celé video"))
    return out


def _ff():
    from . import media
    return media.ffmpeg()


def _run(args, timeout=300):
    try:
        return subprocess.run(args, capture_output=True, text=True, errors="ignore", timeout=timeout,
                              stdin=subprocess.DEVNULL).stderr or ""
    except Exception:
        return ""


def video_measure(path, long):
    """Merania hotového mp4 (len ffmpeg): dĺžka, jas, tma, hlasitosť, špička, ticho na konci, hudba do konca."""
    from . import audio, media
    m = {"dur": round(media.duration(path) or 0, 2)}
    m.update(audio.measure(path))
    fps = 1 if long else 2
    err = _run([_ff(), "-hide_banner", "-nostats", "-i", str(path), "-an", "-vf",
                f"fps={fps},scale=96:-2,signalstats,metadata=print:key=lavfi.signalstats.YAVG", "-f", "null", "-"], 900)
    ys = [float(x) for x in re.findall(r"YAVG=([\d.]+)", err)]
    if ys:
        m["jas"] = round(sum(ys) / len(ys), 1)
        m["jas_prvy"] = round(ys[0], 1)
        m["tmave_%"] = round(100 * sum(1 for y in ys if y < 60) / len(ys), 1)
        m["cierne_s"] = round(sum(1 for y in ys if y < 20) / fps, 1)
    err = _run([_ff(), "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", "silencedetect=n=-45dB:d=0.08", "-f", "null", "-"])
    ev = re.findall(r"silence_(start|end): ([\d.]+)", err)
    m["ticho_koniec_s"] = round(max(0.0, m["dur"] - float(ev[-1][1])), 2) if ev and ev[-1][0] == "start" else 0.0
    return m


def video_checks(m, long, words=None, cuts=None):
    out = []
    lufs, tp = m.get("lufs"), m.get("tp")
    if long:
        out += [("dĺžka", m["dur"] >= 510, m["dur"], "≥ 8:30"),
                ("hlasitosť LUFS", lufs is not None and abs(lufs + 14) <= 1.0, lufs, "-14 ± 1")]
    else:
        out += [("dĺžka", 19 <= m["dur"] <= 36, m["dur"], "20-32 s (max ~36)"),
                ("hlasitosť LUFS", lufs is not None and abs(lufs + 12) <= 1.0, lufs, "-12 ± 1"),
                ("ticho na konci", m.get("ticho_koniec_s", 0) <= 0.1, m.get("ticho_koniec_s"), "≤ 0,1 s")]
    out.append(("špička dBTP", tp is not None and tp <= -0.9, tp, "≤ -1"))
    if "jas" in m:
        out += [("jas priemer", 70 <= m["jas"] <= 140, m["jas"], "85-130"),
                ("tmavé snímky %", m["tmave_%"] <= 15, m["tmave_%"], "≤ 15 %"),
                ("čierne sekundy", m["cierne_s"] <= max(1.0, m["dur"] * .1), m["cierne_s"], "< 10 % dĺžky")]
        if not long:
            out.append(("jas prvej snímky", m["jas_prvy"] >= 80, m["jas_prvy"], "≥ 90"))
    if words:
        ws = [w for w in words if str(w.get("w") or "").strip()]
        if len(ws) > 3:
            span = max(.1, ws[-1]["e"] - ws[0]["s"])
            tempo = round(len(ws) / span, 2)
            gaps = [round(b["s"] - a["e"], 2) for a, b in zip(ws, ws[1:])]
            out.append(("tempo slov/s", (2.6 <= tempo <= 3.3) if not long else (2.2 <= tempo <= 3.2), tempo, "2,8-3,1" if not long else "2,4-3,0"))
            out.append(("najdlhšia medzera s", max(gaps) <= (0.6 if not long else 1.3), max(gaps), "≤ 0,35 (Short)" if not long else "≤ 1,2 (prestávky)"))
            if long:
                out.append(("reč začína do 0,6 s", ws[0]["s"] <= 0.6, round(ws[0]["s"], 2), "≤ 0,6 s"))
    if cuts is not None and not long:
        c = sorted(float(x) for x in cuts if float(x) > .05)
        out.append(("prvý strih", bool(c) and c[0] <= 1.25, c[0] if c else None, "≤ 1,2 s"))
    return out


def run(video_id, path, s, long, words=None, cuts=None):
    """Celá kontrola jedného videa. Zapíše do videos.qa["recipe"] a do logu. Nikdy nespadne výrobu."""
    try:
        rows = script_checks(s, long) + video_checks(video_measure(path, long), long, words, cuts)
        fails = [{"k": k, "v": v, "cieľ": t} for k, ok, v, t in rows if not ok]
        rep = {"t": time.strftime("%Y-%m-%d %H:%M"), "video_id": video_id, "script_id": s.get("id"), "long": bool(long),
               "title": s.get("title"), "body": len(rows), "ok": len(rows) - len(fails), "fails": fails,
               "values": {k: v for k, _, v, _ in rows}}
        try:
            r = db.one("SELECT qa FROM videos WHERE id=?", (video_id,)) or {}
            qa = json.loads(r.get("qa") or "{}") or {}
            qa["recipe"] = {"ok": rep["ok"], "body": rep["body"], "fails": fails}
            db.run("UPDATE videos SET qa=? WHERE id=?", (json.dumps(qa, ensure_ascii=False), video_id))
        except Exception as e:
            print("recept: zápis qa:", e)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(rep, ensure_ascii=False, default=str) + "\n")
        print(f"recept: video {video_id}: {rep['ok']}/{rep['body']} bodov", [x["k"] for x in fails])
        return rep
    except Exception as e:
        print("recept: kontrola zlyhala:", e)
        return None


@router.get("/api/recipe")
def recipe_log(limit: int = 50):
    """Posledné kontroly receptu + súhrn, ktoré body najčastejšie neprešli."""
    if not LOG.exists():
        return {"items": [], "summary": {}}
    lines = LOG.read_text(encoding="utf-8").splitlines()[-max(1, min(int(limit), 500)):]
    items = []
    for ln in lines:
        try:
            items.append(json.loads(ln))
        except Exception:
            pass
    summ = {}
    for it in items:
        for f in it.get("fails", []):
            summ[f["k"]] = summ.get(f["k"], 0) + 1
    return {"items": items[::-1], "summary": dict(sorted(summ.items(), key=lambda x: -x[1])), "videos": len(items)}
