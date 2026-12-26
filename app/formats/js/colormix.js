// „Uhádni výslednú farbu“: miešanie farieb v leskom slime (21.12.2026). Vlastná simulácia kvapaliny (mriežka 180x180),
// farby sa miešajú ako farby (nie ako svetlo), lopatka krúti, na konci odhalenie výslednej farby. 3 kolá v jednom videu.
const G = 180, SC = 5, OX = 90, OY = 560, RT = 9.0;
const PRE = 1.0;   // video začína až 1 s po začiatku prvého kola: na prvej snímke sú farby už v miske (26.12.2026)
const PAL = { RED: [.92, .10, .16], BLUE: [.12, .30, .95], YELLOW: [1, .86, .08], WHITE: [.98, .98, .98], GREEN: [.10, .75, .30],
  PINK: [1, .42, .72], ORANGE: [1, .52, .05], PURPLE: [.55, .18, .85], CYAN: [0, .8, .95], BLACK: [.08, .08, .1] };
const NAMED = [['PURPLE', [.5, .25, .62]], ['LAVENDER', [.72, .6, .9]], ['VIOLET', [.45, .2, .75]], ['MAGENTA', [.85, .15, .6]], ['PINK', [1, .55, .75]],
  ['CORAL', [1, .45, .4]], ['PEACH', [1, .7, .55]], ['ORANGE', [1, .55, .1]], ['GOLD', [.95, .75, .15]], ['YELLOW', [1, .9, .2]], ['LIME', [.65, .9, .2]],
  ['GREEN', [.2, .65, .3]], ['OLIVE', [.5, .5, .15]], ['TEAL', [.1, .55, .55]], ['TURQUOISE', [.2, .8, .75]], ['SKY BLUE', [.45, .7, .95]],
  ['BLUE', [.15, .3, .85]], ['NAVY', [.1, .15, .4]], ['BROWN', [.45, .28, .15]], ['TAN', [.8, .65, .45]], ['MAROON', [.5, .1, .15]],
  ['MINT', [.6, .95, .75]], ['GRAY', [.5, .5, .5]], ['PLUM', [.55, .3, .45]], ['SALMON', [.98, .55, .5]], ['ROSE', [.9, .35, .5]],
  ['BURGUNDY', [.5, .08, .2]], ['FOREST GREEN', [.12, .4, .18]], ['KHAKI', [.75, .7, .45]], ['DARK GRAY', [.25, .25, .27]], ['BEIGE', [.93, .87, .75]], ['LILAC', [.8, .65, .9]], ['LIGHT BROWN', [.6, .45, .32]], ['TAUPE', [.48, .42, .36]]];
let R = [], SFXR = [], ROUNDS;
function mixRGB(ws, cols) {   // farby ako farby: vážený geometrický priemer odrazivosti + mierne sýtejšie
  let s = 0; for (const w of ws) s += w; const out = [0, 0, 0];
  for (let c = 0; c < 3; c++) { let l = 0; for (let i = 0; i < ws.length; i++) l += ws[i] / s * Math.log(Math.max(.02, cols[i][c])); out[c] = Math.exp(l); }
  const m = (out[0] + out[1] + out[2]) / 3; return out.map(v => clamp(m + (v - m) * 1.25));
}
function nameOf(c) { let best = null, bd = 1e9; for (const [n, v] of NAMED) { const d = 2 * (c[0] - v[0]) ** 2 + 4 * (c[1] - v[1]) ** 2 + 3 * (c[2] - v[2]) ** 2; if (d < bd) { bd = d; best = n; } } return best; }

