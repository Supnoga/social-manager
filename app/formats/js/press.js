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
function drawShards(s, t) {
  const dt = t - s.t0; if (dt < 0) return; const G = 2600;
  for (const q of s.p) {
    let x = q.x + q.vx * dt * Math.exp(-dt * .8), y = q.y + q.vy * dt + .5 * G * dt * dt, rot = q.rot + q.vr * dt;
    if (y > FLOOR - 4) { const disc = q.vy * q.vy + 2 * G * (FLOOR - 4 - q.y); const tl = disc > 0 ? Math.abs((-q.vy - Math.sqrt(disc)) / -G) : dt;
      x = q.x + q.vx * tl * Math.exp(-tl * .8) + q.vx * .08 * (1 - Math.exp(-(dt - tl) * 5)); y = FLOOR - 4 - q.sz * .3; rot = q.rot + q.vr * tl; }
    X.save(); X.translate(x, y); X.rotate(rot); X.fillStyle = q.col;
    if (q.kind === 'drop') { circle(0, 0, q.sz * .5); X.fill(); }
    else { X.beginPath(); X.moveTo(...q.pts[0]); for (const p of q.pts.slice(1)) X.lineTo(...p); X.closePath(); X.fill(); if (q.kind === 'glass') { X.strokeStyle = 'rgba(255,255,255,.7)'; X.lineWidth = 1.5; X.stroke(); } }
    X.restore();
  }
}
function bg() {
  let g = X.createLinearGradient(0, 0, 0, H); g.addColorStop(0, WS[0]); g.addColorStop(1, WS[1]); X.fillStyle = g; X.fillRect(0, 0, W, H);
  for (const x of [CX - 420, CX + 360]) { g = X.createLinearGradient(x, 0, x + 60, 0); g.addColorStop(0, '#40454d'); g.addColorStop(.5, '#8c949e'); g.addColorStop(1, '#33363d'); X.fillStyle = g; X.fillRect(x, 360, 60, FLOOR - 300); }
  g = X.createLinearGradient(0, 300, 0, 400); g.addColorStop(0, '#80858f'); g.addColorStop(1, '#33363d'); X.fillStyle = g; rrect(CX - 460, 300, 920, 100, 14); X.fill();
  g = X.createLinearGradient(0, FLOOR, 0, FLOOR + 160); g.addColorStop(0, '#9a9ea8'); g.addColorStop(.08, '#61666f'); g.addColorStop(1, '#24262b'); X.fillStyle = g; X.fillRect(CX - 380, FLOOR, 760, 160);
  X.fillStyle = '#29241f'; X.fillRect(0, FLOOR + 160, W, H);
  X.save(); X.beginPath(); X.rect(0, FLOOR + 160, W, 36); X.clip();
  for (let i = -2; i < 30; i++) { X.beginPath(); X.moveTo(i * 60, FLOOR + 160); X.lineTo(i * 60 + 30, FLOOR + 160); X.lineTo(i * 60, FLOOR + 196); X.lineTo(i * 60 - 30, FLOOR + 196); X.closePath(); X.fillStyle = i % 2 ? WS[2] : '#1a1a1a'; X.fill(); }
  X.restore();
}
function plate(py) {
  let g = X.createLinearGradient(CX - 70, 0, CX + 70, 0); g.addColorStop(0, '#5a5c66'); g.addColorStop(.4, '#f2f5ff'); g.addColorStop(1, '#4d4f57'); X.fillStyle = g; X.fillRect(CX - 70, 400, 140, py - PLATE_H - 400);
  g = X.createLinearGradient(0, py - PLATE_H, 0, py); g.addColorStop(0, '#b3b8c2'); g.addColorStop(.15, '#737880'); g.addColorStop(.85, '#4d4f57'); g.addColorStop(1, '#bfc4cc'); X.fillStyle = g; rrect(CX - PLATE_W / 2, py - PLATE_H, PLATE_W, PLATE_H, 10); X.fill();
  X.fillStyle = WS[2]; X.fillRect(CX - PLATE_W / 2, py - 22, PLATE_W, 8);
}
const H0 = { jelly: 300, glass: 300, fruit: 320, stack: 300 };
function item(name, lt, py, t, idx) {
  const it = ITEMS[name], gap = FLOOR - py, C = it.c;
  if (it.k === 'jelly') {
    const h0 = 300, A = h0 * 300; let h;
    if (lt < 4.0) h = Math.min(h0, gap); else { const k = lt - 4.0; h = k < 3 ? h0 - (h0 - 26) * Math.exp(-k * 4) * Math.cos(k * 14) : h0; h = Math.max(26, Math.min(gap, h)); }
    const wob = lt > 1.2 && lt < 4 ? 1 + .06 * Math.sin(lt * 18) * Math.exp(-(lt - 1.2) * 2) : 1;
    h = Math.max(20, h); let w = A / h * wob; if (w > 900) w = 900 + (w - 900) * .2;
    const g = X.createLinearGradient(0, FLOOR - h, 0, FLOOR); g.addColorStop(0, C[0]); g.addColorStop(1, C[1]); X.globalAlpha = .95; X.fillStyle = g; rrect(CX - w / 2, FLOOR - h, w, h, Math.min(40, h / 2.2)); X.fill(); X.globalAlpha = 1;
    X.fillStyle = 'rgba(255,255,255,.45)'; rrect(CX - w / 2 + 25, FLOOR - h + 14, w * .35, Math.max(4, h * .12), Math.max(2, h * .06)); X.fill();
    if (lt > 1.2 && lt < 3.4 && !SH['sq' + idx]) { SH['sq' + idx] = 1; sfx(t, 'squish'); }
    if (lt > 4.0 && !SH['bo' + idx]) { SH['bo' + idx] = 1; for (let k = 0; k < 4; k++) sfx(t + k * .22, 'boing', { k }); }
    return;
  }
  if (it.k === 'glass') {
    const r = 150, brk = 1.45, cy = FLOOR - r;
    if (lt < brk) {
      const g = X.createRadialGradient(CX - 50, cy - 60, 10, CX, cy, r); g.addColorStop(0, 'rgba(242,255,255,.6)'); g.addColorStop(.7, C[1] + '55'); g.addColorStop(1, C[0] + 'cc');
      X.fillStyle = g; circle(CX, cy, r); X.fill(); X.fillStyle = 'rgba(255,255,255,.8)'; circle(CX - 55, cy - 60, 28); X.fill();
      if (lt > 1.2) { const k = (lt - 1.2) / (brk - 1.2), rr = RNG(4 + idx); X.strokeStyle = 'rgba(255,255,255,.9)'; X.lineWidth = 2.5;
        for (let j = 0; j < 9; j++) { let a = rr() * 7, x = CX, y = cy - r + 6; X.beginPath(); X.moveTo(x, y); for (let s = 0; s <= Math.floor(6 * k); s++) { a += rr.normal() * .5; x += 26 * Math.cos(a); y += 26 * Math.abs(Math.sin(a)); X.lineTo(x, Math.min(y, FLOOR)); } X.stroke(); } }
    } else {
      if (!SH[idx]) { SH[idx] = [shards(CX, cy, r, [C[0] + 'c0', 'rgba(230,255,255,.6)', C[1] + 'b0'], 260, t, 1300, 'glass', 7 + idx)]; sfx(t, 'shatter'); }
      SH[idx].forEach(s => drawShards(s, t));
    }
    return;
  }
  if (it.k === 'fruit') {
    const rx = 230, ry = 160, brk = 2.3, juice = name === 'COCONUT' ? '#F5F5F0' : name === 'ORANGE' ? '#FF9F1C' : name === 'PUMPKIN' ? '#FFB74D' : '#E53950';
    if (lt < brk) {
      const sq = Math.max(1, Math.min(2 * ry, gap)), ry2 = sq / 2, rx2 = rx * Math.pow(ry / ry2, .35), cy = FLOOR - ry2;
      X.save(); X.translate(CX, cy); X.scale(rx2, ry2);
      const g = X.createRadialGradient(-.3, -.4, .1, 0, 0, 1); g.addColorStop(0, rgba(hex(C[0]).map(v => Math.min(1, v + .3)))); g.addColorStop(1, rgba(hex(C[0]).map(v => v * .55))); X.fillStyle = g; circle(0, 0, 1); X.fill();
      if (it.stripes) { X.fillStyle = 'rgba(0,0,0,.28)'; for (let j = -3; j <= 3; j++) { X.beginPath(); X.moveTo(j * .26 - .04, -1); X.bezierCurveTo(j * .32, -.3, j * .32, .3, j * .26 - .04, 1); X.lineTo(j * .26 + .05, 1); X.bezierCurveTo(j * .32 + .09, .3, j * .32 + .09, -.3, j * .26 + .05, -1); X.closePath(); X.fill(); } }
      X.restore();
    } else {
      if (!SH[idx]) { SH[idx] = [shards(CX, FLOOR - 40, rx * .8, [juice, C[1], juice], 160, t, 1500, 'poly', 11 + idx), shards(CX, FLOOR - 40, rx * .8, [C[0], '#F0F4D0'], 60, t, 1100, 'poly', 12 + idx),
        shards(CX, FLOOR - 30, rx, [juice + 'd9'], 200, t, 1700, 'drop', 13 + idx)]; SH[idx][2].p.forEach(q => q.sz *= .5); sfx(t, 'splat'); }
      const k = Math.min(1, (t - SH[idx][0].t0) / .6); X.fillStyle = juice + 'cc'; X.save(); X.translate(CX, FLOOR + 2); X.scale(420 * k + 1, 14 * k + 1); X.beginPath(); X.arc(0, 0, 1, Math.PI, 2 * Math.PI); X.restore(); X.fill();
      SH[idx].forEach(s => drawShards(s, t));
    }
    return;
  }
  // stack
  const n = C.length, h0 = 300, h = lt < 3.4 ? Math.max(26, Math.min(h0, gap)) : 26, k = h < h0 ? 1 - (h - 26) / (h0 - 26) : 0, each = h / n, jag = RNG(31 + idx);
  for (let i = 0; i < n; i++) {
    const y = FLOOR - (i + 1) * each, w = 420 * (1 + k * 1.1); X.fillStyle = C[i];
    if (k < .35) { rrect(CX - w / 2, y, w, each - 2, Math.min(10, each / 2)); X.fill(); if (name === '10 CRAYONS') { X.beginPath(); X.moveTo(CX + w / 2, y); X.lineTo(CX + w / 2 + 50, y + each / 2); X.lineTo(CX + w / 2, y + each - 2); X.fill(); X.fillStyle = 'rgba(0,0,0,.25)'; X.fillRect(CX - w / 4, y, 60, each - 2); } }
    else { X.beginPath(); X.moveTo(CX - w / 2, y + each); for (let j = 0; j <= 30; j++) { const xx = -w / 2 + w * j / 30; X.lineTo(CX + xx, y + each * .3 * Math.sin(xx * .07 + i) + jag.range(-2, 2)); } X.lineTo(CX + w / 2, y + each); X.closePath(); X.fill(); }
  }
  if (k > .35 && !SH[idx]) { SH[idx] = [shards(CX, FLOOR - 40, 300, C, 220, t, 900, 'poly', 21 + idx)]; sfx(t, 'crunch'); }
  if (SH[idx]) SH[idx].forEach(s => drawShards(s, t));
}
function frameClassic(f) {
  const t = f / FPS; bg();
  const idx = Math.min(3, Math.floor(Math.max(0, t - T0) / CYC)); let lt = Math.max(0, t - T0 - idx * CYC);
  const name = S.items[idx], kind = ITEMS[name].k; let py = t >= T0 ? plateY(lt, H0[kind]) : TOP;
  const end = t > T0 + CYC * 4; if (end) { py = TOP; lt = 6.5; }
  X.globalAlpha = lt < 6.2 ? 1 : Math.max(0, 1 - (lt - 6.2) / .6); item(name, lt, py, t, idx); X.globalAlpha = 1;
  plate(py);
  const tn = end ? 0 : tons(lt, H0[kind], py);
  X.fillStyle = 'rgba(0,0,0,.6)'; rrect(60, 1620, 960, 170, 30); X.fill();
  text(tn.toFixed(1), 330, 1705, 100, '#FFC300', { align: 'right' }); text('TONS', 350, 1705, 60, 'rgba(255,255,255,.9)', { align: 'left' });
  X.fillStyle = 'rgba(255,255,255,.15)'; rrect(560, 1680, 420, 50, 25); X.fill();
  X.fillStyle = tn > 100 ? '#FF3B30' : '#FFC300'; rrect(560, 1680, Math.max(50, 420 * tn / 150), 50, 25); X.fill();
  text('HYDRAULIC PRESS', W / 2, 120, 92, '#fff', { stroke: 14, maxw: 1000 });
  text('vs ' + name, W / 2, 225, 84, '#FF6B00', { stroke: 12, maxw: 1000 });
  if (end) { const k = ease((t - T0 - CYC * 4) / .5); text('Which one was', W / 2, 820, 80, `rgba(255,255,255,${k})`, { stroke: 12, scol: `rgba(0,0,0,${k})` }); text('most satisfying?', W / 2, 920, 80, `rgba(255,255,255,${k})`, { stroke: 12, scol: `rgba(0,0,0,${k})` }); }
}
function soundAll() {
  // frame() pridáva zvuky počas kreslenia; prehratie všetkých snímok raz dopredu ich zaistí aj pri prvom volaní
  if (!S.pre) { S.pre = 1; const keep = SFX.length; for (let f = 0; f < TT * FPS; f += 2) frame(f); }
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
function shade(col, x, y, r) { const c = hex(col), g = X.createRadialGradient(x - r * .4, y - r * .5, r * .1, x, y, r * 1.2); g.addColorStop(0, rgba(c.map(v => Math.min(1, v + .32)))); g.addColorStop(.6, rgba(c)); g.addColorStop(1, rgba(c.map(v => v * .55))); return g; }
// vec stojí na y = 0, široká 2r; sq = stlačenie 1..0
function thing(n, x, y, r, sq = 1, rot = 0) {
  const col = HARD[n] || THINGS[n][0], k = HARD[n] ? n : THINGS[n][1]; X.save(); X.translate(x, y); X.rotate(rot); X.scale(1 / Math.sqrt(sq), sq); X.fillStyle = shade(col, 0, -r, r); X.strokeStyle = 'rgba(0,0,0,.45)'; X.lineWidth = r * .045; X.lineJoin = 'round';
  const fs = () => { X.fill(); X.stroke(); }, shine = () => { X.fillStyle = 'rgba(255,255,255,.5)'; X.beginPath(); X.ellipse(-r * .38, -r * 1.5, r * .24, r * .12, -.6, 0, 7); X.fill(); };
  if (k === 'round' || k === 'TITANIUM BALL') { circle(0, -r, r); fs(); shine(); if (n === 'BOWLING BALL') { X.fillStyle = '#120E33'; for (const [a, b] of [[.1, -1.45], [.36, -1.4], [.24, -1.2]]) { circle(a * r, b * r, r * .085); X.fill(); } } if (n === 'TOMATO' || n === 'APPLE') { X.fillStyle = '#2E7D32'; for (let i = 0; i < 5; i++) { X.beginPath(); X.ellipse(Math.cos(i * 1.257) * r * .2, -r * 1.93 + Math.sin(i * 1.257) * r * .06, r * .2, r * .07, i * 1.257, 0, 7); X.fill(); } } }
  else if (k === 'oval') { X.beginPath(); X.ellipse(0, -r, r * .76, r, 0, 0, 7); fs(); shine(); }
  else if (k === 'melon') { circle(0, -r, r); fs(); X.strokeStyle = '#14522A'; X.lineWidth = r * .1; for (const q of [.25, .62]) { X.beginPath(); X.ellipse(0, -r, r * q, r * .97, 0, 0, 7); X.stroke(); } shine(); }
  else if (k === 'can') { rrect(-r * .58, -r * 2, r * 1.16, r * 2, r * .14); fs(); X.fillStyle = '#D7DEE8'; X.fillRect(-r * .52, -r * 1.96, r * 1.04, r * .14); X.fillRect(-r * .52, -r * .18, r * 1.04, r * .14); X.fillStyle = 'rgba(255,255,255,.4)'; X.fillRect(-r * .4, -r * 1.75, r * .14, r * 1.5); text('COLA', 0, -r, r * .38, '#fff'); }
  else if (k === 'bulb') { circle(0, -r * 1.25, r * .75); fs(); X.fillStyle = '#9AA6B5'; rrect(-r * .3, -r * .56, r * .6, r * .56, r * .1); fs(); X.strokeStyle = '#FF9D00'; X.lineWidth = r * .06; X.beginPath(); X.moveTo(-r * .2, -r * .6); X.lineTo(-r * .12, -r * 1.3); X.lineTo(0, -r * 1.05); X.lineTo(r * .12, -r * 1.3); X.lineTo(r * .2, -r * .6); X.stroke(); }
  else if (k === 'duck') { X.beginPath(); X.ellipse(0, -r * .62, r, r * .62, 0, 0, 7); fs(); circle(r * .35, -r * 1.42, r * .5); fs(); X.fillStyle = '#FF8A00'; X.beginPath(); X.ellipse(r * .92, -r * 1.36, r * .24, r * .12, 0, 0, 7); fs(); X.fillStyle = '#111'; circle(r * .5, -r * 1.55, r * .08); X.fill(); }
  else if (k === 'phone') { rrect(-r * .55, -r * 2, r * 1.1, r * 2, r * .16); fs(); X.fillStyle = '#6EC7FF'; rrect(-r * .46, -r * 1.88, r * .92, r * 1.76, r * .08); X.fill(); X.fillStyle = 'rgba(255,255,255,.85)'; for (let i = 0; i < 9; i++) { rrect((-.36 + (i % 3) * .26) * r, (-1.7 + Math.floor(i / 3) * .3) * r, r * .18, r * .18, r * .04); X.fill(); } }
  else if (k === 'car') { rrect(-r * 1.1, -r * .85, r * 2.2, r * .6, r * .18); fs(); X.beginPath(); X.moveTo(-r * .7, -r * .82); X.lineTo(-r * .42, -r * 1.35); X.lineTo(r * .38, -r * 1.35); X.lineTo(r * .75, -r * .82); X.closePath(); fs(); X.fillStyle = '#BFE8FF'; X.fillRect(-r * .38, -r * 1.24, r * .34, r * .38); X.fillRect(r * .04, -r * 1.24, r * .34, r * .38); for (const q of [-.6, .6]) { X.fillStyle = '#1a1a1a'; circle(q * r, -r * .25, r * .27); X.fill(); X.fillStyle = '#D7DEE8'; circle(q * r, -r * .25, r * .12); X.fill(); } }
  else if (k === 'log') { rrect(-r * 1.1, -r * 1.1, r * 2.2, r * 1.1, r * .4); fs(); X.fillStyle = '#E2B77F'; X.beginPath(); X.ellipse(r * .95, -r * .55, r * .24, r * .54, 0, 0, 7); fs(); X.beginPath(); X.ellipse(r * .95, -r * .55, r * .12, r * .28, 0, 0, 7); X.stroke(); }
  else if (k === 'donuts') { for (let i = 0; i < 4; i++) { X.fillStyle = '#D99A54'; rrect(-r * .85, -r * .5 * (i + 1), r * 1.7, r * .48, r * .24); fs(); X.fillStyle = ['#FF7FB5', '#7BDFFF', '#FFE36B', '#9B6BFF'][i]; rrect(-r * .85, -r * .5 * (i + 1), r * 1.7, r * .26, r * .13); X.fill(); } }
  else if (k === 'bar') { X.beginPath(); X.moveTo(-r * 1.15, 0); X.lineTo(-r * .85, -r * .8); X.lineTo(r * .85, -r * .8); X.lineTo(r * 1.15, 0); X.closePath(); fs(); text('999.9', 0, -r * .38, r * .36, '#8A5F00'); }
  else if (k === 'safe') { rrect(-r * .95, -r * 1.9, r * 1.9, r * 1.9, r * .12); fs(); X.lineWidth = r * .06; rrect(-r * .76, -r * 1.7, r * 1.52, r * 1.5, r * .08); X.stroke(); X.fillStyle = '#FFD21F'; circle(0, -r * .95, r * .3); fs(); X.beginPath(); for (let i = 0; i < 4; i++) { X.moveTo(0, -r * .95); X.lineTo(Math.cos(i * 1.57 + .5) * r * .42, -r * .95 + Math.sin(i * 1.57 + .5) * r * .42); } X.stroke(); }
  else if (k === 'DIAMOND') { X.beginPath(); X.moveTo(0, 0); X.lineTo(-r, -r * 1.15); X.lineTo(-r * .55, -r * 1.7); X.lineTo(r * .55, -r * 1.7); X.lineTo(r, -r * 1.15); X.closePath(); fs(); X.strokeStyle = 'rgba(255,255,255,.9)'; X.beginPath(); X.moveTo(-r, -r * 1.15); X.lineTo(r, -r * 1.15); X.moveTo(-r * .55, -r * 1.7); X.lineTo(-r * .3, -r * 1.15); X.lineTo(0, 0); X.lineTo(r * .3, -r * 1.15); X.lineTo(r * .55, -r * 1.7); X.stroke(); }
  else if (k === 'ANVIL') { X.beginPath(); X.moveTo(-r * .8, 0); X.lineTo(-r * .4, -r * .5); X.lineTo(-r * .4, -r * .9); X.lineTo(-r * 1.2, -r * 1.4); X.lineTo(r * 1.1, -r * 1.4); X.lineTo(r * 1.1, -r * 1.05); X.lineTo(r * .4, -r * .9); X.lineTo(r * .4, -r * .5); X.lineTo(r * .8, 0); X.closePath(); fs(); }
  else { const w = n === 'BRICK' ? 1.25 : 1, h = n === 'BRICK' ? 1.1 : 1.8; rrect(-r * w, -r * h, 2 * r * w, r * h, r * .08); fs(); X.fillStyle = 'rgba(255,255,255,.22)'; X.fillRect(-r * w * .9, -r * h * .93, 1.8 * r * w, r * .12); if (n !== 'STEEL CUBE') { X.fillStyle = 'rgba(0,0,0,.2)'; for (const q of [-.55, 0, .55]) { circle(q * r * w, -r * h * .45, r * .15); X.fill(); } } }
  X.restore();
}
const hgt = (n, r) => r * ({ BRICK: 1.1, PHONE: 2, 'RUBBER DUCK': 1.92, 'TOY CAR': 1.35, 'WOOD LOG': 1.1, 'GOLD BAR': .8, SAFE: 1.9, DIAMOND: 1.7, ANVIL: 1.4, 'STEEL CUBE': 1.8, 'CONCRETE BLOCK': 1.8 }[n] || 2);
const nice = s => s.toLowerCase().replace(/\b\w/g, c => c.toUpperCase());
function boom(n, x, y, r, t, spd, seed) { const c = THINGS[n][3]; return [shards(x, y, r, c, 170, t, spd, 'poly', seed), shards(x, y, r, [c[1], c[0]], 130, t, spd * 1.2, 'drop', seed + 1)]; }
function heads(a, b, col = '#FFE36B') { text(a, W / 2, 125, 88, '#fff', { stroke: 16, maxw: 1000 }); text(b, W / 2, 228, 62, col, { stroke: 12, maxw: 1000 }); }
// --- tough: rebrík od najmäkšieho, posledný lis zastaví ---
const TOUGH = {
  setup(D) { const all = Object.keys(THINGS).sort((a, b) => THINGS[a][2] - THINGS[b][2]), lo = all.filter(n => THINGS[n][2] <= 4), mid = all.filter(n => THINGS[n][2] > 4 && THINGS[n][2] < 40), hi = all.filter(n => THINGS[n][2] >= 40), l = [rnd.pick(lo)]; while (l.length < 3) { const n = rnd.pick(mid); if (!l.includes(n)) l.push(n); } l.push(rnd.pick(hi)); l.sort((a, b) => THINGS[a][2] - THINGS[b][2]); l.push(rnd.pick(Object.keys(HARD)));
    M = { l, cy: 5.2, sh: {} }; TT = l.length * M.cy + 2.4; l.forEach((n, i) => { const t = i * M.cy; sfx(t + 1.1, 'clank'); if (i < 4) sfx(t + 2.4, { BRICK: 'crunch', 'CONCRETE BLOCK': 'crunch', 'WOOD LOG': 'crunch', 'LIGHT BULB': 'shatter', PHONE: 'shatter' }[n] || (THINGS[n][2] > 20 ? 'crunch' : 'splat')); else { sfx(t + 1.6, 'squish'); sfx(t + 3.6, 'clank'); sfx(t + 3.65, 'shatter'); } });
    return { title: `What Can Stop a Hydraulic Press? ${nice(l[0])} to ${nice(l[4])}`, description: `Hydraulic press vs ${l.map(nice).join(', ')}. Which one stops it?` }; },
  frame(f) { const t = f / FPS, i = Math.min(4, Math.floor(t / M.cy)), lt = t - i * M.cy, n = M.l[i], r = 165, h = hgt(n, r), hard = i === 4; bg(); let py, tn = 0; const need = hard ? 150 : THINGS[n][2];
    if (lt < 1.1) py = TOP + (FLOOR - h - TOP) * ease(lt / 1.1); else if (lt < 2.4) { py = FLOOR - h * (hard ? 1 : 1 - .14 * (lt - 1.1) / 1.3); tn = need * ease((lt - 1.1) / 1.3); } else if (hard) { py = lt < 3.6 ? FLOOR - h : Math.max(TOP, FLOOR - h - (lt - 3.6) * 1400); tn = lt < 3.6 ? 150 : 0; } else { py = lt < 3.4 ? FLOOR - 30 : FLOOR - 30 + (TOP - FLOOR + 30) * ease((lt - 3.4) / 1); tn = lt < 3.4 ? need : 0; }
    const sk = hard && lt > 1.6 && lt < 3.6 ? 5 * Math.sin(f * 2.4) : 0; X.save(); X.translate(sk, 0);
    if (hard) thing(n, CX, FLOOR, r); else if (lt < 2.4) thing(n, CX, FLOOR, r, Math.min(1, (FLOOR - py) / h)); else { if (!M.sh[i]) M.sh[i] = boom(n, CX, FLOOR - 60, r, t, 1500, 40 + i); M.sh[i].forEach(s => drawShards(s, t)); }
    plate(py); X.restore(); if (hard && lt > 3.6) { if (!M.sh.p) M.sh.p = [shards(CX, FLOOR - h - 60, 300, ['#737880', '#b3b8c2', WS[2]], 160, i * M.cy + 3.6, 1500, 'poly', 9)]; M.sh.p.forEach(s => drawShards(s, t)); }
    heads('WHAT CAN STOP IT?', n); X.fillStyle = 'rgba(0,0,0,.6)'; rrect(60, 1610, 960, 120, 30); X.fill(); text(tn.toFixed(1) + ' TONS', W / 2, 1670, 84, WS[2] === '#FFFFFF' ? '#FFC300' : WS[2], { stroke: 10 });
    for (let k = 0; k < 5; k++) { const done = k < i || (k === i && lt > 2.4 && !hard); X.fillStyle = done ? '#E3263B' : k === i ? '#FFC300' : 'rgba(0,0,0,.35)'; circle(W / 2 + (k - 2) * 110, 1795, 38); X.fill(); text(done ? '✕' : k === 4 && hard && lt > 3.6 ? '★' : String(k + 1), W / 2 + (k - 2) * 110, 1797, 46, '#fff'); }
    if (!hard && lt > 2.5 && lt < 3.8) text('CRUSHED!', CX, 900, 130, '#FF3B4E', { stroke: 20, scol: '#fff' }); if (hard && lt > 3.7) { const s = back((lt - 3.7) / .4); X.save(); X.translate(CX, 760); X.scale(s, s); text(n, 0, -70, 130, '#fff', { stroke: 20, maxw: 960 }); text('WINS!', 0, 80, 150, '#17D17A', { stroke: 20 }); X.restore(); } },
};
// --- shred: dva valce so zubami, veci padajú zhora ---
const SHRED = {
  setup(D) { const l = []; while (l.length < 5) { const n = rnd.pick(Object.keys(THINGS).filter(k => THINGS[k][2] < 40)); if (!l.includes(n)) l.push(n); } M = { l, cy: 5.4, sh: {}, chips: [], hue: rnd.int(0, 5) }; TT = 5 * M.cy + 1.4; const g = RNG(D.seed + 3);
    l.forEach((n, i) => { const t0 = i * M.cy, c = THINGS[n][3]; sfx(t0 + .75, 'clank'); for (let k = 0; k < 9; k++) sfx(t0 + 1 + k * .27, k % 3 ? 'crunch' : 'squish'); for (let k = 0; k < 190; k++) M.chips.push({ t: t0 + .95 + g() * 2.7, x: CX + g.range(-55, 55), vx: g.range(-230, 230), vy: g.range(150, 500), s: g.range(9, 25), c: c[k % c.length], r: g() * 6, vr: g.range(-10, 10), fy: 0, i }); });
    M.chips.forEach((q, k) => { q.fy = 1690 - g() * Math.min(150, 30 + q.i * 32) * (1 - Math.abs(q.vx) / 330); });
    return { title: `Shredder vs ${nice(l[0])}, ${nice(l[1])} and ${nice(l[4])}`, description: `Industrial shredder vs ${l.map(nice).join(', ')}. Which one was the most satisfying?` }; },
  roller(x, y, a, d) { X.save(); X.translate(x, y); X.rotate(a * d); X.fillStyle = '#4A525E'; X.beginPath(); for (let k = 0; k < 10; k++) { const b = k * .6283; X.lineTo(Math.cos(b) * 128, Math.sin(b) * 128); X.lineTo(Math.cos(b + .16 * d) * 178, Math.sin(b + .16 * d) * 178); X.lineTo(Math.cos(b + .4) * 132, Math.sin(b + .4) * 132); } X.closePath(); X.fill(); X.strokeStyle = '#1d2127'; X.lineWidth = 7; X.stroke(); X.fillStyle = '#8D98A8'; circle(0, 0, 74); X.fill(); X.fillStyle = '#2A2F37'; circle(0, 0, 30); X.fill(); X.fillStyle = WS[2]; for (let k = 0; k < 4; k++) { circle(Math.cos(k * 1.57) * 52, Math.sin(k * 1.57) * 52, 9); X.fill(); } X.restore(); },
  frame(f) { const t = f / FPS, i = Math.min(4, Math.floor(t / M.cy)), lt = t - i * M.cy, n = M.l[i], r = 165, h = hgt(n, r), RY = 1090; const g = X.createLinearGradient(0, 0, 0, H); g.addColorStop(0, WS[0]); g.addColorStop(1, WS[1]); X.fillStyle = g; X.fillRect(0, 0, W, H);
    X.fillStyle = 'rgba(0,0,0,.3)'; X.fillRect(90, 1260, 900, 460); for (const q of M.chips) { const d = t - q.t; if (d < 0) continue; let y = RY + 70 + q.vy * d + 900 * d * d, x = q.x + q.vx * d, a = q.r + q.vr * d; if (y > q.fy) { const tl = (-q.vy + Math.sqrt(q.vy * q.vy + 3600 * (q.fy - RY - 70))) / 1800; y = q.fy; x = q.x + q.vx * tl; a = q.r + q.vr * tl; } X.save(); X.translate(x, y); X.rotate(a); X.fillStyle = q.c; X.fillRect(-q.s / 2, -q.s / 2.6, q.s, q.s * .78); X.restore(); }
    X.save(); X.beginPath(); X.rect(0, 0, W, RY + 25); X.clip(); const fall = lt < .75 ? 380 + (RY - 95 - 380) * (lt / .75) ** 2 : RY - 95 + ease((lt - .75) / 3) * (h + 150), sh = lt > .75 && lt < 3.9 ? Math.sin(f * 1.9) * 9 : 0; if (lt < 4.2) thing(n, CX + sh, fall, r, 1, lt > .75 && lt < 3.9 ? Math.sin(f * .9) * .06 : 0); X.restore();
    SHRED.roller(CX - 162, RY, t * 2.4, 1); SHRED.roller(CX + 162, RY, t * 2.4 + .31, -1); X.fillStyle = '#6B7584'; for (const x of [90, 880]) { X.fillStyle = '#5a6472'; rrect(x, 900, 110, 380, 16); X.fill(); X.fillStyle = WS[2]; X.fillRect(x, 930, 110, 16); X.fillRect(x, 1236, 110, 16); }
    X.fillStyle = '#39414D'; rrect(70, 1700, 940, 46, 12); X.fill(); for (const x of [70, 975]) X.fillRect(x, 1400, 35, 340); heads('SHREDDER', 'vs ' + n); if (t > 5 * M.cy - .9) text('Which one was best?', W / 2, 700, 88, '#fff', { stroke: 15 }); else text(`${i + 1}/5`, 960, 340, 58, '#fff', { stroke: 11 }); },
};
// --- weights: na jednu vec padajú čoraz ťažšie závažia ---
const WEIGHTS = {
  setup(D) { const n = rnd.pick(['EGG', 'WATERMELON', 'SODA CAN', 'PHONE', 'COCONUT', 'APPLE', 'RUBBER DUCK', 'TOY CAR', 'LIGHT BULB', 'BRICK']), brk = { EGG: 2, 'LIGHT BULB': 2, APPLE: 3, 'SODA CAN': 3, WATERMELON: 3, PHONE: 3, 'RUBBER DUCK': 4, 'TOY CAR': 4, COCONUT: 4, BRICK: 4 }[n]; M = { n, w: ['FEATHER', '1 KG', '10 KG', '100 KG', '1,000 KG'].slice(0, brk + 1), cy: 4.6, sh: null }; M.b = M.w.length - 1; TT = M.w.length * M.cy + 2.2;
    M.w.forEach((w, i) => { const t = i * M.cy + 1.75; if (i === 0) sfx(t, 'boing', { k: 3 }); else sfx(t, i === M.b ? (n === 'LIGHT BULB' || n === 'PHONE' ? 'shatter' : n === 'BRICK' ? 'crunch' : 'splat') : 'clank'); if (i && i < M.b) sfx(t + .25, 'boing', { k: 1 }); }); return { title: `How Much Weight Breaks a ${nice(n)}?`.replace('a Egg', 'an Egg').replace('a Apple', 'an Apple'), description: `From a feather to ${M.w[M.b]}: how much weight breaks the ${n.toLowerCase()}?` }; },
  obj(i, x, y) { const w = M.w[i]; X.save(); X.translate(x, y); if (i === 0) { X.rotate(-.35); X.fillStyle = '#fff'; X.beginPath(); X.ellipse(0, -30, 130, 32, 0, 0, 7); X.fill(); X.strokeStyle = '#A9B6C9'; X.lineWidth = 5; X.beginPath(); X.moveTo(-170, -26); X.lineTo(120, -30); X.stroke(); X.restore(); return; }
    const s = [0, 80, 130, 185, 260][i]; X.fillStyle = shade(['', '#5B6B88', '#2F7BFF', '#FF8A00', '#E3263B'][i], 0, -s * .7, s); X.strokeStyle = 'rgba(0,0,0,.5)'; X.lineWidth = 7; X.beginPath(); X.moveTo(-s, 0); X.lineTo(-s * .72, -s * 1.3); X.lineTo(s * .72, -s * 1.3); X.lineTo(s, 0); X.closePath(); X.fill(); X.stroke(); X.lineWidth = s * .13; X.strokeStyle = '#2A2F37'; X.beginPath(); X.arc(0, -s * 1.45, s * .24, Math.PI * .8, Math.PI * 2.2); X.stroke(); text(w, 0, -s * .6, s * .42, '#fff', { stroke: 10, maxw: s * 1.35 }); X.restore(); },
  frame(f) { const t = f / FPS, i = Math.min(M.b, Math.floor(t / M.cy)), lt = t - i * M.cy, n = M.n, r = 170, h = hgt(n, r), T1 = 1.75, last = i === M.b; bg0(); let sq = 1, y;
    const start = 560; if (lt < .9) y = start; else if (lt < T1) y = start + (FLOOR - h - start) * ((lt - .9) / (T1 - .9)) ** (i ? 2 : 1); else if (last) y = Math.min(FLOOR, FLOOR - h + (lt - T1) * 3200); else { const k = lt - T1; sq = i ? 1 - (.05 + .05 * i) * Math.exp(-k * 3) * Math.cos(k * 26) - .02 * i * (k < 1.6 ? 1 : 0) : 1; y = FLOOR - h * sq - (i ? Math.abs(Math.sin(k * 9)) * 40 * Math.exp(-k * 4) : 0); if (k > 1.6) y -= (k - 1.6) ** 2 * 2600; }
    if (!last || lt < T1) thing(n, CX, FLOOR, r, clamp(sq, .5, 1.1)); else { if (!M.sh) { M.sh = boom(n, CX, FLOOR - 60, r, t, 1900, 77); } M.sh.forEach(s => drawShards(s, t)); }
    WEIGHTS.obj(i, CX, y); heads('HOW MUCH WEIGHT', `breaks the ${n}?`); const s = back((lt) / .3); X.save(); X.translate(CX, 1690); X.scale(s, s); X.fillStyle = 'rgba(0,0,0,.65)'; rrect(-300, -70, 600, 140, 40); X.fill(); text(M.w[i], 0, 4, 92, '#FFC300', { maxw: 540 }); X.restore();
    if (lt > T1 + .15 && lt < T1 + 1.7) text(last ? 'BROKEN!' : 'SURVIVED!', CX, 830, 130, last ? '#FF3B4E' : '#17D17A', { stroke: 20, scol: '#fff' }); if (t > M.w.length * M.cy) text('What should we break next?', CX, 830, 72, '#fff', { stroke: 14, maxw: 980 }); },
};
function bg0() { let g = X.createLinearGradient(0, 0, 0, H); g.addColorStop(0, WS[0]); g.addColorStop(1, WS[1]); X.fillStyle = g; X.fillRect(0, 0, W, H); X.fillStyle = 'rgba(255,255,255,.07)'; for (let i = 0; i < 9; i++) X.fillRect(i * 130 - 20, 0, 60, FLOOR); X.fillStyle = 'rgba(0,0,0,.38)'; X.fillRect(0, FLOOR, W, H); X.fillStyle = WS[2]; X.fillRect(0, FLOOR, W, 14); }
const MODES = { tough: TOUGH, shred: SHRED, weights: WEIGHTS };
function setup(D) { WS = WORLDS[(D.world || 0) % WORLDS.length]; MODE = MODES[D.mode] ? D.mode : 'classic'; if (MODE === 'classic') { const o = setupClassic(D), a = S.items.map(nice); return { ...o, title: `Hydraulic Press vs ${a[0]}, ${a[1]} and ${a[2]}` }; } rnd = RNG(D.seed || 1); S = {}; const o = MODES[MODE].setup(D); return { frames: Math.round(TT * FPS), fps: FPS, ...o }; }
function frame(f) { MODE === 'classic' ? frameClassic(f) : MODES[MODE].frame(f); }
function sound() { if (MODE !== 'classic') S.pre = 1; return soundAll(); }
