// „Čo sa stane, keď…“ 0 % vs 100 % mäkkosti (21.12.2026). Tri telesá rôznej mäkkosti padajú cez diery menšie ako ony.
// Fyzika: pružiny medzi bodmi obvodu a stredom (vlastná, bez knižníc). Mäkkosť sa doladí sama, aby príbeh vyšiel:
// tvrdé uviazne hneď, stredné prejde prvou dierou a uviazne v ďalšej, super mäkké prejde všetkým.
const LANES = [190, 540, 890], LW = 330, PR = 11, NP = 30, SLOW = 2.4, SUB = 12;
let S, V, REC = [], RES = [], WALLS = [], T_END = 0;

function buildWalls(fun) {
  const w = [];
  const seg = (a, b) => w.push([a[0], a[1], b[0], b[1]]);
  for (const cx of LANES) {
    const l = cx - LW / 2, r = cx + LW / 2; let ytop = 300;
    for (const [a0, a1, hole] of fun) {
      seg([l, ytop], [l, a0]); seg([r, ytop], [r, a0]);
      seg([l, a0], [cx - hole / 2 - 8, a1]); seg([r, a0], [cx + hole / 2 + 8, a1]);
      seg([cx - hole / 2 - 8, a1], [cx - hole / 2 - 8, a1 + 30]); seg([cx + hole / 2 + 8, a1], [cx + hole / 2 + 8, a1 + 30]);
      ytop = a1 + 60;
    }
    seg([l, ytop], [l, S.floor]); seg([r, ytop], [r, S.floor]);
  }
  seg([30, S.floor], [1050, S.floor]);
  return w;
}
function shapePts(shape, cx, cy, R) {
  const p = [];
  for (let j = 0; j < NP; j++) {
    const a = 2 * Math.PI * j / NP - Math.PI / 2; let r = R - PR;
    if (shape === 'cube') { const c = Math.cos(a), s = Math.sin(a); r = (R - PR) * .88 / Math.max(Math.abs(c), Math.abs(s)); }
    if (shape === 'star') r = (R - PR) * (j % 2 ? .62 : 1.08);
    p.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]);
  }
  return p;
}
// jedno teleso v jednej dráhe; k = tuhosť (null = úplne tvrdé)
function makeBody(lane, k, shape) {
  const cx = LANES[lane], cy = 470;
  if (k === null) return { rigid: true, p: [[cx, cy]], v: [[0, 0]], m: [8], r: [S.R], sp: [] };
  const pts = shapePts(shape, cx, cy, S.R), p = [[cx, cy]].concat(pts), v = p.map(() => [0, 0]), m = [1].concat(pts.map(() => .25)), r = [10].concat(pts.map(() => PR)), sp = [];
  const d = (a, b) => Math.hypot(p[a][0] - p[b][0], p[a][1] - p[b][1]);
  for (let j = 1; j <= NP; j++) {
    const j1 = 1 + (j % NP), j2 = 1 + ((j + 1) % NP);
    sp.push([j, j1, d(j, j1), 4000, 4]); sp.push([j, j2, d(j, j2), 400, 4]); sp.push([j, 0, d(j, 0), k, 3]);
  }
  const b = { rigid: false, p, v, m, r, sp }; b.A0 = area(p); return b;
}
function step(b, dt) {
  const { p, v, m, r, sp } = b, n = p.length, f = p.map((_, i) => [0, 1400 * m[i]]);
  if (!b.rigid) {   // tlak vo vnútri: mäkké teleso sa nesplošti na blinu, drží objem
    const A = area(p), pr = 70 * (b.A0 / Math.max(A, b.A0 * .2) - 1);
    for (let j = 1; j < n; j++) { const q = j === n - 1 ? 1 : j + 1, ex = p[q][0] - p[j][0], ey = p[q][1] - p[j][1];
      const fx = ey * pr * .5, fy = -ex * pr * .5; f[j][0] += fx; f[j][1] += fy; f[q][0] += fx; f[q][1] += fy; }
  }
  for (const [a, c, L, k, dmp] of sp) {
    const dx = p[c][0] - p[a][0], dy = p[c][1] - p[a][1], dl = Math.hypot(dx, dy) || 1e-6, ux = dx / dl, uy = dy / dl;
    const rv = (v[c][0] - v[a][0]) * ux + (v[c][1] - v[a][1]) * uy, F = k * (dl - L) + dmp * rv;
    f[a][0] += F * ux; f[a][1] += F * uy; f[c][0] -= F * ux; f[c][1] -= F * uy;
  }
  for (let i = 0; i < n; i++) {
    v[i][0] += f[i][0] / m[i] * dt; v[i][1] += f[i][1] / m[i] * dt;
    p[i][0] += v[i][0] * dt; p[i][1] += v[i][1] * dt;
    for (const [x1, y1, x2, y2] of WALLS) {
      const ex = x2 - x1, ey = y2 - y1, L2 = ex * ex + ey * ey, t = clamp(((p[i][0] - x1) * ex + (p[i][1] - y1) * ey) / L2);
      const qx = x1 + ex * t, qy = y1 + ey * t, dx = p[i][0] - qx, dy = p[i][1] - qy, dd = Math.hypot(dx, dy), need = r[i] + 8;
      if (dd < need && dd > 1e-6) {
        const nx = dx / dd, ny = dy / dd; p[i][0] += nx * (need - dd); p[i][1] += ny * (need - dd);
        const vn = v[i][0] * nx + v[i][1] * ny;
        if (vn < 0) { v[i][0] -= 1.1 * vn * nx; v[i][1] -= 1.1 * vn * ny; v[i][0] *= .985; v[i][1] *= .985; }
      }
    }
  }
}
function simLane(lane, k, frames, rec) {
  const b = makeBody(lane, k, S.shape), out = [];
  for (let f = 0; f < frames; f++) {
    for (let s = 0; s < SUB; s++) step(b, 1 / FPS / SLOW / SUB);
    if (rec) out.push(b.p.map(q => [q[0], q[1]]));
    else {
      out.push([Math.min(...b.p.map(q => q[1])), b.p[0][1]]);
      if (out[f][0] > S.fun[S.fun.length - 1][1] + 40) break;   // prešlo všetkým
      if (f > 90 && Math.abs(out[f][1] - out[f - 45][1]) < 2) break;   // stojí
    }
  }
  return out;
}
function stages(trk, isRec) {   // kedy teleso celé prešlo každou dierou; kedy uviazlo
  const top = f => isRec ? Math.min(...trk[f].map(q => q[1])) : trk[f][0], cen = f => isRec ? trk[f][0][1] : trk[f][1];
  const passed = S.fun.map(([a0, a1]) => { for (let f = 0; f < trk.length; f++) if (top(f) > a1 + 40) return f; return null; });
  let stuck = null;   // od tejto snímky sa stred už nepohne (a teleso nie je dole)
  const endY = cen(trk.length - 1);
  if (endY < S.fun[S.fun.length - 1][1]) { let f = trk.length - 1; while (f > 0 && Math.abs(cen(f) - endY) < 6) f--; stuck = f + 8; }
  return { passed, stuck };
}

