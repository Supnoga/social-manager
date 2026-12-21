"""Syntéza hudby a efektov pre formáty (len numpy, beží v Pythone lokálneho hlasu). Vlastná hudba = žiadne autorské práva.
python synth.py spec.json out.wav   spec: {T, music:{style,bpm,key}, voice:[[wav,at,gain]], fx:[[druh,at,gain,param]], duck}"""
import json
import sys
import wave

import numpy as np

SR = 44100
rng = np.random.default_rng(1)


def lp(x, a):
    """Jednopólový dolnopriepustný filter (ako y=a*x+(1-a)*y) cez FFT."""
    n = len(x)
    if n == 0:
        return x
    m = 1 << int(np.ceil(np.log2(n + SR // 10)))
    w = np.exp(-2j * np.pi * np.fft.rfftfreq(m))
    return np.fft.irfft(np.fft.rfft(x, m) * (a / (1 - (1 - a) * w)), m)[:n]


def env(n, a=.005, d=.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


def osc(f, n, kind="saw"):
    t = np.arange(n) / SR
    if kind == "saw":
        return 2 * ((f * t) % 1) - 1
    if kind == "sq":
        return np.sign(np.sin(2 * np.pi * f * t))
    return np.sin(2 * np.pi * f * t)


def put(buf, x, t, g=1.):
    i = int(max(0, t) * SR)
    j = min(len(buf), i + len(x))
    if j > i:
        buf[i:j] += x[:j - i] * g


hz = lambda m: 440 * 2 ** ((m - 69) / 12)


def kick():
    n = int(.35 * SR); t = np.arange(n) / SR; f = 45 + 120 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7)


def hat():
    n = int(.05 * SR); x = rng.standard_normal(n); return (x - lp(x, .3)) * env(n, .001, .012)


def clap():
    n = int(.2 * SR); x = rng.standard_normal(n); return lp(x - lp(x, .08), .5) * env(n, .002, .06)


def beat_track(T, bpm, key, prog, mood="major"):
    N = int(T * SR) + SR; M = np.zeros(N); b = 60 / bpm
    scale = [0, 2, 4, 7, 9, 12, 14, 16] if mood == "major" else [0, 3, 5, 7, 10, 12, 15, 17]
    bar = 0; t = 0
    while t < T:
        root = key + prog[bar % len(prog)]
        for s in range(16):
            tt = t + s * b / 4
            if s % 4 == 0: put(M, kick(), tt, 1.0)
            if s % 4 == 2: put(M, hat(), tt, .35)
            if s % 2 == 1: put(M, hat(), tt, .15)
            if s in (4, 12): put(M, clap(), tt, .45)
            if s % 2 == 0:
                n = int(b / 2 * SR); put(M, lp(osc(hz(root - 24), n), .08) * env(n, .005, .12), tt + (b / 4 if s % 4 == 0 else 0), .55)
            n = int(b / 4 * SR * .9); nt = root + scale[(s * 3 + bar) % len(scale)]
            put(M, lp(osc(hz(nt), n, "sq"), .25) * env(n, .003, .07), tt, .12)
        n = int(4 * b * SR)
        pad = sum(lp(osc(hz(root + o), n), .03) for o in (0, 4 if mood == "major" else 3, 7, 12)) * np.minimum(1, np.arange(n) / SR / .3)
        put(M, pad, t, .07)
        t += 4 * b; bar += 1
    return M[:int(T * SR)]


def calm_track(T, bpm=88, key=62):
    N = int(T * SR) + SR; M = np.zeros(N); b = 60 / bpm; prog = [0, -3, 5, -5]; t = 0; bar = 0
    while t < T:
        root = key + prog[bar % 4]; n = int(4 * b * SR); a = np.arange(n) / SR
        pad = sum(lp(osc(hz(root + o - 12), n), .02) for o in (0, 4, 7, 11)) * np.minimum(1, a / .5) * np.minimum(1, (n - np.arange(n)) / SR / .5)
        put(M, pad, t, .12)
        for s in range(8):
            k = int(b / 2 * SR * 1.5); nt = root + [0, 7, 12, 16, 14, 7, 11, 4][(s + bar) % 8]
            put(M, osc(hz(nt), k, "sin") * env(k, .004, .35), t + s * b / 2, .22)
        t += 4 * b; bar += 1
    M = M[:int(T * SR)]; f = min(len(M), SR // 2); M[:f] *= np.linspace(0, 1, f); f = min(len(M), SR); M[-f:] *= np.linspace(1, 0, f)
    return M


# ---------- efekty ----------
def boom(d=1.0):
    n = int(d * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (40 + 80 * np.exp(-t * 12)) * t) * np.exp(-t * 3) + lp(rng.standard_normal(n), .05) * np.exp(-t * 8) * 1.5


def whoosh(d=.5):
    n = int(d * SR); x = rng.standard_normal(n); s = np.sin(np.linspace(0, np.pi, n))
    return (lp(x, .06) * .6 + lp(x, .25) * .4 * s) * s * 1.5


def ding(f=1320, d=.8):
    n = int(d * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2.01 * t)) * np.exp(-t * 5) * .6


def tick():
    n = int(.05 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 90)


def boing():
    n = int(.45 * SR); t = np.arange(n) / SR; f = 300 + 200 * np.sin(t * 40) * np.exp(-t * 6)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5)


def fanfare(key=60):
    x = np.zeros(int(2.4 * SR))
    for m, s, d in [(0, 0, .18), (4, .18, .18), (7, .36, .18), (12, .54, 1.6)]:
        k = int(d * SR); y = sum(lp(osc(hz(key + m + o), k), .2) for o in (0, 12)) * env(k, .01, .5); put(x, y, s, .35)
    return x


def crunch(d):
    n = int(d * SR); x = np.zeros(n); dens = np.sin(np.linspace(0, np.pi, n)) ** .6
    for _ in range(int(d * 1400)):
        i = int(rng.uniform(0, max(1, n - 400)))
        if rng.uniform() > dens[i]:
            continue
        L = int(rng.uniform(40, 220)); t = np.arange(L) / SR; f = rng.uniform(1800, 7000)
        x[i:i + L] += np.sin(2 * np.pi * f * t) * np.exp(-t * rng.uniform(600, 1500)) * rng.uniform(.2, 1)
    nz = rng.standard_normal(n)
    return x * .5 + (nz - lp(nz, .15)) * .12 * dens


def thud():
    n = int(.5 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * (70 + 40 * np.exp(-t * 20)) * t) * np.exp(-t * 12) + lp(rng.standard_normal(n), .08) * np.exp(-t * 18) * 2


def tock():
    n = int(.15 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * 420 * t) * np.exp(-t * 50)


FX = {"boom": lambda p: boom(p or 1.0), "whoosh": lambda p: whoosh(p or .5), "ding": lambda p: ding(p or 1320), "tick": lambda p: tick(),
      "boing": lambda p: boing(), "fanfare": lambda p: fanfare(), "crunch": lambda p: crunch(p or 1.0), "thud": lambda p: thud(), "tock": lambda p: tock()}


def read_wav(p):
    with wave.open(p) as w:
        sr, n, ch = w.getframerate(), w.getnframes(), w.getnchannels()
        a = np.frombuffer(w.readframes(n), "<i2").astype(np.float64) / 32768
    if ch > 1:
        a = a.reshape(-1, ch).mean(1)
    return np.interp(np.arange(0, len(a), sr / SR), np.arange(len(a)), a) if sr != SR else a


def norm(x):
    m = np.abs(x).max()
    return x / m if m > 0 else x


def main():
    sp = json.load(open(sys.argv[1])); T = float(sp["T"]); N = int(T * SR)
    mu = sp.get("music") or {}
    st = mu.get("style", "edm")
    mus = (calm_track(T, mu.get("bpm", 88), mu.get("key", 62)) if st == "calm"
           else beat_track(T, mu.get("bpm", 128), mu.get("key", 57), mu.get("prog", [0, -4, 3, -2]), mu.get("mood", "major")))[:N]
    fx = np.zeros(N); vo = np.zeros(N)
    for kind, at, g, *p in sp.get("fx", []):
        put(fx, FX[kind](p[0] if p else None), at, g)
    for path, at, *g in sp.get("voice", []):
        put(vo, read_wav(path), at, g[0] if g else 1.0)
    duck = 1.0
    if np.abs(vo).max() > 0:
        e = np.convolve((np.abs(vo) > .02).astype(float), np.ones(4000) / 4000, "same")
        duck = 1 - sp.get("duck", .25) * np.clip(e * 3, 0, 1)
    mix = norm(vo) * 1.0 + norm(mus) * sp.get("music_gain", .55) * duck + norm(fx) * sp.get("fx_gain", .4)
    mix = np.tanh(norm(mix) * 1.3) * .9
    pcm = (np.clip(mix, -1, 1) * 32767).astype("<i2")
    with wave.open(sys.argv[2], "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())


if __name__ == "__main__":
    main()
