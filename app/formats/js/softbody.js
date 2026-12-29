// Squish Meter v2 (28.12.2026, Oliver: „furt to je jedno video“). Osem rôznych skúšok mäkkosti, 12 tvarov s tvárou, 8 svetov.
// Fyzika: polohová (PBD) s porovnaním tvaru: mäkkosť 0 = úplne tvrdé, 1 = rôsol. Celý priebeh sa spočíta v setup(), frame(i) len kreslí.
const LX = [190, 540, 890], LW = 330, FLOOR = 1640, G = 1900;
let RND = [], S, BD = [], OB = [], REC = [], CAM = [], EV = [], T_END = 0;

// ---------- tvary: polomer podľa uhla (0 = hore, v smere hodín) ----------
const SH = {
  ball: { n: 'Ball', f: () => 1 },
  cube: { n: 'Cube', f: a => .86 / Math.max(Math.abs(Math.cos(a)), Math.abs(Math.sin(a))) ** .92 },
  star: { n: 'Star', f: a => .8 + .3 * Math.cos(5 * a) },
  heart: { n: 'Heart', f: a => { const u = Math.min(a, 2 * Math.PI - a) / Math.PI; return u < .2 ? .62 + 1.9 * u : u < .5 ? 1 : 1 + .28 * Math.sin((u - .5) * Math.PI) ** 3 - .12 * Math.sin((u - .5) * 2 * Math.PI); } },
  bear: { n: 'Gummy Bear', f: a => .92 + .27 * (bump(a, .72, .3) + bump(a, -.72, .3)) },
  cat: { n: 'Cat', f: a => .88 + .42 * (tri(a, .62, .34) + tri(a, -.62, .34)) },
  ghost: { n: 'Ghost', f: a => { const u = Math.min(a, 2 * Math.PI - a); return u < 1.9 ? .95 : 1.0 + .13 * Math.cos(9 * (u - Math.PI)); } },
  flower: { n: 'Flower', f: a => .86 + .17 * Math.cos(6 * a) },
  duck: { n: 'Duck', f: a => .9 + .4 * tri(a, 1.62, .3) + .16 * bump(a, 0, .16) },
  pumpkin: { n: 'Pumpkin', f: a => .92 + .06 * Math.abs(Math.cos(4 * a)) + .26 * bump(a, 0, .15) },
  egg: { n: 'Egg', f: a => .93 + .1 * Math.cos(a) * (Math.cos(a) > 0 ? 1.8 : -.2) },
  melon: { n: 'Watermelon', f: () => 1 },
};
function wrapA(a) { while (a > Math.PI) a -= 2 * Math.PI; while (a < -Math.PI) a += 2 * Math.PI; return a; }
function bump(a, c, w) { const d = wrapA(a - c) / w; return Math.exp(-d * d); }
function tri(a, c, w) { return Math.max(0, 1 - Math.abs(wrapA(a - c)) / w); }

const WORLDS = [
  { n: 'candy', bg: ['#FFD6EC', '#FF9CCB'], ob: '#7A1F5C', hi: '#C04A92', ink: '#5A1042', pat: 'dots' },
  { n: 'ocean', bg: ['#BDF0FF', '#3CA9E8'], ob: '#0B3A66', hi: '#2B6FA8', ink: '#06294A', pat: 'bubbles' },
  { n: 'neon', bg: ['#1C1038', '#070312'], ob: '#5B3BFF', hi: '#A894FF', ink: '#FFFFFF', pat: 'grid', dark: 1 },
  { n: 'desert', bg: ['#FFE7B0', '#FF9E57'], ob: '#7A3712', hi: '#B8622D', ink: '#5A2408', pat: 'sun' },
  { n: 'lab', bg: ['#F4F7FB', '#C9D5E6'], ob: '#2A3345', hi: '#5B6B88', ink: '#1A2233', pat: 'grid' },
  { n: 'forest', bg: ['#DDF7C4', '#6CC36B'], ob: '#1E4D2B', hi: '#3F8751', ink: '#123A1E', pat: 'dots' },
  { n: 'space', bg: ['#141B3C', '#04060F'], ob: '#8893B8', hi: '#C9D2F0', ink: '#FFFFFF', pat: 'stars', dark: 1 },
  { n: 'lava', bg: ['#3A0D0D', '#120203'], ob: '#FF6A1F', hi: '#FFC06B', ink: '#FFFFFF', pat: 'bubbles', dark: 1 },
];
const COLS = [['#2F7BFF', '#FFB800', '#FF3B6B'], ['#17C96B', '#FF7A1A', '#A44BFF'], ['#00BFEF', '#FF4FA3', '#FFC400'], ['#FF4136', '#2FC4B2', '#7B5CFF'], ['#8B5CFF', '#22C55E', '#FF8A00']];
const FIVE = ['#2F7BFF', '#19C37D', '#FFB800', '#FF7A1A', '#FF3B6B'];

