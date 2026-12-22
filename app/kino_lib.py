"""Skutočné obrázky a presné modely strojov pre štýl kino (recept 6.12.2026, zapracované 9.12.2026 vo verzii 1.122.0).

Prečo: najslabšia tretina kino videí mala namiesto vecí elipsy a kvapky; recept chce rozpoznateľné veci
(hotové modely strojov + bezplatné knižnice kresieb). AI v kóde záberu len napíše pic('shark', ...) alebo model('turbo', ...),
appka sama doplní obrázok alebo model, takže to nestojí takmer žiadne tokeny navyše.

- pic(): farebné kresby Fluent Emoji (Microsoft, licencia MIT, app/kino/PICS-LICENSE.txt): zvieratá, telo, jedlo,
  dopravné prostriedky, predmety, budovy. Do stránky videa idú len tie, ktoré kód naozaj používa.
- model(): 85 presných pohyblivých modelov strojov (app/boards/zz_mech_pro*.js) zo starého štýlu. Kreslia sa v skrytom
  rámiku (iframe) s pôvodným prostredím a kino ich len prenesie na svoje plátno.
"""
import gzip
import json
import re
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).parent
SKIP_MODELS = {"versus", "actors"}   # pomocné dosky, nie stroje
# bežné slová, kde by automatické hľadanie trafilo zle (car -> tram_car)
ALIAS = {"car": "automobile", "cars": "automobile", "sports_car": "automobile", "race_car": "racing_car", "racecar": "racing_car",
         "computer": "desktop_computer", "pc": "desktop_computer", "plane": "airplane", "jet": "airplane", "aircraft": "airplane",
         "gold": "coin", "gold_bar": "coin", "money": "money_bag", "cash": "dollar_banknote", "banknote": "dollar_banknote", "bill": "dollar_banknote",
         "dollar": "dollar_banknote", "euro": "euro_banknote", "gun": "water_pistol", "sword": "dagger", "hand": None, "wind": None,
         "barrel": "oil_drum", "lock": "locked", "padlock": "locked", "virus": "microbe", "bacteria": "microbe", "germ": "microbe",
         "bomb": "bomb", "skull": "skull", "skeleton": "bone", "robot": "robot", "dinosaur": "sauropod", "dino": "sauropod",
         "tree": "deciduous_tree", "water": "droplet", "cloud": "cloud", "lightning": "high_voltage", "electricity": "high_voltage",
         "police": "police_car", "truck": "delivery_truck", "lorry": "articulated_lorry", "bus": "bus", "boat": "speedboat",
         "cargo_ship": "ship", "container_ship": "ship", "phone": "mobile_phone", "smartphone": "mobile_phone", "tv": "television",
         "heart": "anatomical_heart", "doctor": "health_worker", "nurse": "health_worker", "worker": "construction_worker",
         "meteor": "comet", "cheetah": "leopard", "jaguar": "leopard", "panther": "leopard", "asteroid": "rock", "stone": "rock", "magnifying_glass": "magnifying_glass_tilted_left", "magnifier": "magnifying_glass_tilted_left", "oil_rig": "oil_drum", "factory": "factory", "fuel": "fuel_pump"}


@lru_cache(maxsize=1)
def _pics():
    return json.loads(gzip.decompress((HERE / "kino" / "pics.json.gz").read_bytes()))


def _norm(s):
    return re.sub(r"[^a-z0-9]+", "_", str(s or "").lower()).strip("_")


def resolve(name):
    """Názov od AI -> kľúč v knižnici obrázkov, alebo None. Skúša presný názov, kľúčové slová, jednotné číslo a časti názvu."""
    P = _pics()
    n, k = P["n"], P["k"]
    s = _norm(name)
    if not s:
        return None
    sing = lambda t: [t, t[:-3] + "y" if t.endswith("ies") else "", t[:-2] if t.endswith("es") else "", t[:-1] if t.endswith("s") else ""]
    parts = s.split("_")
    tries = sing(s) + (sing(parts[-1]) if len(parts) > 1 else [])   # „cargo_ship“ -> „ship“ (hlavné slovo je posledné)
    for t in (s, tries[3] if len(tries) > 3 else ""):
        if t in ALIAS:
            return ALIAS[t] if ALIAS[t] in n else None
    for t in tries:
        if t and t in n:
            return t
    for t in tries:
        if t and t in k:
            return k[t]
    # názov, ktorý obsahuje celé slovo (najkratší): „drum“ -> „drum“, „heart“ -> „anatomical_heart“; radšej nič ako zlý obrázok
    for t in tries:
        if t and len(t) > 3:
            hit = sorted((x for x in n if t in x.split("_")), key=len)
            if hit:
                return hit[0]
    return None


def pic_names(code):
    return sorted(set(re.findall(r"\bpic\(\s*['\"]([^'\"]{1,60})['\"]", code or "")))


def pic_src(codes):
    """{názov z kódu: svg} pre všetky pic() v kóde; neznáme názvy vynechá (kontrola ich ohlási AI)."""
    out = {}
    for c in codes or []:
        for nm in pic_names(c):
            r = resolve(nm)
            if r:
                out[nm] = _pics()["n"][r]
    return out


def unknown_pics(code):
    return [nm for nm in pic_names(code) if not resolve(nm)]


@lru_cache(maxsize=1)
def model_names():
    names = []
    for f in sorted((HERE / "boards").glob("zz_mech_pro*.js")):
        names += re.findall(r"\bPRO\.([a-z0-9_]+)\s*=", f.read_text(encoding="utf-8"))
    return [n for n in dict.fromkeys(names) if n not in SKIP_MODELS]


def uses_model(codes):
    return any(re.search(r"\bmodel\(\s*['\"]", c or "") for c in codes or [])


def unknown_models(code):
    have = set(model_names())
    return sorted(set(m for m in re.findall(r"\bmodel\(\s*['\"]([^'\"]{1,40})['\"]", code or "") if m not in have))


@lru_cache(maxsize=8)
def model_doc(acc="#FF6B00"):
    """HTML skrytého rámika: pôvodné prostredie starého štýlu (pomocné funkcie + všetky dosky), bez prehrávača scén.
    window.MODEL(meno) vytvorí model a vráti {u: kresli(t), c: plátno}."""
    from . import explainer
    T = explainer.TEMPLATE
    doc = T[:T.index("const WIDE=!!D.wide")]
    doc = (doc.replace("/*FONT*/", "").replace("/*GEOLIBS*/", "").replace("/*PACK_ICONS*/", "").replace("/*ICON_ALIAS*/{}", "{}")
           .replace("__DATA__", json.dumps({"acc": acc, "lang": "en", "scenes": [], "wide": False})))
    return doc + """
const WIDE=false,PW=1080,PH=1920;
window.MODEL=(m)=>{const v=el('div','viz');v.style.cssText='position:absolute;left:0;top:0;width:864px;height:560px;display:block';document.getElementById('root').append(v);
let u=null;try{u=V.mech(v,{k:'mech',m,l:[],f:'run',_dur:9})}catch(e){}const c=v.querySelector('canvas.pmod')||v.querySelector('canvas');return u&&c?{u,c}:null};
window.READY=true;
</script></body></html>"""