function setup(D) {
  const rnd = RNG(D.seed || 1);
  const shape = D.shape || rnd.pick(['ball', 'ball', 'cube', 'star']);
  const nst = D.stages || (shape === 'star' ? 2 : rnd.pick([2, 2, 3]));
  const R = shape === 'star' ? 120 : 110;
  const ys = nst === 3 ? [[640, 790], [1010, 1160], [1380, 1530]] : [[700, 880], [1180, 1360]];
  const pal = [['#2F7BFF', '#B45CFF', '#FF3B5C'], ['#17D17A', '#FFC300', '#FF5CC8'], ['#00D5FF', '#FF8A00', '#B45CFF'], ['#FF3B5C', '#2F7BFF', '#17D17A']];
  const cols = D.colors || rnd.pick(pal), bg = rnd.pick([['#EEF0F7', '#CBD3E6'], ['#FFF4E6', '#F5D9B8'], ['#E9FBF1', '#BFE8D2'], ['#1B1D2A', '#0B0C12']]);
  const TF = 18 * FPS, ks = [600, 420, 300, 220, 160, 110, 80, 60, 45, 30, 22, 16, 11, 8, 6];
  // doladenie: stredné prejde len prvou dierou, super mäkké všetkými; keď to nevyjde, diery sa trochu zväčšia
  let kMid = null, kSoft = null, holes;
  for (let grow = 1; grow <= 2.3 && kSoft === null; grow += .15) {
    holes = (nst === 3 ? [90, 70, 52] : [76, 52]).map(h => Math.min(2 * R - 40, h * grow));
    S = { shape, R, fun: ys.map((y, i) => [y[0], y[1], holes[i]]), floor: 1740, cols, bg };
    WALLS = buildWalls(S.fun);
    const res = k => stages(simLane(1, k, TF, false), false);
    kMid = null; kSoft = null;
    for (const k of ks) { const r = res(k); if (r.passed[0] !== null && r.passed[nst - 1] === null) { kMid = k; break; } }
    if (kMid === null) continue;
    for (let i = ks.indexOf(kMid) + 1; i < ks.length; i++) if (res(ks[i]).passed.every(x => x !== null)) { kSoft = ks[Math.min(ks.length - 1, i + 1)]; if (!res(kSoft).passed.every(x => x !== null)) kSoft = ks[i]; break; }
  }
  if (kSoft === null) throw new Error('fyzika nevyšla (nič neprešlo dierami)');
  S.dark = bg[0] === '#1B1D2A';
  const ksAll = [null, kMid, kSoft];
  REC = ksAll.map((k, i) => simLane(i, k, TF, true));
  RES = REC.map(t => stages(t, true));
  let last = 0;
  for (const r of RES) { for (const x of r.passed) if (x !== null) last = Math.max(last, x); if (r.stuck !== null) last = Math.max(last, r.stuck); }
  T_END = Math.min(TF, last + Math.round(2.2 * FPS));
  S.labels = D.labels || ['0%', '50%', '100%'];
  const Sh = { ball: 'Ball', cube: 'Cube', star: 'Star' }[shape];
  const titles = [`What happens if a ${Sh.toLowerCase()} is 0% vs 100% soft?`, `0% vs 100% Soft ${Sh} Through Tiny Holes`, `Rigid vs Soft vs Super Soft ${Sh}`, `Can a 100% Soft ${Sh} Squeeze Through?`];
  S.title = D.title || rnd.pick(titles);
  S.top = D.top || ['WHAT HAPPENS IF', `a ${Sh.toLowerCase()} is 0% vs 100% soft?`];
  S.ratio = Math.round(2 * R / holes[holes.length - 1]);
  // zvuky: dopady, prechody, uviaznutia, mľaskanie podľa deformácie
  for (let i = 0; i < 3; i++) {
    for (let f = 0; f < REC[i].length; f++) if (REC[i][f][0][1] > S.fun[0][0] - S.R + 40) { sfx(f / FPS, 'thud', { pan: (i - 1) * .6 }); break; }
    RES[i].passed.forEach(f => f !== null && sfx(f / FPS, 'pass', { pan: (i - 1) * .6, i }));
    if (RES[i].stuck !== null) sfx(RES[i].stuck / FPS, 'stuck', { pan: (i - 1) * .6 });
  }
  for (let f = 1; f < T_END; f += 2) {
    let d = 0; for (let i = 1; i < 3; i++) d += Math.abs(area(REC[i][f]) - area(REC[i][f - 1]));
    if (d > 60) sfx(f / FPS, 'squish', { amt: Math.min(1, d / 900) });
  }
  return { frames: T_END, fps: FPS, title: S.title, kind: 'softbody', shape, stages: nst, k: ksAll, labels: S.labels,
    description: `${S.labels.join(' vs ')} softness. Holes are up to ${S.ratio}x smaller than the ${Sh.toLowerCase()}. Which one did you think would make it?`,
    tags: ['soft body', 'simulation', 'physics', 'satisfying', '0% vs 100%'] };
}
function area(pts) { let a = 0; for (let i = 1; i < pts.length; i++) { const p = pts[i], q = pts[i === pts.length - 1 ? 1 : i + 1]; a += p[0] * q[1] - q[0] * p[1]; } return Math.abs(a) / 2; }
function smooth(pts) {
  const n = pts.length; X.beginPath(); X.moveTo((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2);
  for (let j = 0; j < n; j++) { const p1 = pts[(j + 1) % n], p2 = pts[(j + 2) % n]; X.quadraticCurveTo(p1[0], p1[1], (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2); }
  X.closePath();
}
function frame(f) {
  const t = f / FPS, fi = Math.min(f, T_END - 1);
  const g = X.createLinearGradient(0, 0, 0, H); g.addColorStop(0, S.bg[0]); g.addColorStop(1, S.bg[1]); X.fillStyle = g; X.fillRect(0, 0, W, H);
  X.lineCap = 'round'; X.strokeStyle = S.dark ? '#E8EAF2' : '#262A36'; X.lineWidth = 16;
  for (const [x1, y1, x2, y2] of WALLS) { X.beginPath(); X.moveTo(x1, y1); X.lineTo(x2, y2); X.stroke(); }
  const ink = S.dark ? '#fff' : '#1A1D27';
  for (let i = 0; i < 3; i++) {
    const c = hex(S.cols[i]), P = REC[i][fi]; let pts, cen;
    if (P.length === 1) { cen = P[0]; pts = S.shape === 'ball' ? Array.from({ length: 30 }, (_, j) => [cen[0] + S.R * Math.cos(j / 30 * 6.283), cen[1] + S.R * Math.sin(j / 30 * 6.283)])
      : shapePts(S.shape, cen[0], cen[1], S.R).map(q => { const dx = q[0] - cen[0], dy = q[1] - cen[1], d = Math.hypot(dx, dy) || 1; return [q[0] + dx / d * PR, q[1] + dy / d * PR]; }); }
    else { cen = P[0]; pts = P.slice(1).map(q => { const dx = q[0] - cen[0], dy = q[1] - cen[1], d = Math.hypot(dx, dy) || 1; return [q[0] + dx / d * PR, q[1] + dy / d * PR]; }); }
    X.fillStyle = 'rgba(0,0,0,.13)'; smooth(pts.map(q => [q[0] + 6, q[1] + 8])); X.fill();
    const rg = X.createRadialGradient(cen[0] - 40, cen[1] - 50, 10, cen[0], cen[1], S.R * 1.3);
    rg.addColorStop(0, rgba(c.map(x => Math.min(1, x + .35)))); rg.addColorStop(1, rgba(c.map(x => x * .7)));
    X.fillStyle = rg; smooth(pts); X.fill();
    X.fillStyle = 'rgba(255,255,255,.5)'; X.beginPath(); X.ellipse(cen[0] - 40, cen[1] - 50, 30, 18, 0, 0, 7); X.fill();
    text(S.labels[i], cen[0], cen[1], 68, '#fff', { stroke: 8, scol: 'rgba(0,0,0,.45)' });
    text(['RIGID', 'SOFT', 'SUPER SOFT'][i], LANES[i], 360, 40, S.cols[i]);
    S.fun.forEach(([a0, a1], si) => { const tp = RES[i].passed[si]; if (tp !== null && f >= tp && !(RES[i].stuck !== null && f >= RES[i].stuck)) { const k = ease((f - tp) / 9); text('PASSED!', LANES[i], a1 + 110, 40, `rgba(26,178,77,${k})`, { stroke: 6, scol: `rgba(255,255,255,${k})` }); } });
    if (RES[i].stuck !== null && f >= RES[i].stuck) { const k = ease((f - RES[i].stuck) / 9); text('STUCK!', cen[0], cen[1] - S.R - 50, 52, `rgba(230,38,51,${k})`, { stroke: 7, scol: `rgba(255,255,255,${k})` }); }
  }
  text(S.top[0], W / 2, 120, 84, '#fff', { stroke: 14, scol: '#191B26', maxw: 1000 });
  text(S.top[1], W / 2, 225, 62, '#FF6B00', { stroke: 10, scol: '#191B26', maxw: 1000 });
  text(`Holes up to ${S.ratio}x smaller than the ${S.shape}`, W / 2, 1830, 46, ink, { weight: 700, maxw: 1000 });
}
function sound() {
  return renderSound(T_END / FPS + .3, { bpm: 104, key: 60, prog: [[0, 4, 7], [5, 9, 12], [7, 11, 14], [0, 4, 7]] }, (ac, d, t, kind, o) => {
    if (kind === 'thud') osc(ac, d, t, 120, 'sine', .9, .35, .002, o.pan, 50);
    if (kind === 'pass') { osc(ac, d, t, 520 - o.i * 60, 'sine', .55, .3, .003, o.pan); osc(ac, d, t + .08, 1040, 'sine', .3, .4, .003, o.pan); }
    if (kind === 'stuck') { osc(ac, d, t, 140, 'square', .25, .4, .003, o.pan); osc(ac, d, t + .15, 110, 'square', .22, .5, .003, o.pan); }
    if (kind === 'squish') { nz(ac, d, t, .12, .5 * o.amt + .1, 'lowpass', 900, 4, .01, 0, 250); osc(ac, d, t, 260, 'sine', .25 * o.amt, .12, .01, 0, 90); }
  }, .4);
}