// ---------- telesá ----------
function body(x, y, R, soft, shape, col, n = 34) {
  const q = []; for (let i = 0; i < n; i++) { const a = 2 * Math.PI * i / n, r = R * SH[shape].f(a); q.push([r * Math.sin(a), -r * Math.cos(a)]); }
  let cx = 0, cy = 0; for (const p of q) { cx += p[0] / n; cy += p[1] / n; }
  for (const p of q) { p[0] -= cx; p[1] -= cy; }
  const L = q.map((p, i) => Math.hypot(p[0] - q[(i + 1) % n][0], p[1] - q[(i + 1) % n][1]));
  const b = { q, L, p: q.map(p => [p[0] + x, p[1] + y]), v: q.map(() => [0, 0]), R, soft, shape, col, on: true, ang: 0, done: null };
  b.A = parea(b.p); b.cm = [x, y];
  // sila návratu do tvaru: tvrdé 1, rôsol takmer nič
  setSoft(b, soft);
  return b;
}
function setSoft(b, soft) { b.soft = soft; b.k = soft <= 0 ? 1 : .11 * Math.pow(.012, soft); b.kl = soft <= 0 ? 1 : .55 - .47 * soft; b.ka = soft <= 0 ? 1 : .35; }
function grow(b, k) { if (!b.q0) { b.q0 = b.q; b.L0 = b.L; b.A0 = b.A; b.R0 = b.R; } b.q = b.q0.map(p => [p[0] * k, p[1] * k]); b.L = b.L0.map(l => l * k); b.A = b.A0 * k * k; b.R = b.R0 * k; }
function parea(p) { let a = 0; for (let i = 0; i < p.length; i++) { const u = p[i], w = p[(i + 1) % p.length]; a += u[0] * w[1] - w[0] * u[1]; } return a / 2; }
function match(b, k) {
  const n = b.p.length; let cx = 0, cy = 0; for (const p of b.p) { cx += p[0]; cy += p[1]; } cx /= n; cy /= n;
  let c = 0, s = 0; for (let i = 0; i < n; i++) { const x = b.p[i][0] - cx, y = b.p[i][1] - cy; c += b.q[i][0] * x + b.q[i][1] * y; s += b.q[i][0] * y - b.q[i][1] * x; }
  const a = Math.atan2(s, c), ca = Math.cos(a), sa = Math.sin(a); b.ang = a; b.cm = [cx, cy];
  for (let i = 0; i < n; i++) { const gx = cx + ca * b.q[i][0] - sa * b.q[i][1], gy = cy + sa * b.q[i][0] + ca * b.q[i][1]; b.p[i][0] += (gx - b.p[i][0]) * k; b.p[i][1] += (gy - b.p[i][1]) * k; }
}
function inner(b) {
  if (b.soft <= 0) return match(b, 1);
  const n = b.p.length;
  for (let i = 0; i < n; i++) { const u = b.p[i], w = b.p[(i + 1) % n], dx = w[0] - u[0], dy = w[1] - u[1], d = Math.hypot(dx, dy) || 1e-6, e = (d - b.L[i]) / d * .5 * b.kl; u[0] += dx * e; u[1] += dy * e; w[0] -= dx * e; w[1] -= dy * e; }
  let per = 0; for (let i = 0; i < n; i++) { const u = b.p[i], w = b.p[(i + 1) % n]; per += Math.hypot(w[0] - u[0], w[1] - u[1]); }
  const push = clamp((b.A - parea(b.p)) / per * b.ka, -4, 4);   // objem ostáva, nesplošti sa na nič
  const nx = [], ny = []; for (let i = 0; i < n; i++) { const u = b.p[(i + n - 1) % n], w = b.p[(i + 1) % n], dx = w[0] - u[0], dy = w[1] - u[1], d = Math.hypot(dx, dy) || 1; nx.push(dy / d); ny.push(-dx / d); }
  for (let i = 0; i < n; i++) { b.p[i][0] += nx[i] * push; b.p[i][1] += ny[i] * push; }
  match(b, b.k);
}
// ---------- prekážky: úsečka s hrúbkou {a,b,r,vel(x,y)} alebo kruh ----------
function seg(x1, y1, x2, y2, r = 9, o = {}) { return { x1, y1, x2, y2, r, ...o }; }
function collide(b, obs) {
  const mu = b.soft <= 0 ? .25 : .08 + .1 * (1 - b.soft);
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const p of b.p) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
  for (const o of obs) {
    if (Math.max(o.x1, o.x2) + o.r < x0 || Math.min(o.x1, o.x2) - o.r > x1 || Math.max(o.y1, o.y2) + o.r < y0 || Math.min(o.y1, o.y2) - o.r > y1) continue;
    const ex = o.x2 - o.x1, ey = o.y2 - o.y1, L2 = ex * ex + ey * ey;
    for (let i = 0; i < b.p.length; i++) {
      const p = b.p[i], t = L2 ? clamp(((p[0] - o.x1) * ex + (p[1] - o.y1) * ey) / L2) : 0, qx = o.x1 + ex * t, qy = o.y1 + ey * t, dx = p[0] - qx, dy = p[1] - qy, d = Math.hypot(dx, dy);
      if (d >= o.r || d < 1e-6) continue;
      const nx = dx / d, ny = dy / d; p[0] = qx + nx * o.r; p[1] = qy + ny * o.r; b.hit = true;
      const sv = o.vel ? o.vel(qx, qy) : null, wx = sv ? sv[0] : 0, wy = sv ? sv[1] : 0, mx = p[0] - b.o[i][0] - wx, my = p[1] - b.o[i][1] - wy, tt = mx * -ny + my * nx;
      p[0] -= -ny * tt * mu; p[1] -= nx * tt * mu;
    }
  }
}
function bodies(a, b) {   // vzájomné vytláčanie: bod jedného v druhom
  if (Math.hypot(a.cm[0] - b.cm[0], a.cm[1] - b.cm[1]) > (a.R + b.R) * 1.9) return;
  for (const [u, w] of [[a, b], [b, a]]) for (const p of u.p) {
    const P = w.p, n = P.length; let ins = false; for (let i = 0, j = n - 1; i < n; j = i++) if ((P[i][1] > p[1]) !== (P[j][1] > p[1]) && p[0] < (P[j][0] - P[i][0]) * (p[1] - P[i][1]) / (P[j][1] - P[i][1]) + P[i][0]) ins = !ins;
    if (!ins) continue;
    let bd = 1e9, bi = 0, bt = 0; for (let i = 0; i < n; i++) { const q1 = P[i], q2 = P[(i + 1) % n], ex = q2[0] - q1[0], ey = q2[1] - q1[1], t = clamp(((p[0] - q1[0]) * ex + (p[1] - q1[1]) * ey) / (ex * ex + ey * ey || 1)), d = Math.hypot(q1[0] + ex * t - p[0], q1[1] + ey * t - p[1]); if (d < bd) { bd = d; bi = i; bt = t; } }
    const q1 = P[bi], q2 = P[(bi + 1) % n], cx = q1[0] + (q2[0] - q1[0]) * bt - p[0], cy = q1[1] + (q2[1] - q1[1]) * bt - p[1];
    p[0] += cx * .5; p[1] += cy * .5; q1[0] -= cx * .5 * (1 - bt); q1[1] -= cy * .5 * (1 - bt); q2[0] -= cx * .5 * bt; q2[1] -= cy * .5 * bt;
  }
}
function sim(frames, o) {
  const sub = o.sub || 10, dt = 1 / FPS / sub, prev = BD.map(() => null); REC = []; let last = 0;
  for (let f = 0; f < frames; f++) {
    if (o.before) o.before(f);
    for (const b of BD) { b.hit = false; b.vy0 = b.v.reduce((s, v) => s + v[1], 0) / b.v.length; }
    for (let s = 0; s < sub; s++) {
      const t = (f + s / sub) / FPS, obs = o.obs(t, dt);
      const live = BD.filter(b => b.on);
      for (const b of live) { b.o = b.p.map(p => [p[0], p[1]]); for (let i = 0; i < b.p.length; i++) { b.v[i][1] += G * (o.g || 1) * dt; b.p[i][0] += b.v[i][0] * dt; b.p[i][1] += b.v[i][1] * dt; } }
      for (let it = 0; it < (o.iter || 3); it++) {
        if (o.pair) for (let i = 0; i < live.length; i++) for (let j = i + 1; j < live.length; j++) bodies(live[i], live[j]);
        for (const b of live) { inner(b); collide(b, obs); }
      }
      for (const b of live) for (let i = 0; i < b.p.length; i++) { let vx = (b.p[i][0] - b.o[i][0]) / dt, vy = (b.p[i][1] - b.o[i][1]) / dt; const sp = Math.hypot(vx, vy), mx = o.vmax || 2600; if (sp > mx) { vx *= mx / sp; vy *= mx / sp; } b.v[i][0] = vx * .9994; b.v[i][1] = vy * .9994; }
      if (o.each) o.each(t, dt);
    }
    BD.forEach((b, i) => { if (!b.on) return; const vy = b.v.reduce((s, v) => s + v[1], 0) / b.v.length, pan = clamp((b.cm[0] - 540) / 540, -1, 1) * .7;
      if (b.hit && b.vy0 - vy > 380 && f - (b.lt || -99) > 5) { b.lt = f; sfx(f / FPS, b.soft <= 0 ? 'clank' : 'squish', { amt: clamp((b.vy0 - vy) / 1800, .25, 1), pan, R: b.R }); } });
    REC.push(BD.map(b => b.on ? { p: b.p.map(p => [Math.round(p[0] * 10) / 10, Math.round(p[1] * 10) / 10]), a: b.ang, c: [b.cm[0], b.cm[1]] } : null));
    if (o.after && o.after(f)) last = last || f;
    if (last && f > last + (o.tail || 60)) break;
  }
  T_END = REC.length;
}
const low = b => Math.min(...b.p.map(p => p[1])), high = b => Math.max(...b.p.map(p => p[1]));
const ev = (f, kind, o = {}) => { EV.push({ f, kind, ...o }); };

