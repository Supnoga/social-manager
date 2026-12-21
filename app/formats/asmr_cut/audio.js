// Zvuk k videu z udalostí scény (window.EVENTS), bez hudby a bez hlasu. Výsledok: WAV (base64), hlasitosť ~ -11 LUFS.
const SR = 48000;
function mkRng(s) { return () => (s = (s * 16807) % 2147483647) / 2147483647; }
function biquad(x, type, f, q = 0.707, gainDb = 0) { // RBJ filter
  const w = 2 * Math.PI * f / SR, cs = Math.cos(w), sn = Math.sin(w), al = sn / (2 * q), A = Math.pow(10, gainDb / 40);
  let b0, b1, b2, a0, a1, a2;
  if (type === 'bp') { b0 = al; b1 = 0; b2 = -al; a0 = 1 + al; a1 = -2 * cs; a2 = 1 - al; }
  else if (type === 'hp') { b0 = (1 + cs) / 2; b1 = -(1 + cs); b2 = (1 + cs) / 2; a0 = 1 + al; a1 = -2 * cs; a2 = 1 - al; }
  else if (type === 'lp') { b0 = (1 - cs) / 2; b1 = 1 - cs; b2 = (1 - cs) / 2; a0 = 1 + al; a1 = -2 * cs; a2 = 1 - al; }
  else { const sq = 2 * Math.sqrt(A) * al; b0 = A * ((A + 1) + (A - 1) * cs + sq); b1 = -2 * A * ((A - 1) + (A + 1) * cs); b2 = A * ((A + 1) + (A - 1) * cs - sq); a0 = (A + 1) - (A - 1) * cs + sq; a1 = 2 * ((A - 1) - (A + 1) * cs); a2 = (A + 1) - (A - 1) * cs - sq; }
  const y = new Float32Array(x.length); let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  for (let i = 0; i < x.length; i++) { const v = (b0 * x[i] + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2) / a0; x2 = x1; x1 = x[i]; y2 = y1; y1 = v; y[i] = v; }
  return y;
}
const band = (x, lo, hi) => biquad(biquad(x, 'hp', lo), 'lp', hi);

