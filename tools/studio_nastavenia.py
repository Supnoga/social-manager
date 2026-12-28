#!/usr/bin/env python3
"""Nastavenia kanálov v YouTube Štúdiu, ktoré cez API nejdú: publikum, dabing, predvolený popis, štítky, kategória a jazyky.

Klikne ich v Oliverovom Chrome (macOS, AppleScript, vlastné okno, Štúdio po slovensky). Bez AI a bez limitu YouTube API.
Existujúci predvolený popis, štítky, jazyk ani kategóriu neprepíše. Pred každým uložením overí, že je otvorený správny kanál.
Použitie: studio_nastavenia.py <channel_seo.json> <log.json> [id účtu v appke ...]; hotové kanály z logu preskočí.
Dabing zapne len s --dabing (treba Oliverov súhlas; pri druhom prejdení použiť nový log).
"""
import json
import subprocess
import sys
import time
import urllib.request

KIDS_SKIP = {"Numimals", "Lulla Loop"}  # môžu osloviť aj deti, publikum určuje Oliver
DUB = {"Nobodunnit", "In This Town Tales", "Number One Twist"}  # + všetky Xplained: anglické kanály s rozprávačom
LIB = r"""
window.sl=ms=>new Promise(r=>setTimeout(r,ms));window.D=()=>document.querySelector('ytcp-settings-dialog');
window.vis=q=>[...D().querySelectorAll('#content '+q)].filter(e=>e.offsetParent);
window.until=async(f,n=40)=>{for(let i=0;i<n;i++){try{const v=f();if(v)return v}catch(e){}await sl(500)}return null};
window.nav=async(m,t)=>{D().querySelector('li#'+m).click();await sl(1200);const x=await until(()=>[...D().querySelectorAll('tp-yt-paper-tab,[role=tab]')].filter(e=>e.offsetParent).find(e=>e.innerText.trim()==t));if(!x)throw Error('chýba karta '+t);x.click();await sl(1200)};
window.chk=e=>String(e.getAttribute('aria-checked')??e.checked??e.querySelector('[aria-checked]')?.getAttribute('aria-checked'))=='true';
window.trg=l=>vis('ytcp-text-dropdown-trigger').find(e=>e.innerText.trim().startsWith(l));
window.pick=async(l,ok)=>{const g=trg(l);if(!g)throw Error('chýba '+l);if(!/(Vybrať|Žiadne)$/.test(g.innerText.trim()))return 'bolo';(g.querySelector('[role=button],ytcp-dropdown-trigger')||g).click();await sl(1200);
 const it=[...document.querySelectorAll('tp-yt-paper-item')].filter(e=>e.offsetParent&&e.closest('ytcp-text-menu'));let x=null;for(const w of ok){x=it.find(e=>w.endsWith('*')?(e.getAttribute('test-id')||'').startsWith(w.slice(0,-1)):e.getAttribute('test-id')==w);if(x)break}
 if(!x){document.body.click();throw Error(l+' nemá '+ok)}x.click();await sl(800);return x.getAttribute('test-id')};
window.openS=async()=>{const b=await until(()=>document.querySelector('#settings-item'));await sl(1500);b.click();if(!await until(()=>D()&&D().querySelector('li#channel')))throw Error('nastavenia sa neotvorili');await sl(1200)};
window.go=f=>{window.__r='';f().then(x=>window.__r=JSON.stringify(x)).catch(e=>window.__r=JSON.stringify({error:String(e)}))};
"""
SWITCH = r"""go(async()=>{(await until(()=>document.querySelector('#avatar-btn'))).click();
const m=await until(()=>[...document.querySelectorAll('ytd-compact-link-renderer')].find(e=>e.offsetParent&&/Prepnúť účet/.test(e.innerText)));if(!m)throw Error('chýba Prepnúť účet');(m.querySelector('a,tp-yt-paper-item')||m).click();
await until(()=>document.querySelectorAll('ytd-account-item-renderer').length>1);await sl(1500);
const l=[...document.querySelectorAll('ytd-account-item-renderer')].filter(e=>(e.innerText.trim().split('\n')[0]||'').trim()==C.name);if(!l[C.nth])throw Error('kanál nie je v zozname účtov');
setTimeout(()=>(l[C.nth].querySelector('tp-yt-paper-icon-item,a')||l[C.nth]).click(),400);return {n:l.length}});"""
FILL = r"""go(async()=>{const o={};if(!location.pathname.includes(C.ext))throw Error('iný kanál');await openS();
await nav('channel','Rozšírené nastavenia');const rad=n=>D().querySelector('tp-yt-paper-radio-button[name='+n+']');
if(C.kids===false&&chk(rad('NOT_SET'))){rad('NOT_MADE_FOR_KIDS').click();await sl(400);o.publikum=1}
if(C.dub){const b=vis('ytcp-button').find(e=>e.innerText.trim()=='Zapnúť');if(b){b.click();await sl(1500);o.dabing=1}}
await nav('uploads','Základné informácie');const t=vis('textarea')[1];if(!t.value.trim()){t.focus();document.execCommand('insertText',false,C.desc);await sl(500);o.popis=1}
if(!vis('ytcp-chip').length){const i=vis('input#text-input')[0];i.focus();document.execCommand('insertText',false,C.tags.join(',')+',');await sl(300);i.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true,composed:true}));await sl(800);o.stitky=vis('ytcp-chip').length}
await nav('uploads','Rozšírené nastavenia');o.kat=await pick('Kategória',[C.cat]);const L=[C.lang,C.lang+'-*'];o.jazyk=await pick('Jazyk videa',L);o.jazykNazvu=await pick('Jazyk názvu',L);
if(!location.pathname.includes(C.ext))throw Error('iný kanál');const s=D().querySelector('#submit-button');
if(s.getAttribute('aria-disabled')=='true'){o.ulozene='bez zmeny';return o}s.click();
o.ulozene=!!await until(()=>[...document.querySelectorAll('tp-yt-paper-toast')].some(e=>/boli uložené/.test(e.innerText)),24);await sl(800);return o});"""
READ = r"""go(async()=>{const o={ext:location.pathname.split('/')[2]};await openS();await nav('channel','Rozšírené nastavenia');
o.publikum=D().querySelector('tp-yt-paper-radio-button[aria-checked=true]')?.getAttribute('name');const c=vis('ytcp-checkbox-lit').map(e=>(e.parentElement.innerText+'='+chk(e)).replace(/\s+/g,' '));o.dabing=vis('ytcp-button').some(e=>e.innerText.trim()=='Zapnúť')?false:(D().querySelector('#content').innerText.includes('Povoliť automatický dabing')?true:null);
await nav('uploads','Základné informácie');o.popis=vis('textarea')[1].value;o.stitky=vis('ytcp-chip').map(e=>e.innerText.trim());
await nav('uploads','Rozšírené nastavenia');for(const l of ['Kategória','Jazyk videa','Jazyk názvu'])o[l]=trg(l).innerText.trim().split('\n').pop();return o});"""


