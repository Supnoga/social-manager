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
  b.k = soft <= 0 ? 1 : .11 * Math.pow(.012, soft); b.kl = soft <= 0 ? 1 : .55 - .47 * soft; b.ka = soft <= 0 ? 1 : .35;
  return b;
}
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
  race(r) {
    const R = 60, sf = [0, .25, .5, .75, 1], ord = [0, 1, 2, 3, 4].sort(() => r() - .5); retry(10, () => { let y = 760; const st = [], secs = []; S.pegs = []; S.spin = [];
    BD = ord.map((k, i) => { const b = body(190 + i * 175, 480, R, sf[k], S.shape, FIVE[k], 26); b.lab = sf[k] * 100 + '%'; return b; });
    st.push(seg(20, 200, 20, 9000), seg(1060, 200, 1060, 9000));
    const kinds = ['ramp', 'pegs', 'spin', 'bowl', 'ramp', 'pegs', 'spin'].sort(() => r() - .5).slice(0, 5);
    for (const k of kinds) { secs.push(k);
      if (k === 'ramp') { const d = r() < .5 ? 1 : -1; for (let i = 0; i < 3; i++) { const s = (i % 2 ? -1 : 1) * d; st.push(s > 0 ? seg(20, y, 830, y + 175, 12) : seg(1060, y, 250, y + 175, 12)); y += 330; } y += 40; }
      if (k === 'pegs') { for (let i = 0; i < 4; i++) { for (let x = i % 2 ? 120 : 225; x < 1060; x += 210) S.pegs.push([x, y, 24]); y += 185; } y += 60; }
      if (k === 'spin') { for (const [x, dy, s] of [[270, 60, 1], [810, 60, -1], [540, 380, 1]]) S.spin.push({ x, y: y + dy, len: 165, arms: 3, w: s * r.range(1.6, 2.8) }); y += 640; }
      if (k === 'bowl') { st.push(seg(20, y, 430, y + 230, 12), seg(1060, y, 650, y + 230, 12)); y += 380; } }
    const fin = y + 40, FL = fin + 420; st.push(seg(20, FL, 1060, FL)); OB = st; S.fin = fin; const pg = S.pegs.map(p => ({ x1: p[0], y1: p[1], x2: p[0], y2: p[1], r: p[2] })); let cam = 0, place = 0; S.rank = [];
    sim(34 * FPS, { pair: true, iter: 2, sub: 8, vmax: 1500, g: .72, tail: 75, obs: t => { const o = st.concat(pg); for (const g of S.spin) { const vel = (x, y) => [-(y - g.y) * g.w / 240, (x - g.x) * g.w / 240]; for (let k = 0; k < g.arms; k++) { const a = g.w * t + k * 2 * Math.PI / g.arms; o.push(seg(g.x, g.y, g.x + g.len * Math.cos(a), g.y + g.len * Math.sin(a), 13, { vel })); } } return o; },
      after: f => { const lead = Math.max(...BD.map(b => b.cm[1])), to = clamp(lead - 1050, 0, FL - 1640); cam += (to - cam) * .12; CAM.push(cam);
        BD.forEach((b, i) => { if (b.done === null && b.cm[1] > fin) { b.done = f; S.rank.push(i); ev(f, 'place', { i, k: ++place }); sfx(f / FPS, place === 1 ? 'win' : 'pass', { i: place }); } }); return place >= 3; } }); }, () => S.rank.length >= 3 && T_END > 18 * FPS);
    return { top: ['SOFTNESS RACE', 'pick your number!'], title: `Which Softness Wins the ${S.N} Race?`, q: 'Comment your pick' };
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
  const base = S, one = S.test === 'race' || S.test === 'fill', all = Object.keys(SH), at = all.indexOf(S.shape), offs = r.int(1, 4); let tot = 0, i; RND = [];
  for (let k = 0; k < (one ? 1 : 5) && (k === 0 || tot < 20 * FPS); k++) {   // kolá, kým video nemá aspoň 20 s
    const sh = all[(at + k * offs) % all.length], s0 = SFX.length; S = { ...base, shape: sh, N: SH[sh].n, cols: k ? COLS[(COLS.indexOf(base.cols) + k) % COLS.length] : base.cols }; BD = []; OB = []; EV = []; CAM = [];
    const t = TESTS[S.test](r); i = i || t; S.top = i.top; S.q = i.q; for (let q = s0; q < SFX.length; q++) SFX[q][0] += tot / FPS;
    RND.push({ a: tot, S, BD, OB, REC, CAM, EV, T: T_END }); tot += T_END; }
  if (S.test === 'race' && S.rank.length < 3) throw new Error('preteky bez víťaza');
  T_END = tot;
  return { frames: T_END, fps: FPS, title: i.title, kind: 'softbody', test: S.test, shape: S.shape, world: S.w.n, res: BD.slice(0, 5).map(b => b.done), n: S.n || 0,
    description: `${i.title} ${i.q}. Soft body physics simulation.`, tags: ['soft body', 'simulation', 'physics', 'satisfying'] };
}

