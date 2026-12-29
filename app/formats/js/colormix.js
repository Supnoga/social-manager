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
let R = [], SFXR = [], ROUNDS, VES = 'square', STIR = 0, WB = ['#2A1838', '#3B2350'], MODE = 'mix', Q;
function mixRGB(ws, cols) {   // farby ako farby: vážený geometrický priemer odrazivosti + mierne sýtejšie
  let s = 0; for (const w of ws) s += w; const out = [0, 0, 0];
  for (let c = 0; c < 3; c++) { let l = 0; for (let i = 0; i < ws.length; i++) l += ws[i] / s * Math.log(Math.max(.02, cols[i][c])); out[c] = Math.exp(l); }
  const m = (out[0] + out[1] + out[2]) / 3; return out.map(v => clamp(m + (v - m) * 1.25));
}
function nameOf(c) { let best = null, bd = 1e9; for (const [n, v] of NAMED) { const d = 2 * (c[0] - v[0]) ** 2 + 4 * (c[1] - v[1]) ** 2 + 3 * (c[2] - v[2]) ** 2; if (d < bd) { bd = d; best = n; } } return best; }

function setupMix(D) {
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
const N2 = G * G; let FU, V, U2, V2, P, DV, C, C2, HH, HH2, CUR = -1, LASTF = -1, prev;
function alloc(k) { FU = new Float32Array(N2); V = new Float32Array(N2); U2 = new Float32Array(N2); V2 = new Float32Array(N2); P = new Float32Array(N2); DV = new Float32Array(N2);
  C = []; C2 = []; for (let i = 0; i < k; i++) { C.push(new Float32Array(N2)); C2.push(new Float32Array(N2)); } HH = new Float32Array(N2).fill(.5); HH2 = new Float32Array(N2); prev = null; }
function samp(f, x, y) { x = clamp(x, 0, G - 1.001); y = clamp(y, 0, G - 1.001); const i = x | 0, j = y | 0, fx = x - i, fy = y - j, o = j * G + i;
  return (f[o] * (1 - fx) + f[o + 1] * fx) * (1 - fy) + (f[o + G] * (1 - fx) + f[o + G + 1] * fx) * fy; }
function advect(src, dst, dt) { for (let y = 0, o = 0; y < G; y++) for (let x = 0; x < G; x++, o++) dst[o] = samp(src, x - FU[o] * dt, y - V[o] * dt); }
function project() {
  for (let y = 1; y < G - 1; y++) for (let x = 1; x < G - 1; x++) { const o = y * G + x; DV[o] = (FU[o + 1] - FU[o - 1] + V[o + G] - V[o - G]) * .5; }
  P.fill(0);
  for (let it = 0; it < 25; it++) for (let y = 1; y < G - 1; y++) for (let x = 1; x < G - 1; x++) { const o = y * G + x; P[o] = (P[o - 1] + P[o + 1] + P[o - G] + P[o + G] - DV[o]) * .25; }
  for (let y = 1; y < G - 1; y++) for (let x = 1; x < G - 1; x++) { const o = y * G + x; FU[o] -= .5 * (P[o + 1] - P[o - 1]); V[o] -= .5 * (P[o + G] - P[o - G]); }
  for (let i = 0; i < G; i++) for (const o of [i, (G - 1) * G + i, i * G, i * G + G - 1, G + i, (G - 2) * G + i, i * G + 1, i * G + G - 2]) { FU[o] = 0; V[o] = 0; }
}
function centers(k) { return Array.from({ length: k }, (_, i) => [G / 2 + (VES === 'square' ? 48 : 38) * Math.cos(2 * Math.PI * i / k - Math.PI / 2), G / 2 + (VES === 'square' ? 48 : 38) * Math.sin(2 * Math.PI * i / k - Math.PI / 2)]); }
function spat(lt) { if (lt < 1.4) return null; if (VES !== 'square') { const q = spat0(lt); return [G / 2 + (q[0] - G / 2) * .72, G / 2 + (q[1] - G / 2) * .72]; } return spat0(lt); }
function spat0(lt) { const k = lt - 1.4, sp = Math.min(1, k / 1.5) + .6, a = k * 2.6 * sp, r = 52 + 22 * Math.sin(k * 1.3);
  if (STIR === 1) return [G / 2 + 62 * Math.sin(k * 3.4), G / 2 + 58 * Math.sin(k * 1.15 + 1)];
  if (STIR === 2) return [G / 2 + 60 * Math.sin(k * 2.2), G / 2 + 52 * Math.sin(k * 4.4)];
  return [G / 2 + r * Math.cos(a) + 14 * Math.sin(k * 3.1), G / 2 + r * Math.sin(a) * .95 + 10 * Math.cos(k * 2.3)]; }
function simStep(r, lt) {
  const RD = ROUNDS[r], k = RD.cols.length, cs = centers(k), dt = 1 / FPS;
  cs.forEach(([cx, cy], i) => { if (lt > .15 + i * .3 && lt < .55 + i * .3) for (let y = 0, o = 0; y < G; y++) for (let x = 0; x < G; x++, o++) { const d = (x - cx) ** 2 + (y - cy) ** 2; if (d < 6000) C[i][o] = Math.min(1.2, C[i][o] + Math.exp(-d / (2 * 26 * 26)) * .25); } });
  const p = spat(lt);
  if (p && prev) { const dx = p[0] - prev[0], dy = p[1] - prev[1];
    for (let y = Math.max(0, p[1] - 30 | 0); y < Math.min(G, p[1] + 30); y++) for (let x = Math.max(0, p[0] - 30 | 0); x < Math.min(G, p[0] + 30); x++) {
      const o = y * G + x, g = Math.exp(-((x - p[0]) ** 2 + (y - p[1]) ** 2) / (2 * 81)); FU[o] += g * dx * FPS * .9; V[o] += g * dy * FPS * .9; HH[o] += g * .05; } }
  prev = p;
  advect(FU, U2, dt); advect(V, V2, dt); for (let o = 0; o < N2; o++) { FU[o] = U2[o] * .985; V[o] = V2[o] * .985; }
  project();
  for (let i = 0; i < k; i++) { advect(C[i], C2[i], dt); [C[i], C2[i]] = [C2[i], C[i]]; }
  advect(HH, HH2, dt); for (let o = 0; o < N2; o++) HH[o] = HH2[o] * .995 + .5 * .005;
}
const IMG = new ImageData(G, G), TMP = document.createElement('canvas'); TMP.width = TMP.height = G; const TX = TMP.getContext('2d');
const HI = new ImageData(G, G), HD = HI.data, HC = document.createElement('canvas'); HC.width = HC.height = G; const HX = HC.getContext('2d');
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
    const sh = 1 + (-gx * .9 - gy * 1.2) * 2.6 * cov, sp = 0; HD[o * 4] = HD[o * 4 + 1] = HD[o * 4 + 2] = clamp(HB[o] * .5) * 255; HD[o * 4 + 3] = 255;
    for (let c = 0; c < 3; c++) d[o * 4 + c] = clamp((col[c] * cov + tray[c] * (1 - cov)) * sh + sp * .5) * 255;
    d[o * 4 + 3] = 255;
  }
  TX.putImageData(IMG, 0, 0); HX.putImageData(HI, 0, 0);
  const g = ST.use('bowl', () => { const P = vpts(), sh = new T3.Shape(P.map(q => new T3.Vector2(px(q[0]), py(q[1])))), ge = new T3.ShapeGeometry(sh), uv = ge.attributes.uv, po = ge.attributes.position; for (let i = 0; i < uv.count; i++) uv.setXY(i, (po.getX(i) - px(OX)) / 9, (po.getY(i) - py(OY + 900)) / 9);
    const m = ST.mat('candy', '#fff'); m.roughness = .16; m.map = new T3.CanvasTexture(TMP); m.map.colorSpace = T3.SRGBColorSpace; m.bumpMap = new T3.CanvasTexture(HC); m.bumpScale = 9; m.envMapIntensity = .8; const f0 = ST.add(new T3.Mesh(ge, m), false); f0.position.z = .1;
    const w = ST.mat('candy', '#ffffff'), c = new T3.CatmullRomCurve3(P.map(q => new T3.Vector3(px(q[0]), py(q[1]), .2)), true, 'catmullrom', VES === 'heart' ? .1 : .5); ST.add(new T3.Mesh(new T3.TubeGeometry(c, 300, .27, 18, true), w)); const b = ST.add(new T3.Mesh(new T3.ExtrudeGeometry(sh, { depth: 1.1, bevelEnabled: false }), w)); b.position.z = -1.2; return { m }; });
  g.data.m.map.needsUpdate = g.data.m.bumpMap.needsUpdate = true;
}
function frameMix(f) {
  f += PRE * FPS;
  const r = Math.min(2, Math.floor(f / (RT * FPS))), lf = f - r * RT * FPS, lt = lf / FPS;
  if (r !== CUR) { alloc(ROUNDS[r].cols.length); CUR = r; LASTF = -1; }
  while (LASTF < lf) { LASTF++; simStep(r, LASTF / FPS); }
  const RD = ROUNDS[r];
  bgw(f);
  paintFluid(r, lt);
  centers(RD.cols.length).forEach(([cx, cy], i) => { const a0 = .15 + i * .3; if (lt > a0 - .3 && lt < a0 + .4) { const yb = OY + cy * SC, yt = OY - 300;
    const yy = yt + (yb - yt) * Math.min(1, (lt - a0 + .3) / .3), th = 1 - Math.max(0, lt - a0) / .4, o = ST.use('pour' + i, () => { const m = ST.mat('candy', '#fff'); ST.tube(.26, .3, 1, m, 24); return { m }; }); o.data.m.color.setRGB(...RD.cols[i], T3.SRGBColorSpace); ST.at(o, OX + cx * SC, (yt + yy) / 2, .5, 0, th, (yy - yt) / U, th); } });
  const p = spat(lt);
  if (p && lt < 8.2) { const o = ST.use('spat', () => { const b = ST.rbox(.95, 2.1, .16, .06, ST.mat('chrome', '#eef1f6')); b.position.y = .95; const n = ST.tube(.1, .1, 1.1, ST.mat('chrome', '#eef1f6'), 20); n.position.y = 2.4; const h = ST.tube(.24, .2, 2.6, ST.mat('candy', '#FF6B00'), 28); h.position.y = 4; }); ST.at(o, OX + p[0] * SC, OY + p[1] * SC, .75, -.5); o.rotation.x = .28; }
  text('GUESS THE FINAL COLOR', W / 2, 170, 80, '#fff', { stroke: 15, maxw: 900 });
  const n = RD.cols.length, x0 = W / 2 - (n * 220 - 60) / 2;
  RD.names.forEach((nm, i) => { const x = x0 + i * 220 + 80; sph('s' + i, x, 330, 62, RD.cols[i], .3);
    text(nm, x, 435, 38, '#fff', { stroke: 9 }); if (i < n - 1) text('+', x + 110, 330, 76, '#fff', { stroke: 13 }); });
  text(`ROUND ${r + 1}/3`, W / 2, 1570, 50, '#fff', { stroke: 10 });
  if (lt > 7.6) { const a = ease((lt - 7.6) / .35), s = .6 + .4 * back((lt - 7.6) / .4); X.save(); X.translate(W / 2, 1700); X.scale(s, s); X.globalAlpha = a;
    X.fillStyle = rgba(RD.fin); rrect(-330, -80, 660, 160, 80); X.fill(); X.strokeStyle = '#fff'; X.lineWidth = 8; rrect(-330, -80, 660, 160, 80); X.stroke();
    text('= ' + RD.finName, 0, 0, 84, '#fff', { stroke: 10, scol: 'rgba(0,0,0,.6)', maxw: 600 }); X.restore(); }
  else if (lt > 3) text('Comment your guess!', W / 2, 1700, 58, '#FFE36B', { stroke: 12 });
}
function soundMix(T) {
  return renderSound(T, { bpm: 92, key: 65, prog: [[0, 4, 7], [-3, 0, 4], [-7, -3, 0], [-5, -1, 2]], drums: true }, (ac, d, t, kind, o) => {
    if (kind === 'pour') { nz(ac, d, t, .5, .5, 'lowpass', 700, 1, .05, 0, 300); osc(ac, d, t + .15, 160, 'sine', .4, .25, .005, 0, 70); }
    if (kind === 'squish') { const a = .15 + .45 * o.amt * Math.random(); nz(ac, d, t, .05 + Math.random() * .05, a, 'bandpass', 400 + Math.random() * 900, 3, .004, (Math.random() - .5) * .6);
      if (Math.random() < .4) osc(ac, d, t, 300 + Math.random() * 500, 'sine', a * .5, .05, .003, 0, 150); }
    if (kind === 'tick') osc(ac, d, t, 1100, 'sine', .4, .08, .001);
    if (kind === 'reveal') [72, 76, 79, 84].forEach((m, j) => osc(ac, d, t + j * .08, NOTE(m), 'triangle', .35, .9, .005));
  }, .45);
}