function setup(D) {
  const rnd = RNG(D.seed || 1); const names = Object.keys(PAL).filter(n => n !== 'BLACK');
  ROUNDS = [];
  const first = (D.colors || []).filter(n => PAL[n]);
  for (let r = 0; r < 3; r++) {
    let set = r === 0 && first.length >= 2 ? first.slice(0, 3) : null;
    while (!set) { const k = rnd() < .6 ? 3 : 2, s = []; while (s.length < k) { const n = rnd.pick(names); if (!s.includes(n)) s.push(n); }
      if (k === 3 && s.includes('WHITE') === false && rnd() < .3) s[2] = 'WHITE';
      const key = s.slice().sort().join('+'), f0 = mixRGB(s.map(() => 1), s.map(n => PAL[n]));
      if (!ROUNDS.some(x => x.key === key) && Math.max(...f0) - Math.min(...f0) > .2) set = s; }   // bez blatových (hnedých) výsledkov
    const cols = set.map(n => PAL[n]), fin = mixRGB(cols.map(() => 1), cols);
    ROUNDS.push({ names: set, cols, fin, finName: nameOf(fin), key: set.slice().sort().join('+') });
  }
  // zvuky
  for (let r = 0; r < 3; r++) { const t0 = r * RT; ROUNDS[r].names.forEach((_, i) => { const a = t0 + .15 + i * .3 - PRE; if (a > -.5) sfx(Math.max(0, a), 'pour'); }); sfx(t0 + 7.6 - PRE, 'reveal'); }
  const T = RT * 3;
  for (let t = 1.5; t < T; t += 1 / 12) { const lt = t % RT; if (lt > 1.5 && lt < 8.0) sfx(t - PRE + Math.random() * .05, 'squish', { amt: Math.min(1, (lt - 1.4) / 1.5) }); }
  const r0 = ROUNDS[0];
  return { frames: Math.round((T - PRE) * FPS), fps: FPS, kind: 'colormix', rounds: ROUNDS.map(r => r.names.join(' + ') + ' = ' + r.finName),
    description: ROUNDS.map(r => r.names.map(n => n[0] + n.slice(1).toLowerCase()).join(' + ') + ' = ?').join('\n') + '\nDid you guess all 3 right? Comment your score!',
    tags: ['color mixing', 'satisfying', 'slime', 'guess the color', 'asmr'] };
}

// ---------------- kvapalina ----------------
const N2 = G * G; let U, V, U2, V2, P, DV, C, C2, HH, HH2, CUR = -1, LASTF = -1, prev;
function alloc(k) { U = new Float32Array(N2); V = new Float32Array(N2); U2 = new Float32Array(N2); V2 = new Float32Array(N2); P = new Float32Array(N2); DV = new Float32Array(N2);
  C = []; C2 = []; for (let i = 0; i < k; i++) { C.push(new Float32Array(N2)); C2.push(new Float32Array(N2)); } HH = new Float32Array(N2).fill(.5); HH2 = new Float32Array(N2); prev = null; }
function samp(f, x, y) { x = clamp(x, 0, G - 1.001); y = clamp(y, 0, G - 1.001); const i = x | 0, j = y | 0, fx = x - i, fy = y - j, o = j * G + i;
  return (f[o] * (1 - fx) + f[o + 1] * fx) * (1 - fy) + (f[o + G] * (1 - fx) + f[o + G + 1] * fx) * fy; }
function advect(src, dst, dt) { for (let y = 0, o = 0; y < G; y++) for (let x = 0; x < G; x++, o++) dst[o] = samp(src, x - U[o] * dt, y - V[o] * dt); }
function project() {
  for (let y = 1; y < G - 1; y++) for (let x = 1; x < G - 1; x++) { const o = y * G + x; DV[o] = (U[o + 1] - U[o - 1] + V[o + G] - V[o - G]) * .5; }
  P.fill(0);
  for (let it = 0; it < 25; it++) for (let y = 1; y < G - 1; y++) for (let x = 1; x < G - 1; x++) { const o = y * G + x; P[o] = (P[o - 1] + P[o + 1] + P[o - G] + P[o + G] - DV[o]) * .25; }
  for (let y = 1; y < G - 1; y++) for (let x = 1; x < G - 1; x++) { const o = y * G + x; U[o] -= .5 * (P[o + 1] - P[o - 1]); V[o] -= .5 * (P[o + G] - P[o - G]); }
  for (let i = 0; i < G; i++) for (const o of [i, (G - 1) * G + i, i * G, i * G + G - 1, G + i, (G - 2) * G + i, i * G + 1, i * G + G - 2]) { U[o] = 0; V[o] = 0; }
}
function centers(k) { return Array.from({ length: k }, (_, i) => [G / 2 + 48 * Math.cos(2 * Math.PI * i / k - Math.PI / 2), G / 2 + 48 * Math.sin(2 * Math.PI * i / k - Math.PI / 2)]); }
function spat(lt) { if (lt < 1.4) return null; const k = lt - 1.4, sp = Math.min(1, k / 1.5) + .6, a = k * 2.6 * sp, r = 52 + 22 * Math.sin(k * 1.3);
  return [G / 2 + r * Math.cos(a) + 14 * Math.sin(k * 3.1), G / 2 + r * Math.sin(a) * .95 + 10 * Math.cos(k * 2.3)]; }