window.makeAudio = function (seed) {
  const ev = window.EVENTS, T = ev.total, n = Math.ceil(T * SR) + SR;
  const L = new Float32Array(n), R = new Float32Array(n); const rnd = mkRng((seed * 48271) % 2147483646 + 1);
  const noise = m => { const a = new Float32Array(m); for (let i = 0; i < m; i++) a[i] = rnd() * 2 - 1; return a; };
  function put(t, sig, pan = .5) { const i0 = Math.max(0, Math.round(t * SR)), gl = Math.sqrt(1 - pan), gr = Math.sqrt(pan); for (let i = 0; i < sig.length && i0 + i < n; i++) { L[i0 + i] += sig[i] * gl; R[i0 + i] += sig[i] * gr; } }
  function crackle(dur, dens, amp, lo = 1500, hi = 11000) { // suché chrumkanie mydla
    const m = Math.round(dur * SR), x = new Float32Array(m), k = Math.round(dens * dur);
    for (let q = 0; q < k; q++) { const p = Math.floor(rnd() * (m - 400)), l = 40 + Math.floor(rnd() * 220), tau = 8 + rnd() * 32, g = .3 + rnd() * .7; for (let i = 0; i < l; i++) x[p + i] += (rnd() * 2 - 1) * Math.exp(-i / tau) * g; }
    const y = band(x, lo, hi); for (let i = 0; i < m; i++) y[i] *= amp * Math.min(1, i / (0.02 * SR)) * (0.6 + 0.4 * i / m); return y;
  }
  function thock(amp, f = 190) { const m = Math.round(.12 * SR), nz = band(noise(m), 800, 5000), y = new Float32Array(m); for (let i = 0; i < m; i++) { const t = i / SR; y[i] = amp * (Math.sin(2 * Math.PI * f * t) * Math.exp(-t / .018) + .6 * nz[i] * Math.exp(-t / .004)); } return y; }
  function thud(amp) { const m = Math.round(.25 * SR), nz = band(noise(m), 200, 2500), y = new Float32Array(m); let ph = 0; for (let i = 0; i < m; i++) { const t = i / SR; ph += 2 * Math.PI * (95 + 60 * Math.exp(-t * 30)) / SR; y[i] = amp * (Math.sin(ph) * Math.exp(-t / .05) + .5 * nz[i] * Math.exp(-t / .015)); } return y; }
  function swish(amp, d = .16) { const m = Math.round(d * SR), x = band(noise(m), 2500, 9000); for (let i = 0; i < m; i++) x[i] *= amp * Math.sin(Math.PI * i / m) ** 2; return x; }
  function slide(amp) { const m = Math.round(.24 * SR), x = band(noise(m), 300, 2200); for (let i = 0; i < m; i++) x[i] *= amp * Math.sin(Math.PI * i / m); return x; }
  function tick(amp, lo = 700, hi = 1500) { const m = Math.round(.07 * SR), f = lo + rnd() * (hi - lo), nz = band(noise(m), 1500, 9000), y = new Float32Array(m); for (let i = 0; i < m; i++) { const t = i / SR; y[i] = amp * (Math.sin(2 * Math.PI * f * t) * Math.exp(-t / .009) + .9 * nz[i] * Math.exp(-t / .003)); } return y; }
  function motor(dur) { // tichý bzukot pílky
    const m = Math.round(dur * SR), y = new Float32Array(m), nz = band(noise(m), 3000, 7000);
    for (let i = 0; i < m; i++) { const t = i / SR; y[i] = (.035 * Math.sin(2 * Math.PI * 420 * t) + .018 * Math.sin(2 * Math.PI * 840 * t) + .012 * nz[i]) * Math.min(1, t / .3) * Math.min(1, (dur - t) / .3); } return y;
  }
  const wire = ev.toolA === 'wire', saw = ev.toolA === 'saw';
  for (const [t, k, a] of ev.ev) {
    if (k === 'cut') { put(t - a + .01, crackle(a, saw ? 2600 : 1400, saw ? .45 : .55, wire ? 2500 : 1500, wire ? 12000 : 11000), .5); if (!saw) put(t, thock(wire ? .35 : .7, wire ? 260 : 190), .5); }
    else if (k === 'chop') { put(t - .12, crackle(.13, 1600, .5), .45 + .1 * rnd()); put(t, thock(.6, 230), .5); }
    else if (k === 'press') put(t, crackle(a, 2200, .5, 1200, 10000), .5);
    else if (k === 'thock') put(t, thock(.8, 160), .5);
    else if (k === 'swish') put(t, swish(a ? .07 : (saw ? .03 : .10)), .4);
    else if (k === 'land') put(t, thud(.55), .55);
    else if (k === 'push') put(t, slide(.10), .5);
    else if (k === 'motor') put(t, motor(a), .5);
    else if (k === 'tick') put(t + rnd() * .01, tick(.12 + rnd() * .18), Math.min(.9, Math.max(.1, a)));
    else if (k === 'snap') put(t + rnd() * .01, tick(.08 + rnd() * .12, 1400, 2400), .5);
  }
  // krátky dozvuk miestnosti
  const ir = Math.round(.3 * SR), out = [new Float32Array(n), new Float32Array(n)];
  const taps = []; for (let q = 0; q < 120; q++) { const d = Math.floor(rnd() * ir) + 40; taps.push([d, (rnd() * 2 - 1) * Math.exp(-d / SR / .06) * .05]); }
  [L, R].forEach((src, c) => { const o = out[c]; o.set(src); for (const [d, g] of taps) for (let i = d; i < n; i++) o[i] += src[i - d] * g; });
  // hlasitosť: K-váženie + brána (zjednodušené ITU-R BS.1770), cieľ -11 LUFS, mäkké obmedzenie špičiek
  const N2 = Math.floor(T * SR);
  const lufs = () => { const blk = Math.round(.4 * SR), hop = Math.round(.1 * SR), kw = out.map(x => biquad(biquad(x.subarray(0, N2), 'hs', 1500, .707, 4), 'hp', 38, .5)); const ms = [];
    for (let s = 0; s + blk <= N2; s += hop) { let e = 0; for (const x of kw) for (let i = s; i < s + blk; i++) e += x[i] * x[i]; ms.push(e / blk); }
    const g1 = ms.filter(m => -0.691 + 10 * Math.log10(m + 1e-12) > -70); const mean1 = g1.reduce((a, b) => a + b, 0) / Math.max(1, g1.length);
    const g2 = g1.filter(m => m > mean1 * Math.pow(10, -1)); return -0.691 + 10 * Math.log10(g2.reduce((a, b) => a + b, 0) / Math.max(1, g2.length) + 1e-12); };
  for (let it = 0; it < 3; it++) { const g = Math.pow(10, (-11 - lufs()) / 20); for (const x of out) for (let i = 0; i < N2; i++) x[i] = Math.tanh(x[i] * g / .89) * .89; }
  const final = lufs();
  // WAV 16 bit stereo
  const buf = new ArrayBuffer(44 + N2 * 4), dv = new DataView(buf); const ws = (o, s) => { for (let i = 0; i < s.length; i++) dv.setUint8(o + i, s.charCodeAt(i)); };
  ws(0, 'RIFF'); dv.setUint32(4, 36 + N2 * 4, true); ws(8, 'WAVEfmt '); dv.setUint32(16, 16, true); dv.setUint16(20, 1, true); dv.setUint16(22, 2, true);
  dv.setUint32(24, SR, true); dv.setUint32(28, SR * 4, true); dv.setUint16(32, 4, true); dv.setUint16(34, 16, true); ws(36, 'data'); dv.setUint32(40, N2 * 4, true);
  for (let i = 0; i < N2; i++) { dv.setInt16(44 + i * 4, Math.max(-1, Math.min(1, out[0][i])) * 32767, true); dv.setInt16(46 + i * 4, Math.max(-1, Math.min(1, out[1][i])) * 32767, true); }
  const u8 = new Uint8Array(buf); let s = ''; for (let i = 0; i < u8.length; i += 32768) s += String.fromCharCode.apply(null, u8.subarray(i, i + 32768));
  return { wav: btoa(s), lufs: final };
};
