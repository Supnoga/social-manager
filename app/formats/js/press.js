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
let S, EV = [], SH = {}, TT, rnd;
function setup(D) {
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
  let g = X.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#1a1c21'); g.addColorStop(1, '#0a0a0d'); X.fillStyle = g; X.fillRect(0, 0, W, H);
  for (const x of [CX - 420, CX + 360]) { g = X.createLinearGradient(x, 0, x + 60, 0); g.addColorStop(0, '#40454d'); g.addColorStop(.5, '#8c949e'); g.addColorStop(1, '#33363d'); X.fillStyle = g; X.fillRect(x, 360, 60, FLOOR - 300); }
  g = X.createLinearGradient(0, 300, 0, 400); g.addColorStop(0, '#80858f'); g.addColorStop(1, '#33363d'); X.fillStyle = g; rrect(CX - 460, 300, 920, 100, 14); X.fill();
  g = X.createLinearGradient(0, FLOOR, 0, FLOOR + 160); g.addColorStop(0, '#9a9ea8'); g.addColorStop(.08, '#61666f'); g.addColorStop(1, '#24262b'); X.fillStyle = g; X.fillRect(CX - 380, FLOOR, 760, 160);
  X.fillStyle = '#29241f'; X.fillRect(0, FLOOR + 160, W, H);
  X.save(); X.beginPath(); X.rect(0, FLOOR + 160, W, 36); X.clip();
  for (let i = -2; i < 30; i++) { X.beginPath(); X.moveTo(i * 60, FLOOR + 160); X.lineTo(i * 60 + 30, FLOOR + 160); X.lineTo(i * 60, FLOOR + 196); X.lineTo(i * 60 - 30, FLOOR + 196); X.closePath(); X.fillStyle = i % 2 ? '#FFC700' : '#1a1a1a'; X.fill(); }
  X.restore();
}
function plate(py) {
  let g = X.createLinearGradient(CX - 70, 0, CX + 70, 0); g.addColorStop(0, '#5a5c66'); g.addColorStop(.4, '#f2f5ff'); g.addColorStop(1, '#4d4f57'); X.fillStyle = g; X.fillRect(CX - 70, 400, 140, py - PLATE_H - 400);
  g = X.createLinearGradient(0, py - PLATE_H, 0, py); g.addColorStop(0, '#b3b8c2'); g.addColorStop(.15, '#737880'); g.addColorStop(.85, '#4d4f57'); g.addColorStop(1, '#bfc4cc'); X.fillStyle = g; rrect(CX - PLATE_W / 2, py - PLATE_H, PLATE_W, PLATE_H, 10); X.fill();
  X.fillStyle = '#FFC700'; X.fillRect(CX - PLATE_W / 2, py - 22, PLATE_W, 8);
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
function frame(f) {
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
function sound() {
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
