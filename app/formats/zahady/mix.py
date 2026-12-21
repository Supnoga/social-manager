"""Hudba a zvuky pre formát záhad. Beží v Pythone lokálneho hlasu (má numpy):
    python mix.py <voice.wav> <spec.json> <out.wav>
Hudba je vlastná (bez licencií): temný dron + motív v mol, pri zvrate rýchlejší a rozladený, pri teóriách len napätie."""
import json
import sys
import wave

import numpy as np

SR = 44100


def read_wav(p):
    with wave.open(p, "rb") as w:
        sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        a = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float32) / 32768
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    if sr != SR:
        a = np.interp(np.arange(0, len(a), sr / SR), np.arange(len(a)), a).astype(np.float32)
    return a


def main():
    vpath, spath, out = sys.argv[1:4]
    spec = json.load(open(spath, encoding="utf-8"))
    v = read_wav(vpath)
    T = float(spec["T"])
    N = int(T * SR)
    SN, W = spec["sents"], spec["words"]
    rng = np.random.default_rng(int(spec.get("seed", 3)))
    mus, fx = np.zeros(N), np.zeros(N)

    def add(d, s, t, g=1.0):
        i = int(max(0, t) * SR)
        j = min(len(d), i + len(s))
        if j > i:
            d[i:j] += s[:j - i] * g

    def tone(f, d, a=.4, dec=6, h=(1,), att=.005):
        tt = np.arange(int(d * SR)) / SR
        e = np.exp(-tt * dec) * np.minimum(1, tt / att)
        return sum(np.sin(2 * np.pi * f * x * tt) / (k + 1) for k, x in enumerate(h)) * e * a

    def nz(d, fc=800):
        n = max(2, int(d * SR))
        x = np.fft.rfft(rng.normal(0, 1, n))
        f = np.fft.rfftfreq(n, 1 / SR)
        y = np.fft.irfft(x / (1 + f / fc), n)
        return y / (np.abs(y).max() + 1e-9)

    def env(n, a=.01, r=.2):
        e = np.ones(n)
        k, m = int(a * SR), int(r * SR)
        if k:
            e[:k] = np.linspace(0, 1, k)
        if m and m < n:
            e[-m:] *= np.linspace(1, 0, m)
        return e

    def wat(w, after=0):
        for o in W:
            if o["s"] >= after - .05 and o["w"].lower().strip(".,?!'\"").startswith(w.lower()):
                return o["s"]
        return after

    sc = [s.get("scene") or {} for s in SN]
    worse = next((SN[i]["s"] for i, x in enumerate(sc) if x.get("mood") == "worse"), None)
    theo = next((SN[i]["s"] for i, x in enumerate(sc) if x.get("type") == "theories"), None)
    end = SN[-1]["s"]
    # hudba
    moods = {"medieval": (146.83, 100, [0, 2, 3, 4, 3, 2, 0, 2, 3, 1, 0, -1, 4, 5, 4, 3, 2, 3, 2, 1, 0, 1, 2, 0]),
             "sea": (130.81, 84, [0, 3, 4, 7, 4, 3, 0, 3, 5, 4, 3, 1]),
             "space": (110.0, 72, [0, 4, 7, 9, 7, 4, 2, 4]),
             "eerie": (138.59, 90, [0, 1, 4, 3, 0, 1, 5, 4, 3, 1, 0, -1])}
    root, bpm, mel = moods.get(spec.get("music"), moods["eerie"])
    scale = [1, 9 / 8, 6 / 5, 4 / 3, 3 / 2, 8 / 5, 9 / 5, 2, 9 / 4, 12 / 5]
    tt = np.arange(N) / SR
    mus += (np.sin(2 * np.pi * root / 2 * tt) + .5 * np.sin(2 * np.pi * root * .75 * tt) + .3 * np.sin(2 * np.pi * root * tt * 1.003)) * .07 * (1 + .25 * np.sin(2 * np.pi * .2 * tt))
    t, k = 0.0, 0
    while t < T - .8:
        fast = worse is not None and t >= worse and (theo is None or t < theo)
        step = 60 / bpm / 3 * (.8 if fast else 1)
        quiet = theo is not None and theo <= t < end
        if not quiet:
            n = mel[k % len(mel)]
            f = root * (scale[n] if n >= 0 else scale[-n] / 2)
            if fast:
                f *= 1 + .02 * np.sin(k)
            add(mus, tone(f, step * 1.6, .16, 7, (1, 2, 3, 4)), t)
            if k % 3 == 0:
                add(mus, tone(55, .25, .7, 18), t)
                add(mus, nz(.08, 3000) * np.exp(-np.arange(int(.08 * SR)) / SR * 40) * .1, t)
            if k % 12 == 0:
                add(mus, tone(root / 2, step * 6, .18, 1.2, (1, 2)), t)
        k += 1
        t += step
    if theo is not None:
        d = max(.5, end - theo)
        t2 = np.arange(int(d * SR)) / SR
        add(mus, np.sin(2 * np.pi * 880 * t2 * (1 + .003 * np.sin(t2 * 30))) * .03 * np.minimum(1, t2 * 3), theo)
        hb = tone(52, .18, .9, 14)
        x = theo
        while x < end:
            add(fx, hb, x)
            add(fx, hb * .7, x + .22)
            x += .75
    m = int(SR * .6)
    mus[-m:] *= np.linspace(1, .35, m)
    # efekty podľa scén
    whoosh = nz(.35, 1500) * np.hanning(int(.35 * SR)) * .5
    for i in range(1, len(SN)):
        add(fx, whoosh, SN[i]["s"] - .25)
    for i, x in enumerate(sc):
        a, b = SN[i]["s"], SN[i]["e"]
        ty = x.get("type")
        if ty == "place" and x.get("act") == "dance":
            add(fx, tone(60, .5, .8, 9, (1, 2)), a + .4)
        elif ty == "count":
            cnt = int(min(12, max(3, (b - a) * 5)))
            for j in range(cnt):
                add(fx, tone(1200, .06, .12, 40), a + j * (b - a - .3) / cnt)
            add(fx, nz(b - a, 600) * np.linspace(.05, .4, int((b - a) * SR) or 1)[:int((b - a) * SR)] * .3, a)
        elif ty == "days":
            n = int(min(12, max(1, float(x.get("n") or 7))))
            for j in range(n):
                add(fx, tone(1200, .08, .12, 40), a + j * (b - a) / n)
        elif ty == "document":
            add(fx, nz(.4, 3000) * np.exp(-np.arange(int(.4 * SR)) / SR * 10) * .3, a)
            add(fx, tone(70, .4, .9, 12, (1, 2)), a + .6)
        elif ty == "signal":
            add(fx, tone(1000, .5, .2, 3) + tone(1500, .5, .12, 3), a + .8)
        elif ty in ("ship", "sea"):
            add(fx, nz(b - a, 300) * env(int((b - a) * SR), .3, .5) * .25, a)
        elif ty == "plane":
            d = b - a
            t2 = np.arange(int(d * SR)) / SR
            add(fx, (np.sign(np.sin(2 * np.pi * 90 * t2)) * .03 + np.sin(2 * np.pi * 180 * t2) * .05) * env(len(t2), .4, .8), a)
        elif ty == "clock":
            j = a
            while j < b:
                add(fx, tone(2400, .03, .2, 80), j)
                j += .5
        elif ty == "footprints":
            for j in range(12):
                add(fx, nz(.12, 2000) * np.exp(-np.arange(int(.12 * SR)) / SR * 30) * .25, a + j * .2)
        elif ty == "theories":
            for it in (x.get("items") or [])[:3]:
                w = str(it.get("label") or "").split()
                add(fx, tone(90, .25, .7, 15), wat(w[0], a - .1) if w else a)
        elif ty == "question":
            add(fx, tone(48, 1.6, 1.0, 2.2, (1, 1.5, 2)), wat("nobody", a) if any(o["w"].lower().startswith("nobody") for o in W) else a + .3)
    vv = np.zeros(N)
    vv[:min(N, len(v))] = v[:N]
    k = int(.15 * SR)
    e = np.convolve((np.abs(vv) > .02).astype(float), np.ones(k) / k, "same")
    duck = 1 - .3 * np.clip(e * 3, 0, 1)
    mix = vv + mus * .62 * duck + fx * .6
    mix = np.tanh(mix / (np.abs(mix).max() + 1e-9) * 1.8) * .9
    pcm = (np.clip(mix, -1, 1) * 32767).astype("<i2").tobytes()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm)
    print("OK", round(T, 2))


if __name__ == "__main__":
    main()