def osa(script, *args):
    r = subprocess.run(["osascript", "-e", script, *args], capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[:300])
    return r.stdout.strip()


APP = 'tell application id "com.google.Chrome"'
WIN = ""


def new_window(url):
    global WIN
    WIN = osa(f'on run a\n{APP}\nset w to make new window\nset URL of active tab of w to item 1 of a\nreturn id of w\nend tell\nend run', url)


def nav(url):
    osa(f'on run a\n{APP} to set URL of active tab of (first window whose id is {WIN}) to item 1 of a\nend run', url)


def js(code):
    return osa(f'on run a\n{APP} to return execute (active tab of (first window whose id is {WIN})) javascript (item 1 of a)\nend run', code)


def call(code, cfg, wait=90):
    js(LIB + "var C=" + json.dumps(cfg) + ";" + code + ";1")
    for _ in range(wait):
        time.sleep(1)
        r = js("window.__r||''")
        if r and r != "missing value":
            return json.loads(r)
    return {"error": "čas vypršal"}


def at(ext, n=30):
    for _ in range(n):
        try:
            if ext in js("location.pathname") and js("document.querySelector('#settings-item')?'1':''") == "1":
                time.sleep(2)
                return True
        except RuntimeError:
            pass
        time.sleep(1)
    return False