// ---------- skúšky ----------
const LAB3 = ['0%', '50%', '100%'], SOFT3 = [0, .55, 1];
function lanes3(R, y = 400) { BD = LX.map((x, i) => body(x, y, R, SOFT3[i], S.shape, S.cols[i])); BD.forEach((b, i) => b.lab = LAB3[i]); }
const walls = (y0 = 300, y1 = FLOOR) => { const w = [seg(20, y1 + 9, 1060, y1 + 9)]; for (const x of [LX[0] - LW / 2 - 10, (LX[0] + LX[1]) / 2, (LX[1] + LX[2]) / 2, LX[2] + LW / 2 + 10]) w.push(seg(x, y0, x, y1)); return w; };
function endLane(yOut) {   // spoločné vyhodnotenie: kto prešiel, kto uviazol
  return f => { BD.forEach((b, i) => { if (b.done === null && low(b) > yOut) { b.done = f; if (b.st !== undefined) { EV = EV.filter(e => !(e.kind === 'stuck' && e.i === i)); b.st = undefined; } ev(f, 'pass', { i }); sfx(f / FPS, 'win', { i, pan: (i - 1) * .6 }); }
      b.tr = b.tr || []; b.tr.push(b.cm[1]); });
    const idle = b => b.tr.length > 80 && Math.abs(b.tr[f] - b.tr[f - 70]) < 7;
    BD.forEach((b, i) => { if (b.done === null && b.st === undefined && f > 90 && idle(b)) { b.st = f; ev(f, 'stuck', { i }); sfx(f / FPS, 'stuck', { pan: (i - 1) * .6 }); } });
    return BD.every(b => b.done !== null || b.st !== undefined); };
}
// prekážka sa zľahka uvoľňuje, kým rôsol neprejde: aspoň jeden výsledok je vždy „MADE IT“
function retry(n, go, ok = () => BD[2].done !== null) { const base = SFX.length; for (let k = 0; k < n; k++) { SFX.length = base; EV = []; CAM = []; go(k); if (ok()) return; } }
const TESTS = {
  funnel(r) {
    const n = r.pick([2, 3]), R = 100, h0 = r.pick([[92, 58, 44], [80, 56, 40], [104, 72, 46]]), y0 = 640, gap = n === 3 ? 330 : 470;
    retry(8, k => { const st = [], h = h0.map(v => v + k * 11); for (const x of LX) for (let i = 0; i < n; i++) { const y = y0 + i * gap, hh = h[i + (3 - n) * (i ? 1 : 0)]; for (const s of [-1, 1]) st.push(seg(x + s * LW / 2, y, x + s * (hh / 2 + 9), y + 150), seg(x + s * (hh / 2 + 9), y + 150, x + s * (hh / 2 + 9), y + 180)); }
    lanes3(R); OB = walls().concat(st);
    sim(20 * FPS, { g: 1.5, obs: () => OB, after: endLane(y0 + (n - 1) * gap + 175) }); });
    return { top: ['TINY HOLES vs', '0% to 100% SOFT'], title: `Can a 100% Soft ${S.N} Fit Through Tiny Holes?`, q: 'Which one makes it?' };
  },
  gears(r) {
    const R = 98, pairs = r.pick([[900, 1290], [1000], [860, 1240]]), w0 = r.range(1.5, 2.2), teeth = r.pick([7, 8, 9]);
    lanes3(R); const st = walls(); S.gears = [];
    for (const x of LX) pairs.forEach((y, k) => { for (const s of [-1, 1]) S.gears.push({ x: x + s * 128, y, hub: 62, tip: 98, teeth, w: -s * w0 * (k % 2 ? 1.25 : 1), ph: s > 0 ? Math.PI / teeth : 0 }); });
    sim(20 * FPS, { obs: t => { const o = st.slice(); for (const g of S.gears) { const vel = (x, y) => [-(y - g.y) * g.w / 300, (x - g.x) * g.w / 300]; o.push({ x1: g.x, y1: g.y, x2: g.x, y2: g.y, r: g.hub, vel }); for (let k = 0; k < g.teeth; k++) { const a = g.ph + g.w * t + k * 2 * Math.PI / g.teeth; o.push(seg(g.x + 50 * Math.cos(a), g.y + 50 * Math.sin(a), g.x + (g.tip - 13) * Math.cos(a), g.y + (g.tip - 13) * Math.sin(a), 13, { vel })); } } return o; }, after: endLane(pairs[pairs.length - 1] + 90) });
    OB = st; S.draw = 'gears'; return { top: ['GRINDER vs', 'SOFTNESS TEST'], title: `Gears vs 100% Soft ${S.N}: Who Survives?`, q: 'Who gets through the gears?' };
  },
  pegs(r) {
    const R = 92, rows = r.int(4, 6), rad0 = r.pick([20, 24, 27]); const dy = 860 / rows; retry(8, k => { lanes3(R); const st = walls(), rad = Math.max(8, rad0 - k * 2.4);
    S.pegs = []; for (const x of LX) for (let i = 0; i < rows; i++) { const y = 690 + i * dy; for (const c of i % 2 ? [-83, 83] : [-150, 0, 150]) S.pegs.push([x + c, y, rad]); }
    OB = st; const pg = S.pegs.map(p => ({ x1: p[0], y1: p[1], x2: p[0], y2: p[1], r: p[2] }));
    sim(20 * FPS, { g: 1.4, obs: () => st.concat(pg), after: endLane(690 + (rows - 1) * dy + 24) }); });
    return { top: ['PEG WALL vs', '0% to 100% SOFT'], title: `Soft ${S.N} vs Peg Wall: 0%, 50% or 100%?`, q: 'Which one reaches the bottom?' };
  },
  spinner(r) {
    const R = 84, ys = r.pick([[820, 1270], [780, 1090, 1400], [1000]]), arms = r.pick([2, 3, 4]), w0 = r.range(3.2, 5.2); lanes3(R); const st = walls(); S.spin = [];
    for (const x of LX) ys.forEach((y, k) => S.spin.push({ x, y, len: 112, arms, w: (k % 2 ? -1 : 1) * w0 }));
    sim(18 * FPS, { obs: t => { const o = st.slice(); for (const g of S.spin) { const vel = (x, y) => [-(y - g.y) * g.w / 300, (x - g.x) * g.w / 300]; for (let k = 0; k < g.arms; k++) { const a = g.w * t + k * 2 * Math.PI / g.arms; o.push(seg(g.x, g.y, g.x + g.len * Math.cos(a), g.y + g.len * Math.sin(a), 13, { vel })); } } return o; }, after: endLane(ys[ys.length - 1] + 120) });
    OB = st; return { top: ['SPINNING BLADES', 'vs SOFT BODIES'], title: `Spinning Blades vs Soft ${S.N}: 0% vs 100%`, q: 'Who gets past the blades?' };
  },
  crusher(r) {
    const R = 118, y = FLOOR - R - 4; lanes3(R, y - 40); OB = walls(); const lv = r.pick([[.72, .45, .2], [.6, .3, .14], [.8, .55, .32, .15]]);
    S.pist = [[], [], []]; const cyc = 105, hit = [0, 0, 0], pos = [560, 560, 560], pr = [560, 560, 560];
    const target = f => { const c = Math.floor(f / cyc), u = (f % cyc) / cyc; if (c >= lv.length) return 560; const lowY = FLOOR - 2 * R * lv[c]; return 560 + (lowY - 560) * (u < .38 ? ease(u / .38) : u < .62 ? 1 : 1 - ease((u - .62) / .3)); };
    sim(cyc * lv.length + 70, { obs: (t, dt) => { const f = t * FPS, want = target(f); const o = OB.slice(); BD.forEach((b, i) => { pr[i] = pos[i]; pos[i] = b.soft <= 0 ? Math.min(want, FLOOR - 2 * R * .97) : want; const v = pos[i] - pr[i]; for (let k = 0; k < 5; k++) o.push(seg(LX[i] - 143, pos[i] - 40 - k * 62, LX[i] + 143, pos[i] - 40 - k * 62, 40, { vel: () => [0, v] })); if (b.soft <= 0 && want > pos[i] + 2) hit[i] = 1; }); return o; },
      after: f => { pos.forEach((p, i) => S.pist[i].push(p)); if (f % cyc === Math.round(cyc * .3) && f < cyc * lv.length) { sfx(f / FPS, 'press'); ev(f, 'press', { lv: lv[Math.floor(f / cyc)] }); } if (hit[0] && f % cyc === Math.round(cyc * .34)) ev(f, 'spark', { i: 0 }); return f >= cyc * lv.length + 5; }, sub: 14 });
    S.lv = lv; S.cyc = cyc; return { top: ['GIANT PRESS vs', '0% to 100% SOFT'], title: `Giant Press vs Soft ${S.N}: Does It Pop Back?`, q: 'Which one pops back?' };
  },
  drop(r) {
    const R = 100, hs = r.pick([['1 METER', '10 METERS', '1 KILOMETER'], ['CHAIR', 'HOUSE', 'SPACE'], ['TABLE', 'TREE', 'AIRPLANE']]), vs = [900, 2100, 4200], cyc = 135, up = 60; lanes3(R, 700); OB = walls(-9000);
    sim(cyc * 3 + 20, { obs: () => OB, sub: 24, vmax: 4600, before: f => { if (f % cyc === 0 && f < cyc * 3) { const k = f / cyc; BD.forEach((b, i) => { const nb = body(LX[i], [900, 420, -900][k], R, b.soft, S.shape, b.col); b.p = nb.p; b.v = nb.v.map(() => [0, k === 0 ? 0 : vs[k] * .55]); b.ang = 0; }); sfx(f / FPS, 'whistle', { k }); ev(f, 'round', { k, s: hs[k] }); } },
      after: f => f >= cyc * 3 - 1 });
    S.hs = hs; S.cyc = cyc; return { top: ['DROP TEST', '0% vs 100% SOFT'], title: `Dropping a Soft ${S.N} From ${{ '1 KILOMETER': '1 Kilometer', SPACE: 'Space', AIRPLANE: 'an Airplane' }[hs[2]]}`, q: 'Wait for the last drop' };
  },
  race(r, ch) {
    const R = 60, sf = [0, .25, .5, .75, 1], ord = [0, 1, 2, 3, 4].sort(() => r() - .5); let go = 0; retry(18, () => { go++; let y = 760; const st = [], secs = []; S.pegs = []; S.spin = [];
    BD = ord.map((k, i) => { const sh = ch ? ch[i] : S.shape, b = body(190 + i * 175, ch ? 560 : 480, R, ch ? .6 : sf[k], sh, FIVE[k], 26); b.lab = ch ? SH[sh].n.toUpperCase() : sf[k] * 100 + '%'; return b; }); S.ceil = ch ? [] : null; let cy = 330; const cv = ch ? r.range(5.6, 8.6) : 0;
    st.push(seg(20, 200, 20, 9000), seg(1060, 200, 1060, 9000));
    const kinds = ['ramp', 'pegs', 'spin', 'bowl', 'ramp', 'pegs', 'spin'].sort(() => r() - .5).slice(0, 5);
    for (const k of kinds) { secs.push(k);
      if (k === 'ramp') { const d = r() < .5 ? 1 : -1; for (let i = 0; i < 3; i++) { const s = (i % 2 ? -1 : 1) * d; st.push(s > 0 ? seg(20, y, 830, y + 175, 12) : seg(1060, y, 250, y + 175, 12)); y += 330; } y += 40; }
      if (k === 'pegs') { for (let i = 0; i < 4; i++) { for (let x = i % 2 ? 120 : 225; x < 1060; x += 210) S.pegs.push([x, y, 24]); y += 185; } y += 60; }
      if (k === 'spin') { for (const [x, dy, s] of [[270, 60, 1], [810, 60, -1], [540, 380, 1]]) S.spin.push({ x, y: y + dy, len: 165, arms: 3, w: s * r.range(1.6, 2.8) }); y += 640; }
      if (k === 'bowl') { st.push(seg(20, y, 430, y + 230, 12), seg(1060, y, 650, y + 230, 12)); y += 380; } }
    const fin = y + 40, FL = fin + 420; st.push(seg(20, FL, 1060, FL)); OB = st; S.fin = fin; const pg = S.pegs.map(p => ({ x1: p[0], y1: p[1], x2: p[0], y2: p[1], r: p[2] })); let cam = 0, place = 0, left = 5; S.rank = [];
    sim(34 * FPS, { pair: true, iter: 2, sub: 8, vmax: 1500, g: .72, tail: 75, obs: t => { const o = st.concat(pg); if (ch) o.push(seg(20, cy - 30, 1060, cy - 30, 30, { vel: () => [0, cv / 8] })); for (const g of S.spin) { const vel = (x, y) => [-(y - g.y) * g.w / 240, (x - g.x) * g.w / 240]; for (let k = 0; k < g.arms; k++) { const a = g.w * t + k * 2 * Math.PI / g.arms; o.push(seg(g.x, g.y, g.x + g.len * Math.cos(a), g.y + g.len * Math.sin(a), 13, { vel })); } } return o; },
      after: f => { if (ch) { if (f > 40) cy = Math.min(cy + cv, fin - 130); S.ceil.push(cy); BD.forEach((b, i) => { if (b.on && b.done === null && f > 45 && b.cm[1] - cy < R * .62) { b.on = false; left--; ev(f, 'out', { i, x: b.cm[0], y: b.cm[1], n: left }); sfx(f / FPS, 'splat', { pan: 0 }); } }); }
        const al = BD.filter(b => b.on), lead = Math.max(0, ...al.map(b => b.cm[1])), to = ch ? clamp(Math.min(lead - 1050, cy - 330 + Math.max(0, lead - cy - 1200) * .8), 0, FL - 1640) : clamp(lead - 1050, 0, FL - 1640); cam += (to - cam) * .12; CAM.push(cam);
        BD.forEach((b, i) => { if (b.done === null && b.cm[1] > fin) { b.done = f; S.rank.push(i); ev(f, 'place', { i, k: ++place }); sfx(f / FPS, place === 1 ? 'win' : 'pass', { i: place }); } }); return ch ? place + 5 - left >= 5 : place >= 3; } }); }, () => ch ? S.rank.length >= 1 && S.rank.length <= (go > 8 ? 4 : 2) && T_END > 12 * FPS : S.rank.length >= 3 && T_END > 18 * FPS);
    if (ch) return;
    return { top: ['SOFTNESS RACE', 'pick your number!'], title: `Which Softness Wins the ${S.N} Race?`, q: 'Comment your pick' };
  },
  chase(r) {
    const all = Object.keys(SH).filter(k => k !== S.shape), ch = [S.shape]; while (ch.length < 5) { const k = r.pick(all); if (!ch.includes(k)) ch.push(k); } ch.sort(() => r() - .5); TESTS.race(r, ch); if (!S.rank.length || S.rank.length > 4) throw new Error('útek bez víťaza');
    return { top: ['DON\'T GET CRUSHED', 'who escapes the spikes?'], title: `Spiked Ceiling vs ${S.N}, ${ch.filter(k => k !== S.shape).slice(0, 2).map(k => SH[k].n).join(', ')} and Friends`, q: 'Pick one to survive' };
  },
  dial(r) {
    const R = 138, gy = [690, 1010, 1330], gap = r.pick([[236, 168, 104], [226, 150, 92], [240, 180, 118]]), st = [seg(20, FLOOR + 9, 1060, FLOOR + 9), seg(150, 300, 150, FLOOR), seg(930, 300, 930, FLOOR)];
    const base = st.slice(), ns = SFX.length; let gate = 0;
    for (let go = 0; go < 6 && gate < 3; go++) { SFX.length = ns; EV = []; const st = base.slice(); gy.forEach((y, i) => { for (const s of [-1, 1]) st.push(seg(540 + s * 390, y - 60, 540 + s * (gap[i] / 2 + go * (6 + i * 5) + 14), y + 60, 14)); }); OB = st;
    BD = [body(540, 430, R, 0, S.shape, S.cols[0], 40)]; const b = BD[0]; b.kind = 'jelly'; b.lab = ''; let wait = 0, sv = 0; gate = 0; S.soft = []; S.need = [];
    sim(28 * FPS, { g: 2, sub: 12, obs: () => OB, tail: 70, after: f => { while (gate < 3 && low(b) > gy[gate] + 66) { S.need.push(Math.round(sv * 100)); ev(f, 'gate', { k: gate, n: Math.round(sv * 100) }); sfx(f / FPS, gate === 2 ? 'win' : 'pass', { i: gate }); gate++; wait = 0; }
      const spd = Math.abs(b.v.reduce((q, v) => q + v[1], 0) / b.v.length); if (gate < 3 && f > 25 && ++wait > 14 && spd < 260 && sv < 1.25) { sv += .0065; setSoft(b, sv); if (Math.round(sv * 100) % 6 === 0 && f % 3 === 0) sfx(f / FPS, 'tick', { k: sv }); } S.soft.push(Math.min(100, Math.round(sv * 100))); return gate >= 3; } }); }
    if (gate < 3) throw new Error('nezmestil sa'); S.need = S.need.map(n => Math.min(100, n));
    return { top: ['HOW SOFT TO FIT?', '3 holes, each one smaller'], title: `How Soft Must a ${S.N} Be to Fit?`, q: 'Guess the last number' };
  },
  cannon(r) {
    const R = 104, hy = r.int(960, 1120), cyc = 118; let best = null;
    retry(8, k => { const h = r.pick([120, 135]) + k * 14, st = [seg(-200, FLOOR + 9, 1300, FLOOR + 9), seg(-160, 300, -160, FLOOR), seg(1120, 300, 1120, FLOOR), seg(700, 300, 700, hy - h / 2 - 22, 22), seg(700, hy + h / 2 + 22, 700, FLOOR, 22), seg(700, hy - h / 2 - 22, 640, hy - h / 2 - 90, 18), seg(700, hy + h / 2 + 22, 640, hy + h / 2 + 90, 18)]; OB = st; S.hole = [hy, h]; S.res = [null, null, null];
      BD = SOFT3.map((v, i) => { const b = body(150, hy + 40, R, v, S.shape, S.cols[i]); b.lab = LAB3[i]; b.on = false; return b; });
      sim(cyc * 3 + 20, { g: .55, sub: 20, vmax: 3400, obs: () => OB, before: f => { const c = Math.floor(f / cyc); if (c > 2) return; if (f % cyc === 0) { if (c) BD[c - 1].on = false; ev(f, 'load', { k: c }); } if (f % cyc === 22) { const b = BD[c]; b.p = b.q.map(p => [p[0] + 190, p[1] + hy + 25]); b.v = b.q.map(() => [2500, -190]); b.cm = [190, hy + 25]; b.on = true; ev(f, 'press', { k: c }); sfx(f / FPS, 'press'); } },
        after: f => { const c = Math.min(2, Math.floor(f / cyc)), b = BD[c]; if (b.on && S.res[c] === null) { if (Math.min(...b.p.map(p => p[0])) > 726) { S.res[c] = 'in'; ev(f, 'shot', { k: c, ok: 1 }); sfx(f / FPS, 'win', { i: 1 }); } else if (f % cyc === 88) { S.res[c] = 'no'; ev(f, 'shot', { k: c, ok: 0, stuck: b.cm[0] > 610 }); sfx(f / FPS, 'stuck', {}); } } return f >= cyc * 3; } }); }, () => S.res[2] === 'in' && S.res[0] === 'no');
    if (S.res[2] !== 'in') throw new Error('delo netrafilo'); S.cyc = cyc;
    return { top: ['CANNON vs', 'ONE TINY HOLE'], title: `Shooting a Soft ${S.N} at a Tiny Hole`, q: 'Which one gets through?' };
  },
  merge(r) {
    const RAD = [50, 74, 102, 138, 180, 262], sh = Object.keys(SH).filter(k => !['pumpkin', 'melon', S.shape].includes(k)).sort(() => r() - .5).slice(0, 5).concat(S.shape), col = FIVE.concat(S.cols[0]), P = [[130, 600], [130, 1600], [950, 1600], [950, 600]], st = []; for (let i = 0; i < 3; i++) st.push(seg(...P[i], ...P[i + 1], 12)); OB = st; S.jar = P; S.merge = 1; S.top6 = sh; const s0 = SFX.length;
    for (let go = 0; go < 8 && !(S.max === 5); go++) { SFX.length = s0; EV = []; BD = []; S.max = 0; let big = 0;
      const add = (lv, x, y, f, vy) => { const b = body(x, y, RAD[lv], .8, sh[lv], col[lv], lv < 2 ? 18 : 26); b.lv = lv; b.born = f; b.v.forEach(v => { v[1] = vy; }); b.lab = ''; BD.push(b); return b; };
      sim(34 * FPS, { pair: true, iter: 2, sub: 6, vmax: 1700, tail: 75, obs: () => st, before: f => { for (const b of BD) if (b.on && b.mg) { const k = Math.min(1, .68 + (f - b.born) * .04); grow(b, k); if (k >= 1) b.mg = 0; }
          if (!big && f % 20 === 0) { const lv = r.pick([0, 0, 1, 1, 2]), mate = BD.filter(b => b.on && b.lv === lv).sort((a, b) => a.cm[1] - b.cm[1])[0], x = clamp(mate && r() < .85 ? mate.cm[0] : 540 + r.range(-300, 300), 130 + RAD[lv] + 14, 950 - RAD[lv] - 14); add(lv, x, 400, f, 500); sfx(f / FPS, 'pop', { n: lv * 4 }); } },
        after: f => { const l = BD.filter(b => b.on && f - b.born > 9); for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) { const a = l[i], b = l[j]; if (!a.on || !b.on || a.lv !== b.lv || a.lv > 4 || Math.hypot(a.cm[0] - b.cm[0], a.cm[1] - b.cm[1]) > (a.R + b.R) * 1.04) continue; a.on = b.on = false; const lv = a.lv + 1, R = RAD[lv], n = add(lv, clamp((a.cm[0] + b.cm[0]) / 2, 142 + R, 938 - R), Math.min((a.cm[1] + b.cm[1]) / 2, 1588 - R), f, 0); n.mg = 1; grow(n, .68); { const c = n.cm; n.p = n.q.map(p => [p[0] + c[0], p[1] + c[1]]); } S.max = Math.max(S.max, lv); ev(f, 'merge', { x: n.cm[0], y: n.cm[1], R, lv }); sfx(f / FPS, lv === 5 ? 'win' : 'pop', { n: lv * 5, i: 1 }); if (lv === 5) { big = f; ev(f, 'full', { n: 0 }); } } return big; } }); }
    if (S.max !== 5) throw new Error('nespojili sa'); return { top: ['MERGE THEM ALL', `until the GIANT ${S.N.toUpperCase()}`], title: `Merging Soft Toys Until the Giant ${S.N}`, q: 'Same ones merge' };
  },
  grow(r) {
    const B = [250, 830, 960, FLOOR], st = [seg(B[0], B[2] - 14, B[1], B[2] - 14, 14), seg(B[0] - 14, B[2], B[0] - 14, B[3], 14), seg(B[1] + 14, B[2], B[1] + 14, B[3], 14), seg(-300, B[3] + 9, 1400, B[3] + 9)], T = 10 * FPS, small = r.int(5, 8); OB = st; S.box = B; let k = 1; S.size = []; S.pop = 0;
    const open = [st[3], seg(-40, -600, -40, B[3]), seg(1120, -600, 1120, B[3])], h = body(540, 1500, 82, 1, S.shape, S.cols[0], 44); BD = [h]; for (let i = 0; i < small; i++) BD.push(body(310 + (i % 4) * 150, 1080 + (i >> 2) * 110, r.range(34, 46), .8, 'ball', r.pick(FIVE), 18)); BD.forEach(b => { b.lab = ''; });
    sim(T + 110, { pair: true, iter: 4, sub: 10, vmax: 1900, obs: () => S.pop ? open : st, before: f => { if (f > 40 && f < T) { const beat = Math.max(0, Math.sin((f - 40) / 30 * Math.PI * 2)); k += .021 * beat; if ((f - 40) % 30 === 1) sfx(f / FPS, 'squish', { amt: .5, R: 80 + k * 20 }); } if (f === T) { S.pop = f; grow(h, 3.7); ev(f, 'full', { n: 0 }); sfx(f / FPS, 'glass'); sfx(f / FPS, 'press'); for (const b of BD.slice(1)) b.v.forEach(v => { v[1] -= 1500; v[0] += (b.cm[0] - 540) * 5; }); } else if (f < T) grow(h, k); S.size.push(k); }, after: f => f >= T + 105 });
    return { top: ['IT KEEPS GROWING', 'will the glass hold?'], title: `A Soft ${S.N} That Never Stops Growing`, q: 'When does it break?' };
  },
  fill(r) {
    let R = r.pick([64, 74, 84]); const kind = r.pick(['jar', 'bottle', 'v']), P = kind === 'jar' ? [[230, 640], [230, 1560], [850, 1560], [850, 640]] : kind === 'bottle' ? [[400, 560], [400, 800], [190, 1010], [190, 1580], [890, 1580], [890, 1010], [680, 800], [680, 560]] : [[130, 620], [400, 1580], [680, 1580], [950, 620]];
    const st = []; for (let i = 0; i + 1 < P.length; i++) st.push(seg(...P[i], ...P[i + 1], 12)); OB = st; S.jar = P; const every = 13, max = 46, line = P[0][1] + 70; let n = 0, full = 0;
    const soft = r.pick([.8, 1]), sfx0 = SFX.length, ev0 = EV.length;
    for (let go = 0; go < 6 && !(full && n < max); go++, R *= 1.14) {   // väčšie postavičky, kým nádoba naozaj nie je plná
    n = 0; full = 0; BD = []; S.cnt = []; SFX.length = sfx0; EV.length = ev0;
    for (let i = 0; i < max; i++) { const b = body(540, -500, R * r.range(.88, 1.12), soft, S.shape, r.pick(S.cols.concat(FIVE)), 18); b.on = false; BD.push(b); }
    sim(30 * FPS, { pair: true, iter: 2, sub: 6, vmax: 1700, tail: 80, obs: () => st, before: f => { if (!full && f % every === 0 && n < max) { const b = BD[n++], x = 540 + r.range(-55, 55), y = 330; b.p.forEach((p, i) => { p[0] = b.q[i][0] + x; p[1] = b.q[i][1] + y; }); b.v.forEach(v => { v[0] = 0; v[1] = 500; }); b.cm = [x, y]; b.on = true; b.born = f; sfx(f / FPS, 'pop', { n }); } S.cnt.push(n); },
      after: f => { if (!full && f > 60) { const c = BD.filter(b => b.on && f - b.born > 45 && b.cm[1] < line).length; if (c >= 1 || n >= max) { full = f; ev(f, 'full', { n: n < max ? n - 1 : n }); sfx(f / FPS, 'win', { i: 1 }); } } return full; } });
    }
    if (n >= max) throw new Error('nádoba sa nenaplnila');
    S.n = n; return { top: ['HOW MANY FIT?', 'guess before it ends'], title: `How Many Soft ${S.N === 'Gummy Bear' ? 'Gummy Bears' : S.N === 'Watermelon' ? 'Watermelons' : S.N + 's'} Fit in the ${{ jar: 'Jar', bottle: 'Bottle', v: 'Glass' }[kind]}?`, q: 'Comment your guess' };
  },
};