// ---------- 28.12.2026: tri rôzne hry, štyri nádoby, osem svetov, tri spôsoby miešania (Oliver: „veľa sa to opakuje“) ----------
// mix = uhádni výsledok, reverse = z čoho vznikla táto farba, shade = nájdi políčko s iným odtieňom
const WBS = [['#C9B4FF', '#7A55D6'], ['#8FE3FF', '#3E9BE0'], ['#FFC9DE', '#F2689A'], ['#D9F7B8', '#5FBF6A'], ['#FFE39A', '#FF9A4A'], ['#9CC4FF', '#2F62C9'], ['#FF8C7A', '#A81E4E'], ['#EAE6FF', '#9C8BEF']];
function bgw(f) { if (!ST.R) ST.init(); if (!ST.built) { ST.built = 1; ST.reset({ sunk: 2.2, eye: [1.2, 5] }); ST.wall(WB[0], WB[1], -1.5); } ST.begin(); }
const vpts = () => { const p = [], cx = OX + 450, cy = OY + 450, bz = (a, b, c, d) => { for (let i = 0; i < 40; i++) { const t = i / 40, u = 1 - t; p.push([0, 1].map(k => u * u * u * a[k] + 3 * u * u * t * b[k] + 3 * u * t * t * c[k] + t * t * t * d[k])); } };
  if (VES === 'heart') { bz([cx, cy + 440], [cx - 760, cy - 60], [cx - 420, cy - 620], [cx, cy - 260]); bz([cx, cy - 260], [cx + 420, cy - 620], [cx + 760, cy - 60], [cx, cy + 440]); }
  else for (let i = 0; i < 120; i++) { const a = i / 120 * 6.2832, c = Math.cos(a), z = Math.sin(a), q = VES === 'circle' ? 450 : VES === 'square' ? 450 / Math.pow(Math.pow(Math.abs(c), 9) + Math.pow(Math.abs(z), 9), 1 / 9) : 385 + 62 * Math.cos(8 * a); p.push([cx + q * c, cy + q * z]); }
  return p; };
