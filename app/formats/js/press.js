// Hydraulický lis vs veci (21.12.2026, podľa skúšky 1-hydraulicky-lis). 4 veci za video, každá sa správa podľa druhu:
// jelly (sliz sa roztlačí a odpruží), glass (praskne na črepiny), fruit (praskne a šťava), stack (vrstvy sa rozdrvia).
// Druhy majú farebné obmeny, aby sa videá neopakovali. Názov nápadu môže vymenovať veci („Hydraulic Press vs Jelly, Glass Ball…“).
const FLOOR = 1380, CX = W / 2, CYC = 7.0, T0 = .8, PLATE_H = 120, PLATE_W = 640, TOP = FLOOR - 760;
const ITEMS = {
  'JELLY CUBE': { k: 'jelly', c: ['#8CFFA6', '#0D8C33'] }, 'GUMMY BEAR': { k: 'jelly', c: ['#FF8FA3', '#C2185B'] }, 'PUDDING': { k: 'jelly', c: ['#FFE08A', '#C77800'] },
  'BLUE SLIME': { k: 'jelly', c: ['#8FD3FF', '#1565C0'] }, 'MARSHMALLOW': { k: 'jelly', c: ['#FFFFFF', '#E0D6E8'] },
  'GLASS BALL': { k: 'glass', c: ['#BFEFFF', '#6FB7E8'] }, 'CRYSTAL ORB': { k: 'glass', c: ['#E6C8FF', '#9B59D0'] }, 'ICE BALL': { k: 'glass', c: ['#E8FBFF', '#A6E3F5'] },
  'WATERMELON': { k: 'fruit', c: ['#2E7D32', '#E53950'], stripes: true }, 'ORANGE': { k: 'fruit', c: ['#FF9800', '#FF8A00'] }, 'TOMATO': { k: 'fruit', c: ['#E53935', '#FF3B30'] },
  'COCONUT': { k: 'fruit', c: ['#6D4C41', '#FFFFFF'] }, 'PUMPKIN': { k: 'fruit', c: ['#FF8F00', '#FFB300'], stripes: true },
  '10 CRAYONS': { k: 'stack', c: ['#FF3B5C', '#FF8A00', '#FFC300', '#17D17A', '#00D5FF', '#2F7BFF', '#B45CFF', '#FF5CC8', '#8B5A2B', '#222222'] },
  'CHOCOLATE BARS': { k: 'stack', c: ['#5D3A1A', '#6F4423', '#5D3A1A', '#7A4B27', '#5D3A1A', '#6F4423'] },
  'PANCAKES': { k: 'stack', c: ['#E8B060', '#D9993F', '#E8B060', '#D9993F', '#E8B060', '#D9993F', '#E8B060'] },
  'LEGO BRICKS': { k: 'stack', c: ['#E53935', '#FDD835', '#1E88E5', '#43A047', '#FB8C00', '#E53935', '#1E88E5'] },
};
let WS = ['#1a1c21', '#0a0a0d', '#FFC700'], MODE = 'classic', M;
let S, EV = [], SH = {}, TT, rnd;
function setupClassic(D) {
  rnd = RNG(D.seed || 1); const names = Object.keys(ITEMS), want = [];
  const t = (D.title || '').toUpperCase();
  for (const n of names) if (t.includes(n.replace(/^10 /, '')) && want.length < 4) want.push(n);
  const kinds = new Set(want.map(n => ITEMS[n].k));
  while (want.length < 4) { const n = rnd.pick(names); if (!want.includes(n) && (!kinds.has(ITEMS[n].k) || kinds.size >= 4)) { want.push(n); kinds.add(ITEMS[n].k); } }
  S = { items: want }; TT = T0 + CYC * 4 + 2.2;
  for (let i = 0; i < 4; i++) sfx(T0 + i * CYC + 1.2, 'clank');
  return { frames: Math.round(TT * FPS), fps: FPS, description: `Hydraulic press vs ${want.map(s => s.toLowerCase()).join(', ')}. Which one was the most satisfying?` };
}
function plateY(lt, h0) {
  if (lt < 1.2) return TOP + (FLOOR - h0 - TOP) * ease(lt / 1.2);
  if (lt < 3.4) return FLOOR - h0 + (h0 - 26) * ease((lt - 1.2) / 2.2);
  if (lt < 4.0) return FLOOR - 26;
  if (lt < 5.2) return FLOOR - 26 + (TOP - FLOOR + 26) * ease((lt - 4.0) / 1.2);
  return TOP;
}
function tons(lt, h0, py) { if (lt < 1.2 || lt > 4.2) return 0; return Math.min(150, 150 * Math.pow(Math.max(0, (py - (FLOOR - h0)) / Math.max(1, h0 - 26)), .7) * 1.05); }
function shards(cx, cy, r, cols, n, t0, spd, kind, seed) {
  const g = RNG(seed), p = [];
  for (let i = 0; i < n; i++) { const a = g() * 6.283, d = r * Math.sqrt(g()), v = g.range(.3, 1) * spd, va = g.range(-Math.PI * .95, -Math.PI * .05), sz = g.range(.04, .16) * r;
    const m = g.int(3, 5), pts = Array.from({ length: m }, (_, j) => { const b = j / m * 6.283 + g() * .5; return [sz * g.range(.5, 1) * Math.cos(b), sz * g.range(.5, 1) * Math.sin(b)]; });
    p.push({ x: cx + d * Math.cos(a), y: cy + d * Math.sin(a) * .6, vx: v * Math.cos(va), vy: v * Math.sin(va), rot: g() * 6, vr: g.range(-12, 12), pts, col: cols[i % cols.length], kind, sz }); }
  return { p, t0 };
}
let SN = 0, SHUT = 1;
function drawShards(s, t) {
  const dt = t - s.t0; if (dt < 0) return; const G = 2600; s.id = s.id || ++SN; const kind = s.p[0].kind;
  const q3 = ST.use('sh' + s.id, () => { const g = kind === 'drop' ? new T3.SphereGeometry(1, 14, 10) : kind === 'glass' ? new T3.TetrahedronGeometry(1) : new T3.DodecahedronGeometry(1), m = ST.mat(kind === 'poly' ? 'rubber' : 'candy', '#fff'); if (kind === 'glass') { m.transparent = true; m.opacity = .62; } m.flatShading = kind !== 'drop'; const q = ST.inst(g, m, s.p.length); s.p.forEach((p, i) => ST.tint(q, i, p.col.startsWith('#') ? p.col.slice(0, 7) : '#e9fbff')); return { q }; }).data.q;
  s.p.forEach((q, i) => { const zz = Math.sin(i * 12.9898) * 1.15, vz = Math.sin(i * 78.233) * 2.2, R = q.sz / U * (q.kind === 'drop' ? .62 : .95);
    let x = q.x + q.vx * dt * Math.exp(-dt * .8), y = q.y + q.vy * dt + .5 * G * dt * dt, rot = q.rot + q.vr * dt, k = dt;
    if (y > FLOOR - 4) { const disc = q.vy * q.vy + 2 * G * (FLOOR - 4 - q.y); k = disc > 0 ? Math.abs((-q.vy - Math.sqrt(disc)) / -G) : dt;
      x = q.x + q.vx * k * Math.exp(-k * .8) + q.vx * .08 * (1 - Math.exp(-(dt - k) * 5)); y = FLOOR - 4 - q.sz * .45; rot = q.rot + q.vr * k; }
    const hid = SHUT && y < FLOOR - 30 && Math.abs(x - CX) < 330; ST.put(q3, i, x, y, hid ? 2.05 + Math.abs(zz) * .4 : Math.max(-1.7, zz + vz * k), R, rot, rot * 1.7, rot * .6, q.kind === 'glass' ? R * .5 : q.kind === 'drop' ? R : R * .72); });
}
// dielňa: svetlá stena, oceľový lis s chrómovými stĺpmi
const ROOM = [['#aeb6c6', '#4d5568'], ['#a9e4fb', '#2c86c0'], ['#ffd3e0', '#dd6a99'], ['#d6f5c6', '#58b06a'], ['#ffe3ab', '#ee9440'], ['#b9a6ff', '#4a3796'], ['#f6f8fc', '#a5b4cb']];
function room() { SHUT = MODE === 'classic' || MODE === 'tough'; if (!ST.R) ST.init(); if (!ST.built) { ST.built = 1; const c = ROOM[WORLDS.indexOf(WS)]; ST.reset({ sunk: 2.4, eye: [1.4, 6.5] }); ST.wall(c[0], c[1], -2.6); } ST.begin(); }
const stripes = () => { const t = ST.pic(256, 32, (g, w, h) => { g.fillStyle = '#1b1d22'; g.fillRect(0, 0, w, h); g.fillStyle = WS[2] === '#FFFFFF' ? '#FFC700' : WS[2]; for (let i = -1; i < 5; i++) { g.beginPath(); g.moveTo(i * 64, h); g.lineTo(i * 64 + 32, h); g.lineTo(i * 64 + 64, 0); g.lineTo(i * 64 + 32, 0); g.fill(); } }); t.wrapS = T3.RepeatWrapping; return t; };
function base() { ST.use('base', () => { const st = ST.mat('steel', '#a9b1bf'), b = ST.rbox(8.2, 1.5, 4.4, .12, st); b.position.set(0, py(FLOOR) - .75, 0); const m = ST.mat('candy', '#fff'); m.map = stripes(); m.map.repeat.set(2, 1); const l = ST.add(new T3.Mesh(new T3.BoxGeometry(8, .34, .06), m)); l.position.set(0, py(FLOOR) - .55, 2.21); const f = ST.rbox(30, 6, 6, .1, ST.mat('concrete', '#8f96a3')); f.position.set(0, py(FLOOR) - 4.5, .4); }); }
function bg() { room(); base(); ST.use('frame', () => { const c = ST.mat('chrome', '#e8edf5'); for (const s of [-1, 1]) { const t = ST.tube(.3, .3, 12, c); t.position.set(s * 3.75, py(FLOOR) + 5.9, -1.5); } const b = ST.rbox(9.2, 1.25, 3, .14, ST.mat('steel', '#7d8798')); b.position.set(0, py(420), -.9); }); }
function plate(y) {
  const g = ST.use('press', () => { const st = ST.mat('steel', '#98a2b3'), p = ST.rbox(PLATE_W / U, .95, 3.7, .1, st); p.position.y = .475; const m = ST.mat('candy', '#fff'); m.map = stripes(); m.map.repeat.set(1.6, 1); const l = ST.add(new T3.Mesh(new T3.BoxGeometry(PLATE_W / U - .2, .28, .06), m)); l.position.set(0, .45, 1.86); const c = ST.tube(1.15, 1.35, .5, st); c.position.y = 1.18; const r = ST.tube(.62, .62, 12, ST.mat('chrome', '#f2f5fb')); r.position.y = 7.3; });
  ST.at(g, CX, y, 0);
}
const H0 = { jelly: 300, glass: 300, fruit: 320, stack: 300 };
function item(name, lt, py, t, idx) {
  const it = ITEMS[name], gap = FLOOR - py, C = it.c;
  if (it.k === 'jelly') {
    const h0 = 300, A = h0 * 300; let h;
    if (lt < 4.0) h = Math.min(h0, gap); else { const k = lt - 4.0; h = k < 3 ? h0 - (h0 - 26) * Math.exp(-k * 4) * Math.cos(k * 14) : h0; h = Math.max(26, Math.min(gap, h)); }
    const wob = lt > 1.2 && lt < 4 ? 1 + .06 * Math.sin(lt * 18) * Math.exp(-(lt - 1.2) * 2) : 1;
    h = Math.max(20, h); let w = A / h * wob; if (w > 760) w = 760 + (w - 760) * .1; const X1 = w / 300, Z1 = Math.min(1.45, Math.sqrt(X1));
    const g = ST.use('j' + idx, () => jellyThing(name, C)); ST.at(g, CX, FLOOR, 0, 0, X1, h / 300, Z1); if (lt > 6.2) g.visible = false;
    if (lt > 1.2 && lt < 3.4 && !SH['sq' + idx]) { SH['sq' + idx] = 1; sfx(t, 'squish'); }
    if (lt > 4.0 && !SH['bo' + idx]) { SH['bo' + idx] = 1; for (let k = 0; k < 4; k++) sfx(t + k * .22, 'boing', { k }); }
    return;
  }
  if (it.k === 'glass') {
    const r = 150, brk = 1.45, cy = FLOOR - r;
    if (lt < brk) { const g = ST.use('g' + idx, () => { const m = ST.mat('glass', C[0]); m.opacity = .34; const a = ST.ball(1.5, m, 64); a.position.y = 1.5; const n = ST.mat('candy', C[1]), b = ST.ball(.5, n); b.position.y = 1.5; const k = ST.ball(1.32, ST.mat('glass', C[1]), 40); k.position.y = 1.5; }); ST.at(g, CX + (lt > 1.2 ? Math.sin(t * 90) * 4 : 0), FLOOR); }
    else { if (!SH[idx]) { SH[idx] = [shards(CX, cy, r, [C[0], '#e6ffff', C[1]], 260, t, 1300, 'glass', 7 + idx)]; sfx(t, 'shatter'); } if (lt < 6.2) SH[idx].forEach(s => drawShards(s, t)); }
    return;
  }
  if (it.k === 'fruit') {
    const rx = 190, ry = 160, brk = 2.3, juice = name === 'COCONUT' ? '#F5F5F0' : name === 'ORANGE' ? '#FF9F1C' : name === 'PUMPKIN' ? '#FFB74D' : '#E53950';
    if (lt < brk) { const sq = Math.max(1, Math.min(2 * ry, gap)) / (2 * ry); thing3(name, CX, FLOOR, ry, sq); }
    else {
      if (!SH[idx]) { SH[idx] = [shards(CX, FLOOR - 40, rx * .8, [juice, C[1], juice], 160, t, 1500, 'poly', 11 + idx), shards(CX, FLOOR - 40, rx * .8, [C[0], '#F0F4D0'], 60, t, 1100, 'poly', 12 + idx), shards(CX, FLOOR - 30, rx, [juice], 200, t, 1700, 'drop', 13 + idx)]; SH[idx][2].p.forEach(q => q.sz *= .7); sfx(t, 'splat'); }
      if (lt < 6.2) { puddle(juice, t - SH[idx][0].t0); SH[idx].forEach(s => drawShards(s, t)); }
    }
    return;
  }
  // stack
  const n = C.length, h0 = 300, h = lt < 3.4 ? Math.max(26, Math.min(h0, gap)) : 26, k = h < h0 ? 1 - (h - 26) / (h0 - 26) : 0, each = h / n, jag = RNG(31 + idx);
  if (lt < 6.2 && k < .97) { const g = ST.use('st' + idx, () => stackThing(name, C)); ST.at(g, CX, FLOOR, 0, 0, 1 + k * .55, h / h0, 1 + k * .3); }
  if (k > .35 && !SH[idx]) { SH[idx] = [shards(CX, FLOOR - 40, 300, C, 220, t, 900, 'poly', 21 + idx)]; sfx(t, 'crunch'); }
  if (SH[idx] && lt < 6.2) SH[idx].forEach(s => drawShards(s, t));
}
function frameClassic(f) {
  const t = f / FPS; bg();
  const idx = Math.min(3, Math.floor(Math.max(0, t - T0) / CYC)); let lt = Math.max(0, t - T0 - idx * CYC);
  const name = S.items[idx], kind = ITEMS[name].k; let py = t >= T0 ? plateY(lt, H0[kind]) : TOP;
  const end = t > T0 + CYC * 4; if (end) { py = TOP; lt = 6.5; }
  item(name, lt, py, t, idx);
  plate(py);
  const tn = end ? 0 : tons(lt, H0[kind], py);
  X.fillStyle = 'rgba(0,0,0,.6)'; rrect(60, 1620, 960, 170, 30); X.fill();
  text(tn.toFixed(1), 322, 1705, 84, '#FFC300', { align: 'right' }); text('TONS', 350, 1705, 60, 'rgba(255,255,255,.9)', { align: 'left' });
  X.fillStyle = 'rgba(255,255,255,.15)'; rrect(560, 1680, 420, 50, 25); X.fill();
  X.fillStyle = tn > 100 ? '#FF3B30' : '#FFC300'; rrect(560, 1680, Math.max(50, 420 * tn / 150), 50, 25); X.fill();
  heads('HYDRAULIC PRESS', 'vs ' + name);
  if (end) { const k = ease((t - T0 - CYC * 4) / .5); text('Which one was', W / 2, 820, 80, `rgba(255,255,255,${k})`, { stroke: 12, scol: `rgba(0,0,0,${k})` }); text('most satisfying?', W / 2, 920, 80, `rgba(255,255,255,${k})`, { stroke: 12, scol: `rgba(0,0,0,${k})` }); }
}
function soundAll() {
  // frame() pridáva zvuky počas kreslenia; prehratie všetkých snímok raz dopredu ich zaistí aj pri prvom volaní
  if (!S.pre) { S.pre = 1; S.dry = 1; for (let f = 0; f < TT * FPS; f += 2) frame(f); S.dry = 0; }
  return renderSound(TT, { bpm: 90, key: 45, prog: [[0, 3, 7], [0, 3, 7], [-4, 0, 3], [-2, 2, 5]] }, (ac, d, t, kind, o) => {
    if (kind === 'clank') { osc(ac, d, t, 180, 'triangle', .5, .5, .002); osc(ac, d, t, 432, 'sine', .25, .4, .002); osc(ac, d, t, 702, 'sine', .15, .3, .002); }
    if (kind === 'squish') { nz(ac, d, t, 2.2, .35, 'lowpass', 600, 6, .2, 0, 200); }
    if (kind === 'boing') osc(ac, d, t, 140 - o.k * 15, 'sine', .5 * Math.pow(.7, o.k), .35, .005, 0, 90);
    if (kind === 'shatter') { nz(ac, d, t, 1.2, .9, 'highpass', 2500); osc(ac, d, t, 80, 'sine', .8, .5, .002, 0, 40); for (let j = 0; j < 30; j++) osc(ac, d, t + Math.random() * .6, 3000 + Math.random() * 4000, 'sine', .1, .15, .001, Math.random() - .5); }
    if (kind === 'splat') { nz(ac, d, t, .9, 1, 'lowpass', 900, 1, .002, 0, 200); osc(ac, d, t, 70, 'sine', .9, .4, .002, 0, 35); for (let j = 0; j < 20; j++) nz(ac, d, t + .2 + Math.random() * .8, .05, .3, 'lowpass', 1200); }
    if (kind === 'crunch') for (let j = 0; j < 60; j++) nz(ac, d, t + Math.random() * 1.6, .03, .2 + Math.random() * .5, 'highpass', 2500, .7, .0005, Math.random() - .5);
  }, .35);
}