function setup(D) {
  const r = RNG(D.seed || 1); S = { shape: D.shape || r.pick(Object.keys(SH)) }; S.N = SH[S.shape].n;
  S.w = WORLDS[(D.world ?? r.int(0, 99)) % WORLDS.length]; S.cols = COLS[(D.cols ?? r.int(0, 99)) % COLS.length]; S.test = TESTS[D.test] ? D.test : r.pick(Object.keys(TESTS));
  S.deco = Array.from({ length: 46 }, () => [r() * W, r() * H, r.range(4, 30), r()]); S.mus = { bpm: r.pick([96, 104, 112, 120, 128]), key: r.pick([55, 57, 58, 60, 62]), prog: r.pick([[[0, 4, 7], [5, 9, 12], [7, 11, 14], [0, 4, 7]], [[0, 3, 7], [-4, 0, 3], [3, 7, 10], [-2, 2, 5]], [[0, 4, 7], [-3, 0, 4], [5, 9, 12], [7, 11, 14]]]) };
  const base = S, one = ['race', 'fill', 'merge', 'chase', 'grow'].includes(S.test), all = Object.keys(SH), at = all.indexOf(S.shape), offs = r.int(1, 4); let tot = 0, i; RND = [];
  for (let k = 0; k < (one ? 1 : 5) && (k === 0 || tot < 20 * FPS); k++) {   // kolá, kým video nemá aspoň 20 s
    const sh = all[(at + k * offs) % all.length], s0 = SFX.length; S = { ...base, shape: sh, N: SH[sh].n, cols: k ? COLS[(COLS.indexOf(base.cols) + k) % COLS.length] : base.cols }; BD = []; OB = []; EV = []; CAM = [];
    const t = TESTS[S.test](r); i = i || t; S.top = i.top; S.q = i.q; for (let q = s0; q < SFX.length; q++) SFX[q][0] += tot / FPS;
    RND.push({ a: tot, S, BD, OB, REC, CAM, EV, T: T_END }); tot += T_END; }
  if (S.test === 'race' && S.rank.length < 3) throw new Error('preteky bez víťaza');
  T_END = tot;
  return { frames: T_END, fps: FPS, title: i.title, kind: 'softbody', test: S.test, shape: S.shape, world: S.w.n, res: BD.slice(0, 5).map(b => b.done), n: S.n || 0,
    description: `${i.title} ${i.q}. Soft body physics simulation.`, tags: ['soft body', 'simulation', 'physics', 'satisfying'] };
}

