"""Kľúčové slová YouTube kanálov a predvolené popisy/tagy (Oliver 28.12.2026).

YouTube má v Štúdiu tri nastavenia: kľúčové slová kanála, predvolený popis a predvolené tagy. Posledné dve platia len pre videá
nahraté ručne cez prehliadač (support.google.com/youtube/answer/2660027), pri nahrávaní z appky sa ignorujú. Preto:
- kľúčové slová kanála appka zapíše priamo na kanál (brandingSettings.channel.keywords, 51 jednotiek na kanál),
- predvolený popis a tagy dopĺňa do každého videa sama captions.build() cez for_account().

Texty sú v channel_seo.json: anglické kanály podľa názvu, N2N a Dupie podľa jazyka. Slová sú overené v našepkávači YouTube.
"""
import json
import time
from pathlib import Path

from fastapi import APIRouter, Body

from . import db
from .platforms import youtube
from .platforms.common import check, client

router = APIRouter()
API = "https://www.googleapis.com/youtube/v3/channels"
COST = 51  # čítanie 1 + zápis 50
MAX = 500  # limit YouTube na všetky kľúčové slová spolu
_data = None


def data():
    global _data
    if _data is None:
        _data = json.loads(Path(__file__).with_name("channel_seo.json").read_text(encoding="utf-8"))
    return _data


def for_account(account):
    """{"keywords": [...], "hashtags": [...], "line": "..."} pre kanál, alebo {} keď ho nepoznáme."""
    name = ((account or {}).get("name") or "").strip()
    lang = ((account or {}).get("lang") or "").strip().lower()
    low = name.lower()
    d = data()
    if low.startswith("n2n"):
        return d["n2n"].get(lang) or {}
    if low.startswith("dupie") and lang not in ("", "en"):
        return d["dupie"].get(lang) or {}
    return next((v for k, v in d["channels"].items() if k.lower() == low), {})


def keyword_string(account):
    """Tvar, aký čaká YouTube: viacslovné frázy v úvodzovkách, oddelené medzerou. Prvý je názov kanála."""
    seo = for_account(account)
    if not seo:
        return ""
    out, seen = "", set()
    for w in [account["name"].strip()] + seo["keywords"]:
        w = w.replace('"', "").strip()
        if not w or w.lower() in seen:
            continue
        seen.add(w.lower())
        item = f'"{w}"' if " " in w else w
        if len(out) + len(item) + 1 > MAX:
            break
        out = (out + " " + item).strip()
    return out


def fill(ch, account):
    """Doplní do nastavení kanála slová, jazyk, krajinu a popis. Vráti True, ak sa niečo zmenilo.
    Jazyk treba poslať vždy: bez neho YouTube pri zápise sám nastaví angličtinu (28.12.2026 na N2N s.r.o.).
    Krajina = kde autor sídli; popis a krajina sa dopĺňajú len tam, kde chýbajú. Krajina je na kanáli verejná
    a N2N sa v zahraničí predstavuje ako európsky výrobca, preto na zahraničných N2N kanáloch ostáva prázdna."""
    before = dict(ch)
    ch["keywords"] = keyword_string(account)
    ch["defaultLanguage"] = (account.get("lang") or "en").strip().lower()
    if not ch.get("country") and not (account["name"].strip().startswith("N2N") and ch["defaultLanguage"] != "sk"):
        ch["country"] = "SK"
    if not (ch.get("description") or "").strip():
        ch["description"] = for_account(account)["about"]
    return ch != before


def _channels(ids=None):
    rows = db.q("SELECT * FROM accounts WHERE platform='youtube' ORDER BY id")
    return [dict(r) for r in rows if not ids or r["id"] in ids]


def _branding(c, account):
    r = check(c.get(API, headers={"Authorization": f"Bearer {youtube.access_token(account)}"},
                    params={"part": "brandingSettings", "id": account["external_id"]}), "YouTube kanál")
    youtube.count_units(account, 1)
    items = r.json().get("items") or []
    if not items:
        raise RuntimeError("kanál sa nenašiel")
    return items[0].get("brandingSettings") or {}


@router.get("/api/channel-seo")
def status(live: int = 0):
    """Čo má mať každý kanál; s live=1 aj to, čo je na YouTube naozaj (1 jednotka na kanál)."""
    out = []
    with client(timeout=30) as c:
        for a in _channels():
            row = {"id": a["id"], "name": a["name"], "lang": a["lang"], "want": keyword_string(a)}
            if live:
                try:
                    row["now"] = (_branding(c, a).get("channel") or {}).get("keywords", "")
                except Exception as e:
                    row["error"] = str(e)[:200]
            out.append(row)
    return out


@router.post("/api/channel-seo/apply")
def apply(body: dict = Body(default={})):
    """Zapíše slová, jazyk a chýbajúcu krajinu a popis (account_ids, inak všetky). Ostatné nastavenia sa nemenia.
    Berie len jednotky, ktoré dnes nepotrebujú videá; čo sa nezmestí, vráti v „later“."""
    done, same, later, errors = [], [], [], []
    with client(timeout=60) as c:
        for a in _channels(set(body.get("account_ids") or [])):
            want = keyword_string(a)
            if not want:
                errors.append(f"{a['name']}: chýbajú slová")
                continue
            if not youtube.spare_ok(a, COST):
                later.append(a["name"])
                continue
            try:
                bs = _branding(c, a)
                ch = bs.setdefault("channel", {})
                if not fill(ch, a):
                    same.append(a["name"])
                    continue
                r = c.put(API, params={"part": "brandingSettings"},
                          headers={"Authorization": f"Bearer {youtube.access_token(a)}"},
                          json={"id": a["external_id"], "brandingSettings": bs})
                youtube.count_units(a, 50)
                if r.status_code == 403 and youtube.is_quota_error(r.text):
                    youtube.units_block(a)
                    later.append(a["name"])
                    continue
                check(r, "YouTube kľúčové slová")
                done.append(a["name"])
                time.sleep(0.2)
            except Exception as e:
                errors.append(f"{a['name']}: {str(e)[:200]}")
    return {"done": done, "same": same, "later": later, "errors": errors}