// ---------- 28.12.2026: štyri rôzne stroje (Oliver: „veľa sa to opakuje“) ----------
// classic = lis a 4 veci, tough = čo vydrží lis (od vajíčka po diamant), shred = drvič, weights = padajúce závažia
const WORLDS = [['#1a1c21', '#0a0a0d', '#FFC700'], ['#5BC0EB', '#1B5E8C', '#FF3B5C'], ['#FFB4C8', '#C2437A', '#FFFFFF'], ['#C5F0B0', '#3E8E4B', '#FF8A00'], ['#FFD98A', '#D9772B', '#2F2A6B'], ['#3B2A6B', '#130A2E', '#3CF2C2'], ['#F3F5F9', '#A9B6C9', '#E3263B']];
const THINGS = {   // farba, druh kresby, tony na rozdrvenie
  EGG: ['#FFE9CC', 'oval', 1, ['#FFE9CC', '#FFC400', '#FFFFFF']], TOMATO: ['#E53935', 'round', 1, ['#E53935', '#FF6B5B', '#B71C1C']], 'SODA CAN': ['#E3263B', 'can', 2, ['#E3263B', '#D7DEE8', '#8B4A2B']],
  APPLE: ['#7CC142', 'round', 3, ['#7CC142', '#FFF6D8', '#4E8C22']], 'LIGHT BULB': ['#FFF3A6', 'bulb', 1, ['#FFF9D6', '#C8D2DE', '#FFF3A6']], 'RUBBER DUCK': ['#FFD21F', 'duck', 4, ['#FFD21F', '#FF8A00', '#FFE97A']],
  WATERMELON: ['#2E8B3D', 'melon', 5, ['#2E8B3D', '#FF4D5E', '#FF4D5E', '#1A1A1A']], COCONUT: ['#7A4E2D', 'round', 9, ['#7A4E2D', '#FFFFFF', '#5A381F']], BRICK: ['#C0522F', 'box', 25, ['#C0522F', '#DE7A54', '#8E3719']],
  PHONE: ['#22252E', 'phone', 12, ['#22252E', '#6EC7FF', '#C8D2DE']], 'TOY CAR': ['#2F7BFF', 'car', 14, ['#2F7BFF', '#1A1A1A', '#FFD21F']], 'WOOD LOG': ['#A9713F', 'log', 30, ['#A9713F', '#E2B77F', '#6E4522']],
  'BOWLING BALL': ['#3B2F8F', 'round', 45, ['#3B2F8F', '#6D5FE0', '#1C1650']], 'CONCRETE BLOCK': ['#9AA3AE', 'box', 60, ['#9AA3AE', '#C9D0D8', '#6E7681']], 'SAFE': ['#54606E', 'safe', 90, ['#54606E', '#FFD21F', '#2B323B']],
  'DONUT TOWER': ['#FF7FB5', 'donuts', 3, ['#FF7FB5', '#D99A54', '#7BDFFF', '#FFF']], 'GOLD BAR': ['#FFC928', 'bar', 70, ['#FFC928', '#FFE58A', '#C48A00']],
};
const HARD = { DIAMOND: '#BDF3FF', 'TITANIUM BALL': '#CBD3DF', 'STEEL CUBE': '#8E99A8', ANVIL: '#3C434E' };
const stripeMap = (a, b, n) => ST.pic(512, 256, (g, w, h) => { g.fillStyle = a; g.fillRect(0, 0, w, h); g.strokeStyle = b; g.lineWidth = w / n * .36; for (let i = 0; i < n; i++) { g.beginPath(); for (let y = 0; y <= h; y += 6) g.lineTo((i + .5) * w / n + Math.sin(y * .11 + i * 2) * 5 + Math.sin(y * .31 + i) * 3, y); g.stroke(); } });
function puddle(col, dt) { const k = Math.min(1, dt / .6), g = ST.use('pud' + col, () => { const p = ST.tube(1, 1.03, .05, ST.mat('candy', col), 60); p.position.y = .03; }); ST.at(g, CX, FLOOR, 0, 0, 3.4 * k + .01, 1, 1.9 * k + .01); }
function jellyThing(n, C) {
  const m = ST.mat('jelly', C[1]); m.color.lerp(new T3.Color(C[0]), .45); const b = (r, x, y, z, a = 1, q = 1) => { const o = ST.ball(r, m); o.position.set(x, y, z); o.scale.set(a, q, 1); return o; };
  if (n === 'GUMMY BEAR') { b(.82, 0, .95, 0, 1, 1.05); b(.62, 0, 2.1, .1); for (const s of [-1, 1]) { b(.24, s * .46, 2.68, 0); b(.33, s * .82, 1.35, .35, 1.1, .8); b(.42, s * .5, .4, .5, 1, .9); } const k = ST.mat('candy', '#5a0d25'); for (const s of [-1, 1]) { const e = ST.ball(.07, k, 14); e.position.set(s * .22, 2.24, .66); } const o = ST.ball(.09, k, 14); o.position.set(0, 2.04, .74); }
  else if (n === 'PUDDING') { ST.lathe([[0, 0], [1.5, 0], [1.55, .15], [1.05, 2.35], [.9, 2.5], [0, 2.5]], m); ST.lathe([[0, 2.75], [.95, 2.72], [1.12, 2.4], [1.22, 1.9], [1.1, 1.95], [1, 2.4], [0, 2.45]], ST.mat('candy', '#8a3d0c')); }
  else if (n === 'MARSHMALLOW') { const q = ST.mat('', '#fff8fb'); q.roughness = .7; ST.lathe([[0, 0], [1.1, 0], [1.3, .1], [1.4, .35], [1.4, 2.65], [1.3, 2.9], [1.1, 3], [0, 3]], q); }
  else if (n === 'BLUE SLIME') { ST.lathe([[0, 0], [1.55, 0], [1.62, .25], [1.5, 1], [1.2, 1.9], [.75, 2.6], [.3, 2.95], [0, 3]], m); for (const s of [-1, 1]) { const e = ST.ball(.24, ST.mat('candy', '#fff'), 20); e.position.set(s * .42, 1.75, 1.12); const q = ST.ball(.12, ST.mat('candy', '#111'), 16); q.position.set(s * .42, 1.75, 1.32); } }
  else { const o = ST.rbox(3, 3, 3, .32, m); o.position.y = 1.5; }
}
function stackThing(n, C) {
  const N = C.length, e = 3 / N; C.forEach((c, i) => { const y = e * (i + .5);
    if (n === '10 CRAYONS') { const g = ST.tube(e * .48, e * .48, 3.4, ST.mat('rubber', c), 20); g.rotation.z = Math.PI / 2; g.position.set(-.2, y, .5); const t = ST.tube(.03, e * .42, .5, ST.mat('rubber', c), 20); t.rotation.z = -Math.PI / 2; t.position.set(1.75, y, .5); const b = ST.tube(e * .5, e * .5, 2, ST.mat('', '#f4efe2'), 20); b.rotation.z = Math.PI / 2; b.position.set(-.3, y, .5); }
    else if (n === 'PANCAKES') { const g = ST.lathe([[0, -e * .48], [1.7, -e * .45], [1.9, -e * .1], [1.88, e * .2], [1.7, e * .46], [0, e * .48]], ST.mat('rubber', c)); g.position.set(Math.sin(i * 5) * .1, y, 0); if (i === N - 1) { const b = ST.rbox(.7, .22, .7, .05, ST.mat('candy', '#ffe36b')); b.position.y = 3.1; const s = ST.tube(1.2, 1.25, .06, ST.mat('candy', '#b8560e')); s.position.y = 3.01; } }
    else if (n === 'LEGO BRICKS') { const m = ST.mat('candy', c), g = ST.rbox(3.6, e * .98, 1.8, .03, m); g.position.y = y; for (let k = 0; k < 4; k++) for (const z of [-.45, .45]) { const s = ST.tube(.26, .26, .14, m, 24); s.position.set((k - 1.5) * .9, y + e * .55, z); } }
    else { const m = ST.mat('candy', c), g = ST.rbox(3.8, e * .9, 2, .06, m); g.position.y = y; for (let k = 0; k < 5; k++) { const s = ST.rbox(.6, e * .5, .1, .03, m); s.position.set((k - 2) * .74, y, 1.02); } } }); 
}
// vec stojí na y = 0, výška podľa hgt; r = 1 jednotka
function build(n) {
  const col = HARD[n] || (THINGS[n] || [])[0], cy = (m, r1, r2, h, y) => { const q = ST.tube(r1, r2, h, m); q.position.y = y; return q; }, sp = (m, r, x, y, z, a = 1, b = 1, c = 1) => { const q = ST.ball(r, m, 48); q.position.set(x, y, z); q.scale.set(a, b, c); return q; }, bx = (m, w, h, d, x, y, z, bv = .06) => { const q = ST.rbox(w, h, d, bv, m); q.position.set(x, y, z); return q; }, M_ = (a, b) => ST.mat(a, b);
  const leaf = (y, c = '#2E7D32') => { const m = M_('rubber', c); for (let i = 0; i < 6; i++) { const a = i * 1.047, q = sp(m, .24, Math.cos(a) * .24, y, Math.sin(a) * .24, 1.2, .16, .5); q.rotation.y = -a; } cy(m, .035, .05, .26, y + .12); };
  if (n === 'EGG') { const p = []; for (let i = 0; i <= 26; i++) { const a = -Math.PI / 2 + i / 26 * Math.PI, y = Math.sin(a); p.push([Math.cos(a) * .78 * (1 - .13 * y), 1 + y]); } ST.lathe(p, M_('candy', col)); }
  else if (n === 'TOMATO' || n === 'APPLE') { const p = []; for (let i = 0; i <= 30; i++) { const a = i / 30 * Math.PI, d = 1 - .16 * Math.pow(Math.max(0, -Math.cos(a)), 8) - .2 * Math.pow(Math.max(0, Math.cos(a)), 10); p.unshift([Math.sin(a) * 1.02, 1 + Math.cos(a) * d * (n === 'TOMATO' ? .9 : .98)]); } ST.lathe(p, M_('candy', col)); if (n === 'TOMATO') leaf(1.76); else { cy(M_('wood', '#6b4522'), .04, .05, .5, 1.95); const l = sp(M_('rubber', '#3f9a3a'), .28, .26, 2.05, 0, 1, .2, .5); l.rotation.z = .5; } }
  else if (n === 'ORANGE') { const m = M_('rubber', '#ff8f12'); m.bumpMap = ST.noise('concrete'); m.bumpScale = 1.5; sp(m, 1, 0, 1, 0); leaf(1.98); }
  else if (n === 'WATERMELON') { const m = M_('candy', '#fff'); m.map = stripeMap('#58b84f', '#1d6b33', 10); sp(m, 1, 0, 1, 0, 1.12, 1, 1); }
  else if (n === 'PUMPKIN') { const m = M_('candy', '#ff8a1f'); for (let i = 0; i < 9; i++) { const a = i / 9 * 6.283; sp(m, .62, Math.cos(a) * .5, .92, Math.sin(a) * .5, 1, 1.45, 1); } cy(M_('wood', '#5a7a35'), .1, .17, .45, 1.95); }
  else if (n === 'COCONUT') { const m = M_('wood', '#8a5a36'); m.roughness = .95; m.clearcoat = 0; m.bumpMap = ST.noise('wood'); m.bumpScale = 4; sp(m, 1, 0, 1, 0); const k = M_('', '#2c1a10'); for (const [a, b] of [[-.2, 1.5], [.2, 1.5], [0, 1.22]]) sp(k, .1, a, b, .87); }
  else if (n === 'BOWLING BALL') { const m = M_('candy', '#4936c9'); m.map = ST.noise('marble'); sp(m, 1, 0, 1, 0); const k = M_('', '#0c0a22'); for (const [a, b] of [[.1, 1.45], [.36, 1.4], [.24, 1.2]]) { const z = Math.sqrt(1 - a * a - (b - 1) ** 2); sp(k, .095, a, b, z, 1, 1, .4); } }
  else if (n === 'TITANIUM BALL') sp(M_('chrome', '#dfe6ef'), 1, 0, 1, 0);
  else if (n === 'SODA CAN') { const al = M_('chrome', '#e6ebf2'), m = M_('steel', '#fff'); m.metalness = .55; m.roughness = .25; m.map = ST.pic(1024, 512, (g, w, h) => { g.fillStyle = '#e3263b'; g.fillRect(0, 0, w, h); g.fillStyle = '#fff'; for (let i = 0; i < 2; i++) { g.save(); g.translate(w * (.25 + i * .5), h / 2); g.font = '900 150px Inter, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('FIZZ', 0, 0); g.restore(); } g.globalAlpha = .9; g.beginPath(); for (let x = 0; x <= w; x += 8) g.lineTo(x, h * .8 + Math.sin(x / w * 12.566) * 22); for (let x = w; x >= 0; x -= 8) g.lineTo(x, h * .88 + Math.sin(x / w * 12.566) * 22); g.fill(); }); const b = cy(m, .62, .62, 1.56, 1); b.rotation.y = -Math.PI / 2; ST.lathe([[.62, 1.78], [.5, 1.97], [.47, 2], [.44, 1.94], [0, 1.94]], al); ST.lathe([[0, .03], [.46, 0], [.5, .03], [.62, .22]], al); }
  else if (n === 'LIGHT BULB') { const g = M_('glass', '#fff6c9'); g.opacity = .42; ST.lathe([[.3, .56], [.34, .72], [.62, 1], [.74, 1.3], [.66, 1.68], [.4, 1.92], [0, 2]], g); const s = M_('steel', '#c3cbd6'); for (let i = 0; i < 4; i++) cy(s, .29, .32, .12, .12 + i * .13); const f = new T3.MeshBasicMaterial({ color: '#ffb52e' }); const t = ST.add(new T3.Mesh(new T3.TorusKnotGeometry(.16, .025, 60, 8, 1, 6), f)); t.position.y = 1.3; }
  else if (n === 'RUBBER DUCK') { const m = M_('candy', '#ffce12'), o = M_('candy', '#ff7a00'), k = M_('candy', '#111'); sp(m, 1, 0, .62, 0, 1.02, .62, .8); sp(m, .52, .36, 1.42, 0); const t = sp(m, .3, -.9, .95, 0, 1, .8, .7); t.rotation.z = .7; sp(m, .5, -.1, .72, .55, 1, .6, .5); sp(o, .22, .9, 1.36, 0, 1.2, .5, 1.1); for (const z of [-1, 1]) sp(k, .075, .66, 1.56, z * .32); sp(k, .075, .55, 1.58, .44); }
  else if (n === 'PHONE') { bx(M_('steel', '#3a3f4c'), 1.1, 2, .16, 0, 1, 0, .05); const m = M_('candy', '#fff'); m.map = ST.pic(256, 512, (g, w, h) => { const q = g.createLinearGradient(0, 0, w, h); q.addColorStop(0, '#5fd0ff'); q.addColorStop(1, '#7a4bff'); g.fillStyle = q; g.fillRect(0, 0, w, h); g.fillStyle = '#ffffffdd'; for (let i = 0; i < 12; i++) { g.beginPath(); g.roundRect(24 + (i % 3) * 75, 60 + (i / 3 | 0) * 84, 58, 58, 14); g.fill(); } }); m.emissive = new T3.Color('#fff'); m.emissiveMap = m.map; m.emissiveIntensity = .45; const s = ST.add(new T3.Mesh(new T3.PlaneGeometry(.98, 1.86), m)); s.position.set(0, 1, .09); }
  else if (n === 'TOY CAR') { const m = M_('candy', col), k = M_('rubber', '#17181d'), c = M_('chrome', '#e8ecf3'), w = M_('candy', '#bfe8ff'); bx(m, 2.3, .55, 1.1, 0, .52, 0, .16); bx(w, 1.2, .52, .92, -.05, 1, 0, .12); bx(m, 1, .1, .86, -.05, 1.28, 0, .04); for (const x of [-.65, .65]) for (const z of [-.5, .5]) { const q = ST.tube(.28, .28, .24, k, 28); q.rotation.x = Math.PI / 2; q.position.set(x, .28, z); const h = ST.tube(.13, .13, .26, c, 20); h.rotation.x = Math.PI / 2; h.position.set(x, .28, z); } sp(M_('candy', '#fff6b0'), .1, 1.13, .58, .32); }
  else if (n === 'WOOD LOG') { const q = ST.tube(.55, .55, 2.3, M_('wood', '#8a5a33')); q.rotation.z = Math.PI / 2; q.position.y = .55; const m = M_('', '#fff'); m.map = ST.pic(256, 256, (g) => { g.fillStyle = '#e8c08a'; g.fillRect(0, 0, 256, 256); g.strokeStyle = '#b07a42'; g.lineWidth = 5; for (let r = 14; r < 128; r += 17) { g.beginPath(); g.arc(128, 128, r, 0, 7); g.stroke(); } }); for (const s of [-1, 1]) { const e = ST.add(new T3.Mesh(new T3.CircleGeometry(.53, 40), m)); e.position.set(s * 1.155, .55, 0); e.rotation.y = s * Math.PI / 2; } }
  else if (n === 'DONUT TOWER') ['#FF7FB5', '#7BDFFF', '#FFE36B', '#9B6BFF'].forEach((c, i) => { const y = .25 + i * .49, d = ST.add(new T3.Mesh(new T3.TorusGeometry(.56, .27, 20, 44), M_('rubber', '#d9964c'))); d.rotation.x = Math.PI / 2; d.position.y = y; const f = ST.add(new T3.Mesh(new T3.TorusGeometry(.56, .275, 20, 44), M_('candy', c))); f.rotation.x = Math.PI / 2; f.position.y = y + .05; f.scale.set(1, 1, .86); for (let k = 0; k < 16; k++) { const a = k * .39 + i, s = bx(M_('candy', ['#fff', '#FF3B5C', '#2F7BFF', '#17D17A'][k % 4]), .13, .04, .04, Math.cos(a) * .72, y + .22, Math.sin(a) * .72, .01); s.rotation.y = k; } });
  else if (n === 'GOLD BAR') { ST.plate([[-1.13, .02], [1.13, .02], [.85, .78], [-.85, .78]], 1.1, .04, M_('gold')); const m = M_('gold'); bx(m, .9, .34, .06, 0, .4, .56, .02); }
  else if (n === 'SAFE') { const m = M_('steel', '#5d6b7d'), c = M_('chrome', '#e8ecf3'); bx(m, 1.9, 1.9, 1.7, 0, .95, 0, .1); bx(M_('steel', '#8494a8'), 1.5, 1.5, .12, 0, .95, .88, .05); const d = ST.tube(.3, .3, .16, M_('gold'), 40); d.rotation.x = Math.PI / 2; d.position.set(0, .95, 1); for (let i = 0; i < 4; i++) { const b = ST.tube(.045, .045, .9, c, 14); b.rotation.z = i * Math.PI / 4 + .3; b.position.set(0, .95, 1.08); } }
  else if (n === 'DIAMOND') { const m = M_('candy', '#8fe6ff'); m.flatShading = true; m.roughness = .02; m.metalness = .15; m.transparent = true; m.opacity = .88; const q = ST.lathe([[0, 0], [1, 1.15], [.58, 1.7], [0, 1.7]], m, 8); q.rotation.y = .39; }
  else if (n === 'ANVIL') { const m = M_('steel', '#596273'); bx(m, 1.6, .4, 1.2, 0, .2, 0, .08); bx(m, .8, .6, .7, 0, .66, 0, .08); bx(m, 1.9, .5, .9, .1, 1.15, 0, .06); const h = ST.tube(.04, .25, .7, m, 24); h.rotation.z = Math.PI / 2; h.position.set(-1.15, 1.18, 0); }
  else if (n === 'BRICK') { const m = M_('concrete', '#d9683f'); bx(m, 2.5, 1.1, 1.2, 0, .55, 0, .05); for (const x of [-.7, 0, .7]) { const k = ST.tube(.2, .2, .04, M_('', '#5e2411'), 30); k.position.set(x, 1.1, 0); } }
  else if (n === 'STEEL CUBE') bx(M_('steel', '#b7c1cf'), 1.8, 1.8, 1.8, 0, .9, 0, .08);
  else { const m = M_('concrete', '#c5ccd6'); bx(m, 2, 1.8, 1.3, 0, .9, 0, .05); for (const x of [-.48, .48]) bx(M_('', '#4f5662'), .62, 1.2, .1, x, .9, .64, .03); }
}
function thing(n, x, y, r, sq = 1, rot = 0) { const g = ST.use('t' + n, () => build(n)), k = r / U, w = k / Math.sqrt(Math.max(.2, sq)); ST.at(g, x, y, 0, rot, w, k * sq, Math.min(w, 1.95)); g.rotation.y = { 'WOOD LOG': -.5, 'TOY CAR': -.42, SAFE: -.35, 'STEEL CUBE': -.5, 'CONCRETE BLOCK': -.3, BRICK: -.35, 'GOLD BAR': -.4, PHONE: -.3, 'RUBBER DUCK': -.35 }[n] || 0; return g; }
const thing3 = thing;
const hgt = (n, r) => r * ({ BRICK: 1.1, PHONE: 2, 'RUBBER DUCK': 1.92, 'TOY CAR': 1.35, 'WOOD LOG': 1.1, 'GOLD BAR': .8, SAFE: 1.9, DIAMOND: 1.7, ANVIL: 1.4, 'STEEL CUBE': 1.8, 'CONCRETE BLOCK': 1.8 }[n] || 2);
const nice = s => s.toLowerCase().replace(/\b\w/g, c => c.toUpperCase());
function boom(n, x, y, r, t, spd, seed) { const c = THINGS[n][3]; return [shards(x, y, r, c, 170, t, spd, 'poly', seed), shards(x, y, r, [c[1], c[0]], 130, t, spd * 1.2, 'drop', seed + 1)]; }
function heads(a, b, col = '#FFE36B') { text(a, W / 2, 175, 88, '#fff', { stroke: 16, maxw: 900 }); text(b, W / 2, 280, 66, col, { stroke: 14, maxw: 860 }); }
// --- tough: rebrík od najmäkšieho, posledný lis zastaví ---
const TOUGH = {
  setup(D) { const all = Object.keys(THINGS).sort((a, b) => THINGS[a][2] - THINGS[b][2]), lo = all.filter(n => THINGS[n][2] <= 4), mid = all.filter(n => THINGS[n][2] > 4 && THINGS[n][2] < 40), hi = all.filter(n => THINGS[n][2] >= 40), l = [rnd.pick(lo)]; while (l.length < 3) { const n = rnd.pick(mid); if (!l.includes(n)) l.push(n); } l.push(rnd.pick(hi)); l.sort((a, b) => THINGS[a][2] - THINGS[b][2]); l.push(rnd.pick(Object.keys(HARD)));
    M = { l, cy: 5.2, sh: {} }; TT = l.length * M.cy + 2.4; l.forEach((n, i) => { const t = i * M.cy; sfx(t + 1.1, 'clank'); if (i < 4) sfx(t + 2.4, { BRICK: 'crunch', 'CONCRETE BLOCK': 'crunch', 'WOOD LOG': 'crunch', 'LIGHT BULB': 'shatter', PHONE: 'shatter' }[n] || (THINGS[n][2] > 20 ? 'crunch' : 'splat')); else { sfx(t + 1.6, 'squish'); sfx(t + 3.6, 'clank'); sfx(t + 3.65, 'shatter'); } });
    return { title: `What Can Stop a Hydraulic Press? ${nice(l[0])} to ${nice(l[4])}`, description: `Hydraulic press vs ${l.map(nice).join(', ')}. Which one stops it?` }; },
  frame(f) { const t = f / FPS, i = Math.min(4, Math.floor(t / M.cy)), lt = t - i * M.cy, n = M.l[i], r = 165, h = hgt(n, r), hard = i === 4; bg(); let py, tn = 0; const need = hard ? 150 : THINGS[n][2];
    if (lt < 1.1) py = TOP + (FLOOR - h - TOP) * ease(lt / 1.1); else if (lt < 2.4) { py = FLOOR - h * (hard ? 1 : 1 - .14 * (lt - 1.1) / 1.3); tn = need * ease((lt - 1.1) / 1.3); } else if (hard) { py = lt < 3.6 ? FLOOR - h : Math.max(TOP, FLOOR - h - (lt - 3.6) * 1400); tn = lt < 3.6 ? 150 : 0; } else { py = lt < 3.4 ? FLOOR - 30 : FLOOR - 30 + (TOP - FLOOR + 30) * ease((lt - 3.4) / 1); tn = lt < 3.4 ? need : 0; }
    const sk = hard && lt > 1.6 && lt < 3.6 ? 5 * Math.sin(f * 2.4) : 0; 
    if (hard) thing(n, CX, FLOOR, r); else if (lt < 2.4) thing(n, CX, FLOOR, r, Math.min(1, (FLOOR - py) / h)); else { if (!M.sh[i]) M.sh[i] = boom(n, CX, FLOOR - 60, r, t, 1500, 40 + i); M.sh[i].forEach(s => drawShards(s, t)); }
    plate(py); SHK = sk; if (hard && lt > 3.6) { if (!M.sh.p) M.sh.p = [shards(CX, FLOOR - h - 60, 300, ['#737880', '#b3b8c2', WS[2]], 160, i * M.cy + 3.6, 1500, 'poly', 9)]; M.sh.p.forEach(s => drawShards(s, t)); }
    heads('WHAT CAN STOP IT?', n); X.fillStyle = 'rgba(0,0,0,.6)'; rrect(60, 1610, 960, 120, 30); X.fill(); text(tn.toFixed(1) + ' TONS', W / 2, 1670, 84, '#FFC300', { stroke: 10 });
    for (let k = 0; k < 5; k++) { const done = k < i || (k === i && lt > 2.4 && !hard); X.fillStyle = done ? '#E3263B' : k === i ? '#FFC300' : 'rgba(0,0,0,.35)'; circle(W / 2 + (k - 2) * 110, 1795, 38); X.fill(); text(done ? '✕' : k === 4 && hard && lt > 3.6 ? '★' : String(k + 1), W / 2 + (k - 2) * 110, 1797, 46, '#fff'); }
    if (!hard && lt > 2.5 && lt < 3.8) text('CRUSHED!', CX, 900, 130, '#FF3B4E', { stroke: 20, scol: '#fff' }); if (hard && lt > 3.7) { const s = back((lt - 3.7) / .4); X.save(); X.translate(CX, 760); X.scale(s, s); text(n, 0, -70, 130, '#fff', { stroke: 20, maxw: 960 }); text('WINS!', 0, 80, 150, '#17D17A', { stroke: 20 }); X.restore(); } },
};
// --- shred: dva valce so zubami, veci padajú zhora ---
const SHRED = {
  setup(D) { const l = []; while (l.length < 5) { const n = rnd.pick(Object.keys(THINGS).filter(k => THINGS[k][2] < 40)); if (!l.includes(n)) l.push(n); } M = { l, cy: 5.4, sh: {}, chips: [], hue: rnd.int(0, 5) }; TT = 5 * M.cy + 1.4; const g = RNG(D.seed + 3);
    l.forEach((n, i) => { const t0 = i * M.cy, c = THINGS[n][3]; sfx(t0 + .75, 'clank'); for (let k = 0; k < 9; k++) sfx(t0 + 1 + k * .27, k % 3 ? 'crunch' : 'squish'); for (let k = 0; k < 190; k++) M.chips.push({ t: t0 + .95 + g() * 2.7, x: CX + g.range(-55, 55), vx: g.range(-230, 230), vy: g.range(150, 500), s: g.range(9, 25), c: c[k % c.length], r: g() * 6, vr: g.range(-10, 10), fy: 0, i }); });
    M.chips.forEach((q, k) => { q.fy = 1690 - g() * Math.min(150, 30 + q.i * 32) * (1 - Math.abs(q.vx) / 330); });
    return { title: `Shredder vs ${nice(l[0])}, ${nice(l[1])} and ${nice(l[4])}`, description: `Industrial shredder vs ${l.map(nice).join(', ')}. Which one was the most satisfying?` }; },
  roller(x, y, a, d) { const g = ST.use('rol' + d, () => { const p = []; for (let k = 0; k < 9; k++) { const b = k * .698; for (const [q, R] of [[0, 1.3], [.14, 1.76], [.24, 1.72], [.32, 1.34]]) p.push([Math.cos(b + q) * R, Math.sin(b + q) * R]); } for (let k = 0; k < 6; k++) { const q = ST.plate(p, .5, .05, ST.mat('steel', k % 2 ? '#8b96a8' : '#c2cad6')); q.position.z = -1.45 + k * .56; q.rotation.z = k * .24 * d; if (d > 0) q.rotation.y = Math.PI; } const c = ST.tube(.62, .62, 4.2, ST.mat('chrome', '#eef1f6')); c.rotation.x = Math.PI / 2; for (let k = 0; k < 6; k++) { const b = ST.tube(.1, .1, 4.3, ST.mat('gold'), 6); b.rotation.x = Math.PI / 2; b.position.set(Math.cos(k * 1.047) * .4, Math.sin(k * 1.047) * .4, 0); } }); ST.at(g, x, y, 0, a * d); },
  frame(f) { const t = f / FPS, i = Math.min(4, Math.floor(t / M.cy)), lt = t - i * M.cy, n = M.l[i], r = 165, h = hgt(n, r), RY = 1090; room();
    ST.use('shr', () => { const w = ST.mat('candy', WS[2] === '#FFFFFF' ? '#FFC700' : WS[2]), st = ST.mat('steel', '#98a2b3'); for (const s of [-1, 1]) { const b = ST.rbox(1.1, 4.2, 4.2, .12, w); b.position.set(s * 4.35, py(1080), -.2); const l = ST.rbox(2.6, .16, 3.6, .05, st); l.position.set(s * 3.1, py(815), 0); l.rotation.z = s * .55; } const m = ST.mat('glass', '#eaf6ff'); m.opacity = .28; const t = ST.rbox(9, 3.5, 3.4, .1, m); t.position.set(0, py(1545), .2); const f = ST.rbox(30, 3, 7, .1, ST.mat('concrete', '#9aa2af')); f.position.set(0, py(1720) - 1.5, 0); });
    const cq = ST.use('chips', () => { const q = ST.inst(new T3.DodecahedronGeometry(.62), Object.assign(ST.mat('rubber', '#fff'), { flatShading: true }), M.chips.length); M.chips.forEach((c, k) => ST.tint(q, k, c.c)); return { q }; }).data.q;
    M.chips.forEach((q, k) => { const d = t - q.t; if (d < 0) return ST.put(cq, k, 540, 960, -30, .0001); let y = RY + 70 + q.vy * d + 900 * d * d, x = q.x + q.vx * d, a = q.r + q.vr * d, e = d; if (y > q.fy) { e = (-q.vy + Math.sqrt(q.vy * q.vy + 3600 * (q.fy - RY - 70))) / 1800; y = q.fy; x = q.x + q.vx * e; a = q.r + q.vr * e; } ST.put(cq, k, x, y, Math.sin(k * 12.9898) * 1.25 * Math.min(1, .4 + e), q.s * 1.5 / U, a, a * 1.3, a * .7, q.s / U); });
    const fall = lt < .75 ? 380 + (RY - 95 - 380) * (lt / .75) ** 2 : RY - 95 + ease((lt - .75) / 3) * (h + 150), sh = lt > .75 && lt < 3.9 ? Math.sin(f * 1.9) * 9 : 0;
    if (lt < 4.2) { const g = thing(n, CX + sh, fall, r, 1, lt > .75 && lt < 3.9 ? Math.sin(f * .9) * .06 : 0); if (!g.cut) { g.cut = 1; ST.R.localClippingEnabled = true; const pl = [new T3.Plane(new T3.Vector3(0, 1, 0), -py(RY + 25))]; g.traverse(o => { if (o.material) { o.material = o.material.clone(); o.material.clippingPlanes = pl; o.material.clipShadows = true; } }); } }
    SHRED.roller(CX - 162, RY, t * 2.4, 1); SHRED.roller(CX + 162, RY, t * 2.4 + .31, -1);
    heads('SHREDDER', 'vs ' + n); if (t > 5 * M.cy - .9) text('Which one was best?', W / 2, 700, 88, '#fff', { stroke: 15 }); else text(`${i + 1}/5`, 960, 340, 58, '#fff', { stroke: 11 }); },
};
// --- weights: na jednu vec padajú čoraz ťažšie závažia ---
const WEIGHTS = {
  setup(D) { const n = rnd.pick(['EGG', 'WATERMELON', 'SODA CAN', 'PHONE', 'COCONUT', 'APPLE', 'RUBBER DUCK', 'TOY CAR', 'LIGHT BULB', 'BRICK']), brk = { EGG: 2, 'LIGHT BULB': 2, APPLE: 3, 'SODA CAN': 3, WATERMELON: 3, PHONE: 3, 'RUBBER DUCK': 4, 'TOY CAR': 4, COCONUT: 4, BRICK: 4 }[n]; M = { n, w: ['FEATHER', '1 KG', '10 KG', '100 KG', '1,000 KG'].slice(0, brk + 1), cy: 4.6, sh: null }; M.b = M.w.length - 1; TT = M.w.length * M.cy + 2.2;
    M.w.forEach((w, i) => { const t = i * M.cy + 1.75; if (i === 0) sfx(t, 'boing', { k: 3 }); else sfx(t, i === M.b ? (n === 'LIGHT BULB' || n === 'PHONE' ? 'shatter' : n === 'BRICK' ? 'crunch' : 'splat') : 'clank'); if (i && i < M.b) sfx(t + .25, 'boing', { k: 1 }); }); return { title: `How Much Weight Breaks a ${nice(n)}?`.replace('a Egg', 'an Egg').replace('a Apple', 'an Apple'), description: `From a feather to ${M.w[M.b]}: how much weight breaks the ${n.toLowerCase()}?` }; },
  obj(i, x, y) { const w = M.w[i], s = [0, 80, 130, 185, 260][i], g = ST.use('w' + i, () => { if (i === 0) { const m = ST.mat('', '#ffffff'); for (let k = 0; k < 26; k++) for (const d of [-1, 1]) { const q = ST.rbox(.75 * Math.sin((k + 2) / 29 * Math.PI) + .08, .085, .03, .012, m); q.position.set(-1.25 + k * .1, .3 + d * .16 * Math.sin((k + 2) / 29 * Math.PI), 0); q.rotation.z = d * .95; } ST.bar(370, 930, 700, 930, 4, -.03, .03, ST.mat('candy', '#dfe6f0')); return; }
      const S = s / U, m = ST.mat('candy', ['', '#5B6B88', '#2F7BFF', '#FF8A00', '#E3263B'][i]); ST.lathe([[0, 0], [S * .93, 0], [S, S * .08], [S * .74, S * 1.24], [S * .66, S * 1.3], [0, S * 1.3]], m); const h = ST.add(new T3.Mesh(new T3.TorusGeometry(S * .27, S * .075, 16, 40), ST.mat('chrome', '#dfe5ee'))); h.position.y = S * 1.46; });
    ST.at(g, x, y, .1, i ? 0 : -.35); if (i) text(w, x, y - s * .6 + 10, s * .42, '#fff', { stroke: 10, maxw: s * 1.35 }); },
  frame(f) { const t = f / FPS, i = Math.min(M.b, Math.floor(t / M.cy)), lt = t - i * M.cy, n = M.n, r = 170, h = hgt(n, r), T1 = 1.75, last = i === M.b; bg0(); let sq = 1, y;
    const start = 560; if (lt < .9) y = start; else if (lt < T1) y = start + (FLOOR - h - start) * ((lt - .9) / (T1 - .9)) ** (i ? 2 : 1); else if (last) y = Math.min(FLOOR, FLOOR - h + (lt - T1) * 3200); else { const k = lt - T1; sq = i ? 1 - (.05 + .05 * i) * Math.exp(-k * 3) * Math.cos(k * 26) - .02 * i * (k < 1.6 ? 1 : 0) : 1; y = FLOOR - h * sq - (i ? Math.abs(Math.sin(k * 9)) * 40 * Math.exp(-k * 4) : 0); if (k > 1.6) y -= (k - 1.6) ** 2 * 2600; }
    if (!last || lt < T1) thing(n, CX, FLOOR, r, clamp(sq, .5, 1.1)); else { if (!M.sh) { M.sh = boom(n, CX, FLOOR - 60, r, t, 1900, 77); } M.sh.forEach(s => drawShards(s, t)); }
    WEIGHTS.obj(i, CX, y); heads('HOW MUCH WEIGHT', `breaks the ${n}?`); const s = back((lt) / .3); X.save(); X.translate(CX, 1690); X.scale(s, s); X.fillStyle = 'rgba(0,0,0,.65)'; rrect(-300, -70, 600, 140, 40); X.fill(); text(M.w[i], 0, 4, 92, '#FFC300', { maxw: 540 }); X.restore();
    if (lt > T1 + .15 && lt < T1 + 1.7) text(last ? 'BROKEN!' : 'SURVIVED!', CX, 830, 130, last ? '#FF3B4E' : '#17D17A', { stroke: 20, scol: '#fff' }); if (t > M.w.length * M.cy) text('What should we break next?', CX, 830, 72, '#fff', { stroke: 14, maxw: 980 }); },
};
function bg0() { room(); base(); }
const MODES = { tough: TOUGH, shred: SHRED, weights: WEIGHTS };
function setup(D) { WS = WORLDS[(D.world || 0) % WORLDS.length]; MODE = MODES[D.mode] ? D.mode : 'classic'; if (MODE === 'classic') { const o = setupClassic(D), a = S.items.map(nice); return { ...o, title: `Hydraulic Press vs ${a[0]}, ${a[1]} and ${a[2]}` }; } rnd = RNG(D.seed || 1); S = {}; const o = MODES[MODE].setup(D); return { frames: Math.round(TT * FPS), fps: FPS, ...o }; }
let SHK = 0;
function frame(f) { SHK = 0; MODE === 'classic' ? frameClassic(f) : MODES[MODE].frame(f); if (!S.dry) ST.end(SHK, 0); }
function sound() { if (MODE !== 'classic') S.pre = 1; return soundAll(); }