// ---------- kreslenie: 3D štúdio (js/_stage3d.js) ----------
const LOOK = {
  candy: { w: ['#ffc4dd', '#e8709f'], ob: ['candy', '#fff3f7'], hi: ['gold'], sun: '#fff0e6' },
  ocean: { w: ['#a9dcf0', '#3f8fb5'], ob: ['marble', '#ffffff'], hi: ['chrome', '#dfe9f2'], sun: '#fff6e6' },
  neon: { w: ['#9a7bff', '#3d1f9e'], ob: ['candy', '#f3efff'], hi: ['candy', '#ffcf3a'], sun: '#e3d8ff' },
  desert: { w: ['#f6d29a', '#c97f45'], ob: ['wood', '#c98a55'], hi: ['gold'], sun: '#ffe2b0' },
  lab: { w: ['#d9f0ff', '#58a6e6'], ob: ['candy', '#34405e'], hi: ['candy', '#ffb020'], sun: '#fff8ee' },
  forest: { w: ['#c9dfb4', '#6b9a63'], ob: ['wood', '#a9713f'], hi: ['candy', '#f4efe2'], sun: '#fff3d2' },
  space: { w: ['#3c4a78', '#0d1226'], ob: ['chrome', '#c4cbdc'], hi: ['gold'], sun: '#dfe8ff' },
  lava: { w: ['#ff9a5a', '#a3261c'], ob: ['candy', '#3a2430'], hi: ['candy', '#ff7a2a'], sun: '#ffd0a0' },
};
let G3 = null;
function face3(b) {   // oči a ústa sedia na povrchu telesa
  const g = new T3.Group(), wh = ST.mat('candy', '#ffffff'), bl = ST.mat('candy', '#0c0d12'), R = b.R / U; g.eyes = [];
  for (const s of [-1, 1]) { const e = new T3.Mesh(new T3.SphereGeometry(R * .19, 24, 18), wh), p = new T3.Mesh(new T3.SphereGeometry(R * .115, 20, 14), bl); e.scale.z = .55; p.position.z = R * .1; e.add(p); g.add(e); g.eyes.push([s, e, p]); }
  const arc = (r, a0, a1, up) => new T3.TubeGeometry(new T3.CatmullRomCurve3(Array.from({ length: 9 }, (_, i) => { const a = a0 + (a1 - a0) * i / 8; return new T3.Vector3(r * Math.cos(a), up + r * Math.sin(a), 0); })), 20, R * .035, 8);
  g.smile = new T3.Mesh(arc(R * .17, Math.PI * 1.12, Math.PI * 1.88, R * .06), bl); g.sad = new T3.Mesh(arc(R * .17, Math.PI * .15, Math.PI * .85, -R * .1), bl); g.oh = new T3.Mesh(new T3.SphereGeometry(R * .13, 20, 14), ST.mat('candy', '#5a1020')); g.oh.scale.z = .35; g.add(g.smile, g.sad, g.oh); ST.S.add(g); return g;
}
function build3() {
  const L = LOOK[S.w.n], race = CAM.length > 0; ST.reset({ sun: L.sun, envk: .85 }); ST.wall(L.w[0], L.w[1], -1.95);
  const ob = ST.mat(...L.ob), hi = ST.mat(...L.hi), gl = ST.mat('glass', '#ffffff'), g = { S, bodies: [], spin: [], gears: [], pist: [] };
<<<<<<< HEAD
  for (const o of OB) { const vert = o.x1 === o.x2, floor = o.y1 === o.y2; if (S.jar || S.box && o.y1 < FLOOR) continue;
    if (vert) ST.bar(o.x1, Math.max(o.y1, race ? -400 : 300), o.x2, o.y2, Math.max(o.r, 9), -1.95, race || S.pist ? .1 : S.soft || S.hole ? .9 : .35, S.draw === 'gears' || S.pist || S.spin && !race || S.hs ? gl : ob);
    else if (floor) ST.bar(o.x1 - 300, o.y1 + 21, o.x2 + 300, o.y2 + 21, 30, -1.95, 2.2, ob);
    else ST.bar(o.x1, o.y1, o.x2, o.y2, o.r, -1.95, race ? .95 : 1.15, ob); }
  if (S.box) { const jm = ST.mat('glass', '#eaf6ff'), B = S.box; jm.opacity = .5; g.box = [ST.bar(B[0] - 14, B[2] - 14, B[1] + 14, B[2] - 14, 14, -1.5, 1.5, jm), ST.bar(B[0] - 14, B[2], B[0] - 14, B[3], 14, -1.5, 1.5, jm), ST.bar(B[1] + 14, B[2], B[1] + 14, B[3], 14, -1.5, 1.5, jm)]; g.sh = []; for (let i = 0; i < 44; i++) { const m = ST.add(new T3.Mesh(new T3.TetrahedronGeometry(.18 + (i % 5) * .07), jm)); m.visible = false; g.sh.push(m); } }
  if (S.ceil) { const l = [ST.rbox(10.8, 1.3, 2.9, .1, ST.mat('steel', '#c9ced8'))], sp = ST.mat('chrome', '#eef1f6'); l[0].position.y = .95; for (let i = 0; i < 13; i++) for (const z of [-.7, .4]) { const c = ST.add(new T3.Mesh(new T3.ConeGeometry(.36, .75, 20), sp)); c.rotation.x = Math.PI; c.position.set(-4.95 + i * .825 + (z > 0 ? 0 : .3), .02, z); l.push(c); } const q = new T3.Group(); l.forEach(m => q.add(m)); ST.S.add(q); g.ceil = q; }
  if (S.hole) { const q = new T3.Group(), a = ST.cyl(540, 960, 120, -1.2, 1.2, hi); a.geometry.dispose(); a.geometry = new T3.CylinderGeometry(1.25, 1.45, 3.6, 48); a.position.set(0, 0, 0); a.rotation.set(0, 0, -Math.PI / 2 + .07); const rim = ST.add(new T3.Mesh(new T3.TorusGeometry(1.25, .2, 18, 48), ST.mat('steel', '#c9ced8'))); rim.rotation.y = Math.PI / 2; rim.position.x = 1.8; q.add(a, rim); q.position.set(px(120), py(S.hole[0] + 35), .1); ST.S.add(q); g.can = q; }
=======
  for (const o of OB) { const vert = o.x1 === o.x2, floor = o.y1 === o.y2; if (S.jar) continue;
    if (vert) ST.bar(o.x1, Math.max(o.y1, race ? -400 : 300), o.x2, o.y2, Math.max(o.r, 9), -1.95, race || S.pist ? .1 : .35, S.draw === 'gears' || S.pist || S.spin && !race || S.hs ? gl : ob);
    else if (floor) ST.bar(o.x1 - 300, o.y1 + 21, o.x2 + 300, o.y2 + 21, 30, -1.95, 2.2, ob);
    else ST.bar(o.x1, o.y1, o.x2, o.y2, o.r, -1.95, race ? .95 : 1.15, ob); }
>>>>>>> origin/main
  if (S.jar) { const jm = ST.mat('glass', '#eaf6ff'); jm.opacity = .42; for (let i = 0; i + 1 < S.jar.length; i++) ST.bar(...S.jar[i], ...S.jar[i + 1], 13, -1.15, 1.15, jm); const y = Math.max(...S.jar.map(p => p[1])); ST.bar(-300, y + 45, 1400, y + 45, 30, -1.95, 2.4, ob); }
  for (const [x, y, r] of S.pegs || []) { ST.cyl(x, y, r, -1.95, 1, ob); ST.cyl(x, y, r * .55, .98, 1.06, hi); }
  if (S.fin) { const c = document.createElement('canvas'); c.width = 22; c.height = 2; const q = c.getContext('2d'); for (let i = 0; i < 44; i++) { q.fillStyle = (i % 22 + (i / 22 | 0)) % 2 ? '#fff' : '#14161F'; q.fillRect(i % 22, i / 22 | 0, 1, 1); } const t = new T3.CanvasTexture(c); t.magFilter = T3.NearestFilter; t.colorSpace = T3.SRGBColorSpace; const m = ST.add(new T3.Mesh(new T3.PlaneGeometry(10.4, .9), new T3.MeshStandardMaterial({ map: t, roughness: .5 })), false); m.position.set(0, py(S.fin + 34), -1.9); }
  const rot = (list, x, y) => { const q = new T3.Group(); q.position.set(px(x), py(y), 0); for (const m of list) { m.position.x -= px(x); m.position.y -= py(y); q.add(m); } ST.S.add(q); return q; };
  for (const w of S.spin || []) { const l = []; for (let k = 0; k < w.arms; k++) { const a = k * 2 * Math.PI / w.arms; l.push(ST.bar(w.x + 6 * Math.cos(a), w.y + 6 * Math.sin(a), w.x + w.len * Math.cos(a), w.y + w.len * Math.sin(a), 13, -.7, .7, hi)); } l.push(ST.cyl(w.x, w.y, 27, -1.95, .9, ob)); g.spin.push([rot(l, w.x, w.y), w]); }
  for (const w of S.gears || []) { const l = [ST.cyl(w.x, w.y, w.hub, -.75, .75, hi), ST.cyl(w.x, w.y, w.hub * .35, -1.95, .95, ob)]; for (let k = 0; k < w.teeth; k++) { const a = k * 2 * Math.PI / w.teeth; l.push(ST.bar(w.x + 46 * Math.cos(a), w.y + 46 * Math.sin(a), w.x + (w.tip - 13) * Math.cos(a), w.y + (w.tip - 13) * Math.sin(a), 13, -.72, .72, hi)); } g.gears.push([rot(l, w.x, w.y), w]); }
  if (S.pist) for (const x of LX) { const q = new T3.Group(), head = ST.rbox(2.95, 1, 2.9, .08, ST.mat('steel', '#c9ced8')), rod = ST.cyl(540, 960, 42, -.42, .42, ST.mat('chrome', '#eef1f6')); rod.geometry.dispose(); rod.geometry = new T3.CylinderGeometry(.42, .42, 12, 40); rod.position.set(0, 6.4, 0); const strip = ST.rbox(2.98, .26, 2.95, .05, hi); head.position.y = .5; strip.position.y = .16; q.add(head, rod, strip); q.position.x = px(x); ST.S.add(q); g.pist.push(q); }
<<<<<<< HEAD
  for (const b of BD) { const kind = b.kind || S.ceil || S.box || S.merge ? 'jelly' : b.soft <= 0 ? 'chrome' : b.soft < .7 ? 'rubber' : 'jelly', plain = b.shape === 'melon' || b.shape === 'pumpkin', m = ST.mat(S.jar ? 'jelly' : kind, b.shape === 'melon' ? '#2fa84f' : b.shape === 'pumpkin' ? '#ff8a1f' : b.col);
=======
  for (const b of BD) { const kind = b.soft <= 0 ? 'chrome' : b.soft < .7 ? 'rubber' : 'jelly', plain = b.shape === 'melon' || b.shape === 'pumpkin', m = ST.mat(S.jar ? 'jelly' : kind, b.shape === 'melon' ? '#2fa84f' : b.shape === 'pumpkin' ? '#ff8a1f' : b.col);
>>>>>>> origin/main
    const me = ST.blob(b.q.length, m); if (plain) { const n = me.geometry.attributes.position.count, c = new Float32Array(n * 3).fill(1), N = b.q.length * 3, st = b.shape === 'melon' ? 9 : 8; for (let i = 0; i < n; i++) { const k = i === 0 ? 0 : (i - 1) % N, v = .5 + .5 * Math.cos(k / N * 2 * Math.PI * st), d = b.shape === 'melon' ? (v > .55 ? .38 : 1) : .62 + .38 * Math.sqrt(1 - v); c[i * 3] = c[i * 3 + 1] = c[i * 3 + 2] = d; } me.geometry.setAttribute('color', new T3.BufferAttribute(c, 3)); m.vertexColors = true; }
    g.bodies.push([me, face3(b)]); }
  return g;
}
function place3(b, r, f, i, [me, fc]) {
  const on = !!r; me.visible = fc.visible = on; if (!on) return; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const p of r.p) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
  const R = b.R / U, sx = (x1 - x0) / 2 / b.R, sy = (y1 - y0) / 2 / b.R, T = R * clamp(.92 / Math.sqrt(clamp(sx * sy, .45, 1.3)), .8, 1.25); me.set(r.p, r.c[0], r.c[1], T);
  const flat = clamp(sy, .3, 1.25), wide = clamp(sx, .4, 1.4), z = u => T * Math.pow(Math.max(.05, 1 - Math.pow(Math.min(.97, u), 2.5)), .5), pf = REC[Math.max(0, f - 2)][i], vy = pf ? (r.c[1] - pf.c[1]) / 2 : 0;
  fc.position.set(px((x0 + x1) / 2), py((y0 + y1) / 2), 0); fc.rotation.z = b.soft <= 0 ? -r.a : 0;
  for (const [s, e, p] of fc.eyes) { e.position.set(s * R * .3 * wide, R * .1 * flat, z(.33) - R * .03); e.scale.set(1, clamp(flat * 1.15, .5, 1.25), .55); p.position.y = clamp(-vy / 14, -.5, .5) * R * .1; }
  const sad = b.st !== undefined && f >= b.st, oh = Math.abs(vy) > 16 || flat < .7; fc.oh.visible = oh; fc.sad.visible = !oh && sad; fc.smile.visible = !oh && !sad; for (const m of [fc.oh, fc.sad, fc.smile]) m.position.set(0, -R * .26 * flat, z(.27) + R * .02); fc.oh.scale.y = clamp(flat, .3, 1.2);
}
function label(s, x, y, size, col = '#fff', o = {}) { text(s, x, y, size, col, { ...o, stroke: Math.max(8, size * .2) }); }
function badge(s, x, y, col, k = 1, size = 40) { X.save(); X.translate(x, y); X.scale(k, k); X.font = `900 ${size}px ${FONT}`; const w = X.measureText(s).width + size * .9, h = size * 1.45; X.shadowColor = 'rgba(0,0,0,.35)'; X.shadowBlur = 22; X.shadowOffsetY = 8; X.fillStyle = col; rrect(-w / 2, -h / 2, w, h, h / 2); X.fill(); X.shadowColor = 'transparent'; text(s, 0, size * .05, size, '#fff'); X.restore(); }
function frame(f) {
  const rn = RND.slice().reverse().find(q => f >= q.a) || RND[0]; ({ S, BD, OB, REC, CAM, EV } = rn); f = Math.min(f - rn.a, rn.T - 1);
  if (!ST.R) ST.init(); if (!G3 || G3.S !== S) G3 = build3(); drawRound(f);
<<<<<<< HEAD
  if (RND.length > 1 && !S.hole && !S.pist && !S.hs && f >= 100 || RND.length > 1 && RND.indexOf(rn) && f < 45) label(`ROUND ${RND.indexOf(rn) + 1}/${RND.length}`, W / 2, S.pist || S.hs ? 330 : 1790, 50 * (f < 45 ? back(f / 9) : 1), '#fff');
}
function drawRound(f) {
  const t = f / FPS, cam = CAM.length ? CAM[Math.min(f, CAM.length - 1)] : 0, RR = REC[f];
  let shake = 0; for (const e of EV) if ((e.kind === 'press' || e.kind === 'full' || e.kind === 'out') && f >= e.f && f < e.f + 10) shake = (10 - f + e.f) * 1.3;
  const sx = Math.sin(f * 2.1) * shake, sy = Math.cos(f * 2.7) * shake; ST.view(cam, sx, sy);
  BD.forEach((b, i) => { const r = RR[i], g = G3.bodies[i], R0 = b.R; if (S.size && !i) b.R = b.R0 * (S.pop && f >= S.pop ? 3.7 : S.size[f]); place3(b, r && r.c[1] > cam - 300 && r.c[1] < cam + H + 300 ? r : null, f, i, g); if (S.size && !i) { const k = (S.pop && f >= S.pop ? 3.7 : S.size[f]) * b.R0 / R0; g[1].children.forEach(m => m.position.divideScalar(k)); g[1].scale.setScalar(k); b.R = R0; } });
  if (G3.ceil) G3.ceil.position.y = py(S.ceil[f]);
  if (G3.can) { const e = EV.filter(e => e.kind === 'press' && e.f <= f).pop(), k = e ? clamp(1 - (f - e.f) / 14) : 0; G3.can.position.x = px(120 - 55 * k); G3.can.scale.set(1 - .12 * k, 1 + .1 * k, 1); }
  if (G3.box) { const d = S.pop && f >= S.pop ? f - S.pop : -1; G3.box.forEach(m => { m.visible = d < 0; }); G3.sh.forEach((m, i) => { m.visible = d >= 0; if (d < 0) return; const a = i * 2.4, v = 9 + i % 7 * 5; m.position.set(px(540 + 260 * Math.cos(a) + Math.cos(a) * v * d), py(1300 + 300 * Math.sin(a) + Math.sin(a) * v * d + .42 * d * d), .8 + (i % 4) * .5); m.rotation.set(d * .13 + i, d * .1, i); }); }
  for (const [o, w] of G3.spin) o.rotation.z = -w.w * t; for (const [o, w] of G3.gears) o.rotation.z = -(w.ph + w.w * t); G3.pist.forEach((o, i) => { o.position.y = py(S.pist[i][f]); });
  ST.draw(); X.save(); X.translate(-sx, -cam + sy);
  if (S.jar && !S.merge) { X.setLineDash([26, 20]); X.strokeStyle = '#FF2D55'; X.lineWidth = 7; X.beginPath(); X.moveTo(S.jar[0][0] - 60, S.jar[0][1] + 70); X.lineTo(S.jar[S.jar.length - 1][0] + 60, S.jar[0][1] + 70); X.stroke(); X.setLineDash([]); }
  if (!S.jar) RR.forEach((r, i) => { const b = BD[i]; if (!r || !b.lab) return; const y = Math.min(...r.p.map(p => p[1])) - 42; if (S.pist) label(b.lab, LX[i], FLOOR + 72, 58); else if (y > cam + 300) label(b.lab, clamp(r.c[0], 80, 1000), y, S.ceil ? 34 : S.fin ? 44 : 54); });
  for (const e of EV) { const k = back((f - e.f) / 9); if (f < e.f) continue;
    if (e.kind === 'pass') badge('MADE IT!', LX[e.i], 345, '#17B35B', k, 44); if (e.kind === 'stuck') badge('STUCK!', LX[e.i], 345, '#E3263B', k, 44);
    if (e.kind === 'spark' && f < e.f + 16) { for (let q = 0; q < 14; q++) { const a = q * .45, d = (f - e.f) * 13; X.fillStyle = q % 2 ? '#FFD400' : '#fff'; circle(LX[0] + Math.cos(a) * d, FLOOR - 236 - Math.abs(Math.sin(a)) * d * .8, 8 - (f - e.f) * .45); X.fill(); } badge('NOPE!', LX[0], 460, '#E3263B', 1, 46); }
    if (e.kind === 'out' && f < e.f + 34) { for (let q = 0; q < 16; q++) { const a = q * .393, d = (f - e.f) * 15; X.fillStyle = BD[e.i].col; circle(e.x + Math.cos(a) * d, e.y + 60 + Math.sin(a) * d * .7 + (f - e.f) ** 2 * .6, Math.max(0, 22 - (f - e.f) * .7)); X.fill(); } badge(BD[e.i].lab + ' OUT!', clamp(e.x, 230, 850), e.y + 120, '#E3263B', k, 48); }
    if (e.kind === 'merge' && f < e.f + 14) { X.strokeStyle = `rgba(255,255,255,${1 - (f - e.f) / 14})`; X.lineWidth = 12; circle(e.x, e.y, e.R * (.9 + (f - e.f) * .05)); X.stroke(); }
    if (e.kind === 'gate') badge(`${e.n}%`, 960, [690, 1010, 1330][e.k] + 80, '#17B35B', k, 50);
    if (e.kind === 'shot' && f < (e.k + 1) * S.cyc) badge(e.ok ? 'IT FITS!' : e.stuck ? 'STUCK!' : 'BONK!', e.ok ? 830 : 540, S.hole[0] - 330, e.ok ? '#17B35B' : '#E3263B', k, 70);
    if (e.kind === 'place' && S.fin) { const r = RR[e.i]; if (r) badge(['1st', '2nd', '3rd', '4th', '5th'][e.k - 1], clamp(r.c[0], 80, 1000), r.c[1] + BD[e.i].R + 45, e.k === 1 ? '#F5A800' : '#5B6B88', k, 40); } }
  X.restore();
  label(S.top[0], W / 2, 140, 84, '#fff', { maxw: 960 }); label(S.top[1], W / 2, 226, 50, '#FFD84A', { maxw: 960 });
  if (S.soft) { const v = S.soft[f]; label(`${v}%`, W / 2, 1735, 150, v < 34 ? '#fff' : v < 67 ? '#FFD84A' : '#5CF29A'); label('SOFT', W / 2, 1840, 60); }
  if (S.size) { if (S.pop && f >= S.pop) label('BOOM!', W / 2, 420, 190 * back((f - S.pop) / 9), '#FFD84A'); else label(`x${S.size[f].toFixed(1)}`, W / 2, 420, 170 + 14 * Math.max(0, Math.sin((f - 40) / 30 * Math.PI * 2))); }
  if (S.hole) { const c = Math.min(2, Math.floor(f / S.cyc)); label(LAB3[c] + ' SOFT', W / 2, 1770, 110 * back((f - c * S.cyc) / 9), ['#fff', '#FFD84A', '#5CF29A'][c]); }
  if (S.ceil) { const n = 5 - EV.filter(e => e.kind === 'out' && e.f <= f).length; label(`${n} LEFT`, W / 2, 1800, 90, n > 2 ? '#fff' : '#FFD84A'); }
  if (S.merge) { const e = EV.find(e => e.kind === 'full'); if (e && f >= e.f) badge(`GIANT ${S.N.toUpperCase()}!`, W / 2, 440, '#17B35B', back((f - e.f) / 10), 84); }
  if (S.jar && !S.merge) { const n = S.cnt[f], b = clamp(1 - (f % 13) / 8); label(String(n), W / 2, 420, 190 + (EV.length && f > EV[0].f ? 0 : b * 26)); if (EV.length && f >= EV[0].f) badge(`${EV[0].n} FIT!`, W / 2, 1040, '#17B35B', back((f - EV[0].f) / 10), 120); }
  if (S.pist) { const c = Math.min(S.lv.length - 1, Math.floor(f / S.cyc)); label(f < S.cyc * S.lv.length ? `SQUISHED TO ${Math.round(S.lv[c] * 100)}%` : 'POPPED BACK!', W / 2, 1815, 58, f < S.cyc * S.lv.length ? '#fff' : '#5CF29A'); }
  else if (S.hs) { const c = Math.min(2, Math.floor(f / S.cyc)); label('FROM: ' + S.hs[c], W / 2, 1810, 68 * back((f - c * S.cyc) / 9)); }
  else if (S.fin && S.rank.length && f >= BD[S.rank[0]].done + 8) badge(`${BD[S.rank[0]].lab} ${S.ceil ? 'SURVIVES!' : 'SOFT WINS!'}`, W / 2, 330, '#17B35B', back((f - BD[S.rank[0]].done - 8) / 9), 66);
  else if (f < 100 && !S.soft && !S.hole && !S.ceil && !S.size && (RND[0].S === S || f >= 45)) label(S.q, W / 2, 1810, 54, '#fff', { maxw: 980, alpha: 1 - ease((f - 80) / 20) });
=======
  if (RND.length > 1 && !S.pist && !S.hs && f >= 100 || RND.length > 1 && RND.indexOf(rn) && f < 45) label(`ROUND ${RND.indexOf(rn) + 1}/${RND.length}`, W / 2, S.pist || S.hs ? 330 : 1790, 50 * (f < 45 ? back(f / 9) : 1), '#fff');
}
function drawRound(f) {
  const t = f / FPS, cam = CAM.length ? CAM[Math.min(f, CAM.length - 1)] : 0, RR = REC[f];
  let shake = 0; for (const e of EV) if ((e.kind === 'press' || e.kind === 'full') && f >= e.f && f < e.f + 10) shake = (10 - f + e.f) * 1.3;
  const sx = Math.sin(f * 2.1) * shake, sy = Math.cos(f * 2.7) * shake; ST.view(cam, sx, sy);
  RR.forEach((r, i) => place3(BD[i], r && r.c[1] > cam - 300 && r.c[1] < cam + H + 300 ? r : null, f, i, G3.bodies[i]));
  for (const [o, w] of G3.spin) o.rotation.z = -w.w * t; for (const [o, w] of G3.gears) o.rotation.z = -(w.ph + w.w * t); G3.pist.forEach((o, i) => { o.position.y = py(S.pist[i][f]); });
  ST.draw(); X.save(); X.translate(-sx, -cam + sy);
  if (S.jar) { X.setLineDash([26, 20]); X.strokeStyle = '#FF2D55'; X.lineWidth = 7; X.beginPath(); X.moveTo(S.jar[0][0] - 60, S.jar[0][1] + 70); X.lineTo(S.jar[S.jar.length - 1][0] + 60, S.jar[0][1] + 70); X.stroke(); X.setLineDash([]); }
  if (!S.jar) RR.forEach((r, i) => { const b = BD[i]; if (!r) return; const y = Math.min(...r.p.map(p => p[1])) - 42; if (S.pist) label(b.lab, LX[i], FLOOR + 72, 58); else if (y > cam + 300) label(b.lab, clamp(r.c[0], 80, 1000), y, S.fin ? 44 : 54); });
  for (const e of EV) { const k = back((f - e.f) / 9); if (f < e.f) continue;
    if (e.kind === 'pass') badge('MADE IT!', LX[e.i], 345, '#17B35B', k, 44); if (e.kind === 'stuck') badge('STUCK!', LX[e.i], 345, '#E3263B', k, 44);
    if (e.kind === 'spark' && f < e.f + 16) { for (let q = 0; q < 14; q++) { const a = q * .45, d = (f - e.f) * 13; X.fillStyle = q % 2 ? '#FFD400' : '#fff'; circle(LX[0] + Math.cos(a) * d, FLOOR - 236 - Math.abs(Math.sin(a)) * d * .8, 8 - (f - e.f) * .45); X.fill(); } badge('NOPE!', LX[0], 460, '#E3263B', 1, 46); }
    if (e.kind === 'place' && S.fin) { const r = RR[e.i]; if (r) badge(['1st', '2nd', '3rd', '4th', '5th'][e.k - 1], clamp(r.c[0], 80, 1000), r.c[1] + BD[e.i].R + 45, e.k === 1 ? '#F5A800' : '#5B6B88', k, 40); } }
  X.restore();
  label(S.top[0], W / 2, 140, 84, '#fff', { maxw: 960 }); label(S.top[1], W / 2, 226, 50, '#FFD84A', { maxw: 960 });
  if (S.jar) { const n = S.cnt[f], b = clamp(1 - (f % 13) / 8); label(String(n), W / 2, 420, 190 + (EV.length && f > EV[0].f ? 0 : b * 26)); if (EV.length && f >= EV[0].f) badge(`${EV[0].n} FIT!`, W / 2, 1040, '#17B35B', back((f - EV[0].f) / 10), 120); }
  if (S.pist) { const c = Math.min(S.lv.length - 1, Math.floor(f / S.cyc)); label(f < S.cyc * S.lv.length ? `SQUISHED TO ${Math.round(S.lv[c] * 100)}%` : 'POPPED BACK!', W / 2, 1815, 58, f < S.cyc * S.lv.length ? '#fff' : '#5CF29A'); }
  else if (S.hs) { const c = Math.min(2, Math.floor(f / S.cyc)); label('FROM: ' + S.hs[c], W / 2, 1810, 68 * back((f - c * S.cyc) / 9)); }
  else if (S.fin && S.rank.length && f >= BD[S.rank[0]].done + 8) badge(`${BD[S.rank[0]].lab} SOFT WINS!`, W / 2, 330, '#17B35B', back((f - BD[S.rank[0]].done - 8) / 9), 66);
  else if (f < 100 && (RND[0].S === S || f >= 45)) label(S.q, W / 2, 1810, 54, '#fff', { maxw: 980, alpha: 1 - ease((f - 80) / 20) });
>>>>>>> origin/main
}
function y1ok(y, cam) { return y > cam - 220 && y < cam + H + 220; }
function sound() {
  return renderSound(T_END / FPS + .3, S.mus, (ac, d, t, kind, o) => {
    const p = o.pan || 0;
    if (kind === 'clank') { osc(ac, d, t, 210, 'triangle', .55 * o.amt, .16, .002, p, 90); osc(ac, d, t, 1320, 'sine', .16 * o.amt, .22, .002, p); }
    if (kind === 'squish') { osc(ac, d, t, 190 + 60 / (o.R / 80), 'sine', .75 * o.amt, .2, .008, p, 70); nz(ac, d, t, .16, .55 * o.amt, 'lowpass', 1300, 5, .008, p, 260); osc(ac, d, t + .09, 120, 'sine', .4 * o.amt, .16, .02, p, 330); }
    if (kind === 'win') [0, 4, 7, 12].forEach((n, k) => osc(ac, d, t + k * .07, NOTE(72 + n), 'triangle', .38, .3, .003, p));
    if (kind === 'pass') { osc(ac, d, t, 620, 'sine', .45, .25, .003, p); osc(ac, d, t + .08, 930, 'sine', .3, .3, .003, p); }
    if (kind === 'stuck') { osc(ac, d, t, 150, 'square', .22, .35, .003, p); osc(ac, d, t + .16, 112, 'square', .2, .45, .003, p); }
    if (kind === 'press') { nz(ac, d, t, .3, .7, 'lowpass', 500, 1, .02, 0, 120); osc(ac, d, t, 70, 'sine', .9, .4, .01, 0, 38); }
    if (kind === 'whistle') osc(ac, d, t, 1100 + o.k * 300, 'sine', .16, .45 + .1 * o.k, .03, 0, 300);
    if (kind === 'splat') { nz(ac, d, t, .22, .8, 'lowpass', 1600, 3, .004, p, 200); osc(ac, d, t, 160, 'sine', .8, .25, .004, p, 50); }
    if (kind === 'tick') osc(ac, d, t, 420 + 700 * o.k, 'triangle', .22, .06, .002, 0);
    if (kind === 'glass') { nz(ac, d, t, .5, .8, 'highpass', 3000, 1, .002, 0); for (let k = 0; k < 9; k++) osc(ac, d, t + k * .035, 1800 + (k * 733) % 2600, 'sine', .14, .22, .002, (k % 3 - 1) * .5); }
    if (kind === 'pop') osc(ac, d, t, 330 + o.n * 14, 'sine', .4, .09, .003, 0, 720 + o.n * 20);
  }, .42);
}