// ---------- kreslenie ----------
function background(f, cy) {
  const g = X.createLinearGradient(0, 0, 0, H); g.addColorStop(0, S.w.bg[0]); g.addColorStop(1, S.w.bg[1]); X.fillStyle = g; X.fillRect(0, 0, W, H);
  const d = S.w.dark, c = d ? '255,255,255' : '255,255,255', py = cy * .35;
  if (S.w.pat === 'grid') { X.strokeStyle = d ? 'rgba(140,110,255,.16)' : 'rgba(40,70,120,.09)'; X.lineWidth = 3; X.beginPath(); for (let x = 0; x <= W; x += 108) { X.moveTo(x, 0); X.lineTo(x, H); } for (let y = -(py % 108); y <= H; y += 108) { X.moveTo(0, y); X.lineTo(W, y); } X.stroke(); }
  else if (S.w.pat === 'sun') { X.fillStyle = 'rgba(255,255,255,.35)'; circle(830, 520 - py * .3, 210); X.fill(); X.fillStyle = 'rgba(200,90,30,.22)'; X.beginPath(); X.moveTo(0, 1500); X.quadraticCurveTo(300, 1330, 620, 1480); X.quadraticCurveTo(880, 1590, W, 1420); X.lineTo(W, H); X.lineTo(0, H); X.fill(); }
  else for (const [x, y, s, a] of S.deco) { const yy = ((y - py + (S.w.pat === 'bubbles' ? -f * (.6 + a) : 0)) % H + H) % H; X.fillStyle = `rgba(${c},${(S.w.pat === 'stars' ? .25 + .6 * a : .1 + .18 * a) * (d ? .8 : 1)})`; circle(x, yy, S.w.pat === 'stars' ? 1.5 + s / 9 : s * 1.5); X.fill(); }
}
function bar(o) { X.beginPath(); X.moveTo(o.x1, o.y1); X.lineTo(o.x2, o.y2); }
function solid(list) { X.lineCap = 'round'; X.lineJoin = 'round'; for (const [col, k, dx, dy] of [['rgba(0,0,0,.18)', 1, 7, 9], [S.w.ob, 1, 0, 0], [S.w.hi, .34, -2, -3]]) { X.strokeStyle = col; for (const o of list) { X.lineWidth = o.r * 2 * k; X.save(); X.translate(dx, dy); bar(o); X.stroke(); X.restore(); } } }
function disc(x, y, r) { X.fillStyle = 'rgba(0,0,0,.18)'; circle(x + 6, y + 8, r); X.fill(); X.fillStyle = S.w.ob; circle(x, y, r); X.fill(); X.fillStyle = S.w.hi; circle(x - r * .28, y - r * .3, r * .36); X.fill(); }
function smooth(p) { const n = p.length; X.beginPath(); X.moveTo((p[0][0] + p[1][0]) / 2, (p[0][1] + p[1][1]) / 2); for (let j = 0; j < n; j++) { const a = p[(j + 1) % n], b = p[(j + 2) % n]; X.quadraticCurveTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2); } X.closePath(); }
function drawBody(b, r, f, i) {
  const c = hex(b.shape === 'melon' ? '#2FA84F' : b.col), [cx, cy] = r.c, R = b.R; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (const p of r.p) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
  X.save(); X.translate(7, 10); X.fillStyle = 'rgba(0,0,0,.2)'; smooth(r.p); X.fill(); X.restore();
  const g = X.createRadialGradient(cx - R * .35, cy - R * .45, R * .1, cx, cy, R * 1.35), lt = c.map(v => Math.min(1, v + .33)), dk = c.map(v => v * .66); g.addColorStop(0, rgba(lt)); g.addColorStop(.55, rgba(c)); g.addColorStop(1, rgba(dk));
  X.save(); smooth(r.p); X.fillStyle = g; X.fill(); X.clip();
  const sx = (x1 - x0) / 2 / R, sy = (y1 - y0) / 2 / R;
  X.save(); X.translate((x0 + x1) / 2, (y0 + y1) / 2);
  if (b.shape === 'melon') { X.strokeStyle = '#176B31'; X.lineWidth = R * .13; for (let k = -2; k <= 2; k++) { X.beginPath(); X.ellipse(0, 0, Math.abs(k) * R * .42 * sx + 1, R * 1.05 * sy, 0, k < 0 ? Math.PI / 2 : -Math.PI / 2, k < 0 ? Math.PI * 1.5 : Math.PI / 2); X.stroke(); } }
  if (b.shape === 'pumpkin') { X.strokeStyle = rgba(dk, .6); X.lineWidth = R * .07; for (const k of [.3, .65]) { X.beginPath(); X.ellipse(0, R * .08, R * k * sx, R * .95 * sy, 0, 0, 7); X.stroke(); } }
  X.fillStyle = 'rgba(255,255,255,.55)'; X.beginPath(); X.ellipse(-R * .42 * sx, -R * .5 * sy, R * .24 * sx, R * .12 * sy, -.5, 0, 7); X.fill(); X.restore();
  X.strokeStyle = 'rgba(255,255,255,.35)'; X.lineWidth = R * .1; smooth(r.p); X.stroke(); X.restore();
  X.strokeStyle = rgba(dk); X.lineWidth = Math.max(4, R * .055); smooth(r.p); X.stroke();
  // tvár: oči podľa stlačenia, ústa podľa nálady
  const flat = clamp(sy, .25, 1.4), wide = clamp(sx, .4, 1.5), pf = REC[Math.max(0, f - 2)][i], vy = pf ? (cy - pf.c[1]) / 2 : 0, happy = b.done !== null && f >= b.done, sad = b.st !== undefined && f >= b.st;
  X.save(); X.translate((x0 + x1) / 2, (y0 + y1) / 2 + R * .06); if (b.soft <= 0) X.rotate(r.a); const e = R * .3 * wide, er = R * .135;
  for (const s of [-1, 1]) { X.fillStyle = '#fff'; X.beginPath(); X.ellipse(s * e, -R * .12 * flat, er * 1.15, er * 1.35 * Math.max(.5, flat), 0, 0, 7); X.fill(); X.fillStyle = '#14161F'; circle(s * e, -R * .12 * flat + clamp(vy / 14, -.5, .5) * er, er * .68); X.fill(); X.fillStyle = '#fff'; circle(s * e - er * .22, -R * .12 * flat - er * .25, er * .22); X.fill(); }
  X.strokeStyle = '#14161F'; X.fillStyle = '#5A1020'; X.lineWidth = R * .06; X.lineCap = 'round'; X.beginPath();
  if (Math.abs(vy) > 16 || flat < .7) { X.ellipse(0, R * .24 * flat, R * .13, R * .16 * flat, 0, 0, 7); X.fill(); } else if (sad) { X.arc(0, R * .4 * flat, R * .15, Math.PI * 1.15, Math.PI * 1.85); X.stroke(); } else { X.arc(0, R * .14 * flat, R * (happy ? .22 : .16), .15 * Math.PI, .85 * Math.PI); X.stroke(); }
  X.restore();
}
function badge(s, x, y, col, k = 1, size = 40) { X.save(); X.translate(x, y); X.scale(k, k); X.font = `900 ${size}px ${FONT}`; const w = X.measureText(s).width + size * .9, h = size * 1.45; X.fillStyle = 'rgba(0,0,0,.22)'; rrect(-w / 2 + 4, -h / 2 + 6, w, h, h / 2); X.fill(); X.fillStyle = col; rrect(-w / 2, -h / 2, w, h, h / 2); X.fill(); text(s, 0, size * .05, size, '#fff'); X.restore(); }
function frame(f) {
  const rn = RND.slice().reverse().find(q => f >= q.a) || RND[0]; ({ S, BD, OB, REC, CAM, EV } = rn); f = Math.min(f - rn.a, rn.T - 1); drawRound(f);
  if (RND.length > 1 && !S.pist && !S.hs && f >= 100 || RND.length > 1 && RND.indexOf(rn) && f < 45) badge(`ROUND ${RND.indexOf(rn) + 1}/${RND.length}`, W / 2, S.pist || S.hs ? 330 : 1810, '#14161F', f < 45 ? back(f / 9) : 1, 52);
}
function drawRound(f) {
  const t = f / FPS, cam = CAM.length ? CAM[Math.min(f, CAM.length - 1)] : 0, RR = REC[f];
  let shake = 0; for (const e of EV) if ((e.kind === 'press' || e.kind === 'full') && f >= e.f && f < e.f + 10) shake = (10 - f + e.f) * 1.3;
  background(f, cam); X.save(); X.translate(Math.sin(f * 2.1) * shake, -cam + Math.cos(f * 2.7) * shake);
  if (S.jar) { X.fillStyle = 'rgba(255,255,255,.28)'; X.beginPath(); S.jar.forEach((p, i) => i ? X.lineTo(p[0], p[1]) : X.moveTo(p[0], p[1])); X.fill(); X.setLineDash([26, 20]); X.strokeStyle = '#FF2D55'; X.lineWidth = 7; X.beginPath(); X.moveTo(S.jar[0][0] - 60, S.jar[0][1] + 70); X.lineTo(S.jar[S.jar.length - 1][0] + 60, S.jar[0][1] + 70); X.stroke(); X.setLineDash([]); }
  if (S.fin) { for (let i = 0; i < 22; i++) for (let k = 0; k < 2; k++) { X.fillStyle = (i + k) % 2 ? '#fff' : '#14161F'; X.fillRect(20 + i * 47.3, S.fin + k * 34, 48, 34); } }
  solid(OB.filter(o => Math.max(o.y1, o.y2) > cam - 60 && Math.min(o.y1, o.y2) < cam + H + 60).map(o => o.y1 === o.y2 || o.x1 !== o.x2 ? o : { ...o, y1: Math.max(o.y1, cam + (CAM.length ? 250 : 290)), y2: Math.min(o.y2, cam + H + 40) }));
  for (const [x, y, r] of S.pegs || []) if (y > cam - 60 && y < cam + H + 60) disc(x, y, r);
  for (const g of S.spin || []) if (y1ok(g.y, cam)) { const l = []; for (let k = 0; k < g.arms; k++) { const a = g.w * t + k * 2 * Math.PI / g.arms; l.push(seg(g.x, g.y, g.x + g.len * Math.cos(a), g.y + g.len * Math.sin(a), 13)); } solid(l); disc(g.x, g.y, 25); }
  RR.forEach((r, i) => r && r.c[1] > cam - 300 && r.c[1] < cam + H + 300 && drawBody(BD[i], r, f, i));
  for (const g of S.gears || []) { X.save(); X.translate(g.x, g.y); X.rotate(g.ph + g.w * t); X.fillStyle = S.w.ob; X.strokeStyle = S.w.ob; X.lineWidth = 26; X.lineCap = 'round'; for (let k = 0; k < g.teeth; k++) { X.rotate(2 * Math.PI / g.teeth); X.beginPath(); X.moveTo(50, 0); X.lineTo(g.tip - 13, 0); X.stroke(); } circle(0, 0, g.hub); X.fill(); X.fillStyle = S.w.hi; circle(0, 0, g.hub * .62); X.fill(); X.fillStyle = S.w.ob; circle(0, 0, g.hub * .26); X.fill(); X.restore(); }
  if (S.pist) S.pist.forEach((p, i) => { const y = p[f], x = LX[i]; X.fillStyle = S.w.hi; X.fillRect(x - 38, 250, 76, y - 90 - 250); X.fillStyle = 'rgba(0,0,0,.2)'; X.fillRect(x + 10, 250, 28, y - 340); X.fillStyle = S.w.ob; rrect(x - 150, y - 100, 300, 100, 18); X.fill(); X.save(); rrect(x - 150, y - 34, 300, 34, 12); X.clip(); for (let k = -8; k < 14; k++) { X.fillStyle = k % 2 ? '#FFC400' : '#14161F'; X.beginPath(); X.moveTo(x + k * 32 - 60, y); X.lineTo(x + k * 32 - 28, y); X.lineTo(x + k * 32 + 6, y - 36); X.lineTo(x + k * 32 - 26, y - 36); X.fill(); } X.restore(); });
  if (!S.jar) RR.forEach((r, i) => { const b = BD[i]; if (!r) return; const y = Math.min(...r.p.map(p => p[1])) - (S.pist ? 0 : 40); if (S.pist) badge(b.lab, LX[i], FLOOR + 62, b.col); else if (y > cam + 290) badge(b.lab, clamp(r.c[0], 80, 1000), y, b.col, 1, S.fin ? 34 : 40); });
  for (const e of EV) { const k = back((f - e.f) / 9); if (f < e.f) continue;
    if (e.kind === 'pass') badge('MADE IT!', LX[e.i], 330, '#17B35B', k, 46); if (e.kind === 'stuck') badge('STUCK!', LX[e.i], 330, '#E3263B', k, 46);
    if (e.kind === 'spark' && f < e.f + 16) { for (let q = 0; q < 14; q++) { const a = q * .45, d = (f - e.f) * 13; X.fillStyle = q % 2 ? '#FFD400' : '#fff'; circle(LX[0] + Math.cos(a) * d, FLOOR - 236 - Math.abs(Math.sin(a)) * d * .8, 8 - (f - e.f) * .45); X.fill(); } badge('NOPE!', LX[0], 460, '#E3263B', 1, 46); }
    if (e.kind === 'place' && S.fin) { const r = RR[e.i]; if (r) badge(['1st', '2nd', '3rd', '4th', '5th'][e.k - 1], clamp(r.c[0], 80, 1000), r.c[1] + BD[e.i].R + 45, e.k === 1 ? '#FFB800' : '#5B6B88', k, 40); } }
  X.restore();
  const ink = S.w.ink, sc = S.w.dark ? '#0A0612' : '#fff';
  text(S.top[0], W / 2, 125, 88, ink, { stroke: 16, scol: sc, maxw: 1000 }); text(S.top[1], W / 2, 222, 60, '#FF5A00', { stroke: 13, scol: sc, maxw: 1000 });
  if (S.jar) { const n = S.cnt[f], b = clamp(1 - (f % 13) / 8); text(String(n), W / 2, 420, 190 + (EV.length && f > EV[0].f ? 0 : b * 26), '#fff', { stroke: 24, scol: '#14161F' }); if (EV.length && f >= EV[0].f) badge(`${EV[0].n} FIT!`, W / 2, 1040, '#17B35B', back((f - EV[0].f) / 10), 120); }
  if (S.pist) { const c = Math.min(S.lv.length - 1, Math.floor(f / S.cyc)); badge(f < S.cyc * S.lv.length ? `SQUISHED TO ${Math.round(S.lv[c] * 100)}%` : 'POPPED BACK!', W / 2, 1810, f < S.cyc * S.lv.length ? '#14161F' : '#17B35B', 1, 52); }
  else if (S.hs) { const c = Math.min(2, Math.floor(f / S.cyc)); badge('FROM: ' + S.hs[c], W / 2, 1810, ['#2F7BFF', '#FF7A1A', '#E3263B'][c], back((f - c * S.cyc) / 9), 60); }
  else if (S.fin && S.rank.length && f >= BD[S.rank[0]].done + 8) badge(`${BD[S.rank[0]].lab} SOFT WINS!`, W / 2, 330, '#17B35B', back((f - BD[S.rank[0]].done - 8) / 9), 66);
  else if (f < 100 && (RND[0].S === S || f >= 45)) text(S.q, W / 2, 1810, 54, ink, { stroke: 11, scol: sc, maxw: 980, alpha: 1 - ease((f - 80) / 20) });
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
    if (kind === 'pop') osc(ac, d, t, 330 + o.n * 14, 'sine', .4, .09, .003, 0, 720 + o.n * 20);
  }, .42);
}