def config(a, d):
    name, lang = a["name"].strip(), (a["lang"] or "en").lower()
    seo = d["n2n"].get(lang) if name.startswith("N2N") else d["dupie"].get(lang) if name.startswith("Dupie") and lang != "en" else d["channels"].get(name)
    if not seo:
        return None
    x = name.endswith("Xplained")
    cat = ("SCIENCE" if name.startswith("N2N") else "HOWTO" if name.startswith("Dupie") else "GADGETS" if name == "Crude Crew"
           else "EDUCATION" if x else "ENTERTAINMENT")
    return {"name": name, "ext": a["external_id"], "lang": lang, "desc": seo["line"] + "\n\n" + " ".join(seo["hashtags"]),
            "tags": seo["keywords"][:5], "cat": "CREATOR_VIDEO_CATEGORY_" + cat, "dub": "--dabing" in sys.argv and (x or name in DUB), "nth": 0,
            "kids": None if name in KIDS_SKIP else False}


def one(c):
    if not at(c["ext"], 3):
        for nth in range(3):  # rovnaký názov môžu mať dva kanály, rozhoduje ID
            r = call(SWITCH, {**c, "nth": nth}, 40)
            if r.get("error"):
                return r
            time.sleep(4)
            if at(c["ext"]):
                break
            nav("https://studio.youtube.com/")
            time.sleep(6)
            if at(c["ext"], 10):
                break
        else:
            return {"error": "nepodarilo sa prepnúť na kanál"}
    res = call(FILL, c)
    if res.get("error"):
        nav("https://studio.youtube.com/")
        time.sleep(5)
        return res
    nav("https://studio.youtube.com/channel/" + c["ext"])
    time.sleep(4)
    if not at(c["ext"]):
        return {**res, "error": "po uložení sa kanál neotvoril"}
    back = call(READ, c)
    nav("https://studio.youtube.com/channel/" + c["ext"])
    time.sleep(3)
    ok = (back.get("ext") == c["ext"] and back.get("popis") and back.get("stitky") and back.get("Jazyk videa") != "Vybrať"
          and back.get("Kategória") != "Žiadne" and (c["kids"] is None or back.get("publikum") != "NOT_SET"))
    return {"zmenene": res, "overene": back, "ok": bool(ok)}


def main():
    d = json.load(open(sys.argv[1], encoding="utf-8"))
    try:
        log = json.load(open(sys.argv[2], encoding="utf-8"))
    except FileNotFoundError:
        log = {}
    ids = {int(x) for x in sys.argv[3:] if x != "--dabing"}
    accs = json.load(urllib.request.urlopen("http://localhost:8765/api/accounts"))
    new_window("https://studio.youtube.com/")
    time.sleep(8)
    bad = 0
    for a in accs:
        if a["platform"] != "youtube" or (ids and a["id"] not in ids) or log.get(str(a["id"]), {}).get("ok"):
            continue
        c = config(a, d)
        try:
            r = one(c) if c else {"error": "kanál nemá texty"}
        except Exception as e:
            r = {"error": str(e)[:300]}
        log[str(a["id"])] = {"name": a["name"], **r}
        json.dump(log, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(a["name"], "OK" if r.get("ok") else r, flush=True)
        bad = 0 if r.get("ok") else bad + 1
        if bad >= 4:
            print("4 chyby za sebou, končím")
            break
    osa(f'{APP} to close (first window whose id is {WIN})')


if __name__ == "__main__":
    main()