const sph = (key, x, y, r, c, z = 0, sx = 1, sy = 1) => { const g = ST.use(key, () => { const m = ST.mat('candy', '#fff'); ST.ball(1, m, 48); return { m }; }); g.data.m.color.setRGB(...c, T3.SRGBColorSpace); const k = r / U; ST.at(g, x, y, z, 0, k * sx, k * sy, k); };
function vessel() { const cx = OX + 450, cy = OY + 450; if (VES === 'square') return rrect(OX, OY, 900, 900, 80); X.beginPath();
  if (VES === 'circle') X.arc(cx, cy, 450, 0, 7);
  else if (VES === 'heart') { X.moveTo(cx, cy + 440); X.bezierCurveTo(cx - 760, cy - 60, cx - 420, cy - 620, cx, cy - 260); X.bezierCurveTo(cx + 420, cy - 620, cx + 760, cy - 60, cx, cy + 440); }
  else for (let i = 0; i <= 160; i++) { const a = i / 160 * 6.2832, r = 385 + 62 * Math.cos(8 * a); X.lineTo(cx + r * Math.cos(a), cy + r * Math.sin(a)); }
  X.closePath(); }
const nm2 = s => s.map(n => n[0] + n.slice(1).toLowerCase()).join(' + ');
const RQ = 7.2, SQ = [3.6, 3.8, 4, 4.2, 4.4, 4.6];
function setupReverse(D) {
  const r = RNG(D.seed), names = Object.keys(PAL).filter(n => n !== 'BLACK'), seen = new Set(); Q = [];
  while (Q.length < 4) { const k = Q.length < 2 ? 2 : 3, pick = () => { const s = []; while (s.length < k) { const n = r.pick(names); if (!s.includes(n)) s.push(n); } return s; }, a = pick(), key = a.slice().sort().join(), fin = mixRGB(a.map(() => 1), a.map(n => PAL[n])); if (seen.has(key) || Math.max(...fin) - Math.min(...fin) < .28) continue;
    const far = s => { const c = mixRGB(s.map(() => 1), s.map(n => PAL[n])); return Math.hypot(...c.map((v, i) => v - fin[i])); }, opts = [a]; let g = 0; while (opts.length < 3 && g++ < 400) { const b = pick(); if (far(b) > .3 && !opts.some(o => o.slice().sort().join() === b.slice().sort().join())) opts.push(b); } if (opts.length < 3) continue; seen.add(key); const ok = r.int(0, 2), l = opts.slice(1); l.splice(ok, 0, a); Q.push({ fin, name: nameOf(fin), l, ok }); }
  Q.forEach((q, i) => { const t = i * RQ; sfx(t + .1, 'pour'); for (let k = 0; k < 3; k++) sfx(t + 1.6 + k, 'tick'); sfx(t + 4.6, 'reveal'); for (let k = 0; k < 12; k++) sfx(t + 4.8 + k * .12, 'squish', { amt: .8 }); });
  return { frames: Math.round((RQ * 4 + 1.2) * FPS), fps: FPS, kind: 'colormix', title: r.pick(['Which Colors Make {c}? 4 Levels', 'What Makes {c}? Color Mixing Test', 'How Do You Mix {c}? Guess Fast']).replace('{c}', Q[0].name[0] + Q[0].name.slice(1).toLowerCase()), description: 'Which colors make this one? 4 levels, each one harder. Comment your score!' };
}
let BK = 0;
function blob(x, y, r, c, f, s) { sph('bl' + s, x, y, Math.max(1, r), c, 0, 1 + .05 * Math.sin(f * .14 + s), 1 - .05 * Math.sin(f * .14 + s)); }
function frameReverse(f) {
  const i = Math.min(3, Math.floor(f / FPS / RQ)), t = f / FPS - i * RQ, q = Q[i]; bgw(f); text('WHICH COLORS', W / 2, 165, 92, '#fff', { stroke: 16, maxw: 900 }); text('MAKE THIS?', W / 2, 270, 92, '#FFE36B', { stroke: 16 });
  const open = t > 4.6, k = ease((t - 4.7) / 1.1), cols = q.l[q.ok].map(n => PAL[n]); if (!open || k >= 1) blob(W / 2, 580, 215 * (i || t > .3 ? back(t / .35) : 1), q.fin, f, i); else cols.forEach((c, j) => { const a = j / cols.length * 6.2832 + k * 5, d = 190 * (1 - k); blob(W / 2 + d * Math.cos(a), 560 + d * Math.sin(a), 120 + 90 * k, c.map((v, z) => v * (1 - k) + q.fin[z] * k), f, j); });
  if (t > 1.5 && t < 4.6) { const n = 3 - Math.floor(t - 1.6), z = 1 + .25 * (1 - ease(((t - 1.6) % 1) / .3)); text(String(clamp(n, 1, 3)), W / 2, 565, 190 * z, '#fff', { stroke: 22 }); } if (open) text(q.name + '!', W / 2, 845, 90, '#fff', { stroke: 16, maxw: 900 });
  q.l.forEach((o, j) => { const y = 1030 + j * 235, good = open && j === q.ok, bad = open && j !== q.ok, s = good ? 1.05 : 1; const cd = ST.use('card' + j, () => { const m = ST.mat('candy', '#fff'); ST.rbox(9, 1.96, .8, .3, m); return { m }; }); cd.data.m.color.set(good ? '#17D17A' : bad ? '#b9bccb' : '#ffffff'); ST.at(cd, W / 2, y, bad ? -.9 : -.5, 0, s, s, 1); X.save(); X.globalAlpha = bad ? .35 : 1; X.translate(W / 2, y); X.scale(s, s); text('ABC'[j], -370, 2, 90, good ? '#fff' : '#23223A'); const n = o.length, w = n === 3 ? 215 : 270; o.forEach((c, z) => { const x = 60 + (z - (n - 1) / 2) * w; sph('o' + j + z, W / 2 + x * s, y, 70 * s, bad ? PAL[c].map(v => v * .5 + .33) : PAL[c], bad ? -.2 : .3); if (z < n - 1) text('+', x + w / 2, 0, 84, good ? '#fff' : '#23223A'); }); X.restore(); });
  text(`LEVEL ${i + 1}/4`, W / 2, 1745, 54, '#fff', { stroke: 11 }); if (t > RQ && i === 3) text('Comment your score!', W / 2, 1830, 60, '#FFE36B', { stroke: 12 });
}
const S0 = i => SQ.slice(0, i).reduce((a, b) => a + b + 1.5, 0);
function setupShade(D) {
  const r = RNG(D.seed); Q = SQ.map((d, i) => { const n = [3, 4, 5, 6, 7, 8][i], h = r.int(0, 359), s = r.range(55, 88), l = r.range(42, 62), dl = [19, 14, 10.5, 8, 6, 4.8][i] * (r() < .5 ? -1 : 1); return { n, a: `hsl(${h},${s}%,${l}%)`, b: `hsl(${h},${s}%,${l + dl}%)`, x: r.int(0, n - 1), y: r.int(0, n - 1), sh: r.pick(['sq', 'ci']) }; });
  Q.forEach((q, i) => { const t = S0(i); sfx(t + .05, 'pour'); for (let k = 0; k < SQ[i]; k++) sfx(t + k + .3, 'tick'); sfx(t + SQ[i], 'reveal'); });
  return { frames: Math.round((S0(6) + 1.6) * FPS), fps: FPS, kind: 'colormix', title: r.pick(['Find the Different Color: 6 Levels', 'Only 2% Can See Level 6: Color Test', 'How Good Are Your Eyes? Color Test', 'Spot the Odd Shade Before Time Runs Out']).replace('Only 2% Can See', 'Can You See'), description: 'One tile has a different shade. 6 levels, each one harder. How far did you get?' };
}
function frameShade(f) {
  const T = f / FPS; let i = 0; while (i < 5 && T >= S0(i + 1)) i++; const t = T - S0(i), q = Q[i], c = 920 / q.n, open = t > SQ[i]; bgw(f); text('FIND THE', W / 2, 165, 92, '#fff', { stroke: 16 }); text('DIFFERENT COLOR', W / 2, 272, 88, '#FFE36B', { stroke: 16, maxw: 900 });
  if (T > S0(6)) { text('What level', W / 2, 820, 130, '#fff', { stroke: 20 }); text('did you reach?', W / 2, 970, 120, '#FFE36B', { stroke: 20, maxw: 980 }); return; }
  ST.at(ST.use('tray', () => { const b = ST.rbox(9.7, 9.7, .8, .3, ST.mat('candy', '#fff')); b.position.z = -.6; }), W / 2, 900); const gq = ST.use('gr' + q.sh, () => { let ge; if (q.sh === 'ci') { ge = new T3.SphereGeometry(.5, 40, 28); ge.scale(1, 1, .6); } else { const b = ST.rbox(1, 1, .5, .13, ST.mat('', '#fff')); ST.S.remove(b); ge = b.geometry; } const m = new T3.MeshLambertMaterial({ color: '#fff' }); return { q: ST.inst(ge, m, 64) }; }).data.q; gq.receiveShadow = false; for (let i = 0; i < 64; i++) ST.put(gq, i, 540, 960, -9, .0001); for (let y = 0; y < q.n; y++) for (let x = 0; x < q.n; x++) { const o = x === q.x && y === q.y, s = f < 1 ? 1 : i ? back((t - (x + y) * .018) / .25) : 1, z = (c - 12) * s * (open && o ? 1.12 + .06 * Math.sin(f * .5) : open ? .82 : 1), cx = 80 + (x + .5) * c, cy = 440 + (y + .5) * c; ST.put(gq, y * q.n + x, cx, cy, open && o ? .35 : .05, Math.max(.001, z / U)); ST.tint(gq, y * q.n + x, o ? q.b : q.a); if (open && o) { X.strokeStyle = '#FF2D45'; X.lineWidth = 12; circle(cx, cy, z * .78); X.stroke(); } }
  const p = clamp(1 - t / SQ[i]); X.fillStyle = 'rgba(0,0,0,.3)'; rrect(60, 1430, 960, 54, 27); X.fill(); X.fillStyle = p > .5 ? '#17D17A' : p > .25 ? '#FFC300' : '#FF3B30'; rrect(60, 1430, Math.max(54, 960 * p), 54, 27); X.fill(); text(`LEVEL ${i + 1}/6`, W / 2, 1590, 90, '#fff', { stroke: 16 }); if (open) text('THERE!', W / 2, 1710, 84, '#FFE36B', { stroke: 15 });
}
function setup(D) {
  WB = WBS[(D.world || 0) % 8]; VES = D.vessel || 'square'; STIR = D.stir || 0; MODE = D.mode || 'mix'; if (MODE === 'reverse') return setupReverse(D); if (MODE === 'shade') return setupShade(D);
  const o = setupMix(D); return { ...o, title: `${nm2(ROUNDS[0].names)} = ? Guess the Color` };
}
function frame(f) { ({ reverse: frameReverse, shade: frameShade }[MODE] || frameMix)(f); ST.end(); }
function sound() { const T = MODE === 'reverse' ? RQ * 4 + 1.4 : MODE === 'shade' ? S0(6) + 1.8 : RT * 3 - PRE + .2; return soundMix(T); }