function simStep(r, lt) {
  const RD = ROUNDS[r], k = RD.cols.length, cs = centers(k), dt = 1 / FPS;
  cs.forEach(([cx, cy], i) => { if (lt > .15 + i * .3 && lt < .55 + i * .3) for (let y = 0, o = 0; y < G; y++) for (let x = 0; x < G; x++, o++) { const d = (x - cx) ** 2 + (y - cy) ** 2; if (d < 6000) C[i][o] = Math.min(1.2, C[i][o] + Math.exp(-d / (2 * 26 * 26)) * .25); } });
  const p = spat(lt);
  if (p && prev) { const dx = p[0] - prev[0], dy = p[1] - prev[1];
    for (let y = Math.max(0, p[1] - 30 | 0); y < Math.min(G, p[1] + 30); y++) for (let x = Math.max(0, p[0] - 30 | 0); x < Math.min(G, p[0] + 30); x++) {
      const o = y * G + x, g = Math.exp(-((x - p[0]) ** 2 + (y - p[1]) ** 2) / (2 * 81)); U[o] += g * dx * FPS * .9; V[o] += g * dy * FPS * .9; HH[o] += g * .05; } }
  prev = p;
  advect(U, U2, dt); advect(V, V2, dt); for (let o = 0; o < N2; o++) { U[o] = U2[o] * .985; V[o] = V2[o] * .985; }
  project();
  for (let i = 0; i < k; i++) { advect(C[i], C2[i], dt); [C[i], C2[i]] = [C2[i], C[i]]; }
  advect(HH, HH2, dt); for (let o = 0; o < N2; o++) HH[o] = HH2[o] * .995 + .5 * .005;
}
const IMG = new ImageData(G, G), TMP = document.createElement('canvas'); TMP.width = TMP.height = G; const TX = TMP.getContext('2d');
const HB = new Float32Array(N2), HB2 = new Float32Array(N2);
function paintFluid(r, lt) {
  const RD = ROUNDS[r], k = RD.cols.length, fin = clamp((lt - 6.4) / 1.4), fe = ease(fin), ws = new Array(k), tray = [.93, .93, .95], d = IMG.data;
  for (let o = 0; o < N2; o++) { let t = 0; for (let i = 0; i < k; i++) t += C[i][o]; HB[o] = HH[o] + t * .3; }
  for (let pass = 0; pass < 2; pass++) { for (let y = 1; y < G - 1; y++) for (let x = 1; x < G - 1; x++) { const o = y * G + x; HB2[o] = (HB[o] * 4 + HB[o - 1] + HB[o + 1] + HB[o - G] + HB[o + G]) / 8; } HB.set(HB2); }
  for (let y = 0, o = 0; y < G; y++) for (let x = 0; x < G; x++, o++) {
    let t = 0; for (let i = 0; i < k; i++) { ws[i] = C[i][o] + .02; t += C[i][o]; }
    let col = mixRGB(ws, RD.cols); if (fe > 0) col = col.map((v, c) => v * (1 - fe) + RD.fin[c] * fe);
    let cov = clamp(t * 2.2); if (lt > 1.6) cov = Math.max(cov, Math.min(1, (lt - 1.6) / 2));
    const gx = (HB[Math.min(N2 - 1, o + 1)] - HB[Math.max(0, o - 1)]), gy = (HB[Math.min(N2 - 1, o + G)] - HB[Math.max(0, o - G)]);
    const sh = 1 + (-gx * .9 - gy * 1.2) * 4 * cov, sp = Math.pow(clamp((-gx - gy) * 18), 2) * cov;
    for (let c = 0; c < 3; c++) d[o * 4 + c] = clamp((col[c] * cov + tray[c] * (1 - cov)) * sh + sp * .5) * 255;
    d[o * 4 + 3] = 255;
  }
  TX.putImageData(IMG, 0, 0); X.save(); rrect(OX, OY, 900, 900, 80); X.clip(); X.imageSmoothingEnabled = true; X.imageSmoothingQuality = 'high'; X.drawImage(TMP, OX, OY, 900, 900); X.restore();
}
function frame(f) {
  f += PRE * FPS;
  const r = Math.min(2, Math.floor(f / (RT * FPS))), lf = f - r * RT * FPS, lt = lf / FPS;
  if (r !== CUR) { alloc(ROUNDS[r].cols.length); CUR = r; LASTF = -1; }
  while (LASTF < lf) { LASTF++; simStep(r, LASTF / FPS); }
  const RD = ROUNDS[r];
  const g = X.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#2A1838'); g.addColorStop(1, '#3B2350'); X.fillStyle = g; X.fillRect(0, 0, W, H);
  paintFluid(r, lt);
  X.strokeStyle = 'rgba(255,255,255,.9)'; X.lineWidth = 10; rrect(OX, OY, 900, 900, 80); X.stroke();
  centers(RD.cols.length).forEach(([cx, cy], i) => { const a0 = .15 + i * .3; if (lt > a0 - .3 && lt < a0 + .4) { const yb = OY + cy * SC, yt = OY - 300;
    X.strokeStyle = rgba(RD.cols[i]); X.lineCap = 'round'; X.lineWidth = 46 * (1 - Math.max(0, lt - a0) / .4); X.beginPath(); X.moveTo(OX + cx * SC, yt); X.lineTo(OX + cx * SC, yt + (yb - yt) * Math.min(1, (lt - a0 + .3) / .3)); X.stroke(); } });
  const p = spat(lt);
  if (p && lt < 8.2) { X.save(); X.translate(OX + p[0] * SC, OY + p[1] * SC); X.rotate(-.5);
    X.fillStyle = 'rgba(0,0,0,.25)'; rrect(-20, -316, 60, 330, 26); X.fill();
    const sg = X.createLinearGradient(-30, 0, 30, 0); sg.addColorStop(0, '#8C939E'); sg.addColorStop(.5, '#F2F4F8'); sg.addColorStop(1, '#80858F'); X.fillStyle = sg; rrect(-30, -330, 60, 330, 26); X.fill();
    X.fillStyle = '#FF6B00'; rrect(-22, -560, 44, 250, 18); X.fill(); X.restore(); }
  text('GUESS THE FINAL COLOR', W / 2, 140, 80, '#fff', { stroke: 14, maxw: 1000 });
  const n = RD.cols.length, x0 = W / 2 - (n * 220 - 60) / 2;
  RD.names.forEach((nm, i) => { const x = x0 + i * 220 + 80; X.fillStyle = rgba(RD.cols[i]); circle(x, 330, 52); X.fill(); X.strokeStyle = 'rgba(255,255,255,.9)'; X.lineWidth = 5; circle(x, 330, 52); X.stroke();
    text(nm, x, 420, 36, 'rgba(255,255,255,.9)', { weight: 700 }); if (i < n - 1) text('+', x + 110, 330, 70, '#fff'); });
  text(`ROUND ${r + 1}/3`, W / 2, 1560, 46, 'rgba(255,255,255,.7)', { weight: 700 });
  if (lt > 7.6) { const a = ease((lt - 7.6) / .35), s = .6 + .4 * back((lt - 7.6) / .4); X.save(); X.translate(W / 2, 1700); X.scale(s, s); X.globalAlpha = a;
    X.fillStyle = rgba(RD.fin); rrect(-330, -80, 660, 160, 80); X.fill(); X.strokeStyle = '#fff'; X.lineWidth = 8; rrect(-330, -80, 660, 160, 80); X.stroke();
    text('= ' + RD.finName, 0, 0, 84, '#fff', { stroke: 10, scol: 'rgba(0,0,0,.6)', maxw: 600 }); X.restore(); }
  else if (lt > 3) text('Comment your guess!', W / 2, 1700, 52, 'rgba(255,255,255,.85)', { weight: 700 });
}
function sound() {
  return renderSound(RT * 3 - PRE + .2, { bpm: 92, key: 65, prog: [[0, 4, 7], [-3, 0, 4], [-7, -3, 0], [-5, -1, 2]], drums: true }, (ac, d, t, kind, o) => {
    if (kind === 'pour') { nz(ac, d, t, .5, .5, 'lowpass', 700, 1, .05, 0, 300); osc(ac, d, t + .15, 160, 'sine', .4, .25, .005, 0, 70); }
    if (kind === 'squish') { const a = .15 + .45 * o.amt * Math.random(); nz(ac, d, t, .05 + Math.random() * .05, a, 'bandpass', 400 + Math.random() * 900, 3, .004, (Math.random() - .5) * .6);
      if (Math.random() < .4) osc(ac, d, t, 300 + Math.random() * 500, 'sine', a * .5, .05, .003, 0, 150); }
    if (kind === 'reveal') [72, 76, 79, 84].forEach((m, j) => osc(ac, d, t + j * .08, NOTE(m), 'triangle', .35, .9, .005));
  }, .45);
}
