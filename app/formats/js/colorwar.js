// „Which color wins?“ súboj farieb (21.12.2026, podľa skúšky 3-suboj-farieb). 4 farby, každá má guľku, ktorá prefarbuje políčka,
// biele „x2“ zdvojí guľky. Simulácia sa vyhľadá podľa semienka tak, aby trvala 30–44 s, vedenie sa striedalo a víťaz začal slabo.
const N = 32, BX = 60, BY = 470, BS = 960, CS = BS / N, T_MAX = 46, SUB = 6, DT = 1 / FPS / SUB;
const ALL = [['RED', '#FF3B5C'], ['BLUE', '#2F7BFF'], ['YELLOW', '#FFC300'], ['GREEN', '#17D17A'], ['PURPLE', '#B45CFF'], ['ORANGE', '#FF8A00'], ['PINK', '#FF5CC8'], ['CYAN', '#00D5FF']];
let MASK = null, TH, MODE, COLS, NAMES, REC, HIST, NF, WIN, TT;
function sim(seed, record) {
  const r = RNG(seed), g = new Int8Array(N * N), h = N / 2, R = CS * .42, SP = 760;
  for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) g[i * N + j] = MASK && !MASK[i * N + j] ? -1 : (i < h ? 0 : 2) + (j < h ? 0 : 1);
  const cells = g.reduce((a, v) => a + (v >= 0), 0);
  const q = MASK ? .62 : .5; let balls = [[h * q, h * q], [h * (2 - q), h * q], [h * q, h * (2 - q)], [h * (2 - q), h * (2 - q)]].map(([cx, cy], k) => { const a = r() * 6.283; return [cx * CS, cy * CS, Math.cos(a), Math.sin(a), k]; });
  const pw = [], ev = [], hist = [], rec = []; let nextp = 2;
  const nf = T_MAX * FPS;
  for (let f = 0; f < nf; f++) {
    const t = f / FPS;
    if (t >= nextp && pw.length < 4) { let qx, qy; do { qx = r.int(3, N - 4); qy = r.int(3, N - 4); } while (MASK && !MASK[qy * N + qx]); pw.push([(qx + .5) * CS, (qy + .5) * CS, t]); nextp = t + r.range(.7, 1.3); }
    for (let s = 0; s < SUB; s++) {
      for (const b of balls) {
        let [x, y, vx, vy, k] = b; const nx = x + vx * SP * DT, ny = y + vy * SP * DT;
        for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
          const px = nx + dx * R, py = ny + dy * R, inn = px >= 0 && px < BS && py >= 0 && py < BS;
          if (!inn || (MASK && !MASK[Math.floor(py / CS) * N + Math.floor(px / CS)])) { if (dx && dx * vx > 0) vx = -vx; if (dy && dy * vy > 0) vy = -vy; continue; }
          const id = Math.floor(py / CS) * N + Math.floor(px / CS);
          if (g[id] !== k) { g[id] = k; if (record) ev.push([t, k, 0]); if (dx && dx * vx > 0) vx = -vx; if (dy && dy * vy > 0) vy = -vy; }
        }
        b[0] = Math.min(BS - R, Math.max(R, x + vx * SP * DT)); b[1] = Math.min(BS - R, Math.max(R, y + vy * SP * DT));
        const id = Math.floor(b[1] / CS) * N + Math.floor(b[0] / CS); if (g[id] >= 0 && g[id] !== k) g[id] = k;
        const a = Math.atan2(vy, vx) + r.normal() * .004; b[2] = Math.cos(a); b[3] = Math.sin(a);
      }
      for (let pi = pw.length - 1; pi >= 0; pi--) { const p = pw[pi];
        for (const b of balls) if ((b[0] - p[0]) ** 2 + (b[1] - p[1]) ** 2 < (R + CS * .7) ** 2) {
          const mine = balls.filter(q => q[4] === b[4]).slice(0, 12);
          for (const q of mine) { const a = Math.atan2(q[3], q[2]) + 2.2; balls.push([q[0], q[1], Math.cos(a), Math.sin(a), q[4]]); }
          pw.splice(pi, 1); if (record) ev.push([t, b[4], -2]); break; } }
    }
    const cnt = [0, 0, 0, 0]; for (let i = 0; i < N * N; i++) if (g[i] >= 0) cnt[g[i]]++;
    for (let k = 0; k < 4; k++) if (!cnt[k] && balls.some(b => b[4] === k)) { balls = balls.filter(b => b[4] !== k); if (record) ev.push([t, k, -3]); }
    hist.push(cnt.map(c => c / cells));
    if (record) rec.push([g.slice(), balls.map(b => [b[0], b[1], b[4]]), pw.map(p => p.slice())]);
    if (Math.max(...cnt) >= cells * .8) break;
  }
  return { hist, ev, rec };
}
function score(h) {
  const L = h.length / FPS, last = h[h.length - 1]; if (Math.max(...last) < .8 || L < 30 || L > 44) return -1;
  const lead = h.map(x => x.indexOf(Math.max(...x))); let ch = 0; for (let i = 15; i < lead.length; i += 15) if (lead[i] !== lead[i - 15]) ch++;
  const win = lead[lead.length - 1]; return ch + 3 * (h[Math.floor(h.length * .5)][win] < .4);
}
function setupMap(D) {
  const rnd = RNG(D.seed || 1), t = (D.title || '').toUpperCase();
  const pick = ALL.filter(([n]) => t.includes(n)).slice(0, 4);
  for (const c of ALL.slice().sort(() => rnd() - .5)) if (pick.length < 4 && !pick.includes(c)) pick.push(c);
  NAMES = pick.map(c => c[0]); COLS = pick.map(c => c[1]);
  let best = null;
  for (let s = 0; s < 60; s++) { const sd = (D.seed || 1) * 97 + s, h = sim(sd, false).hist, sc = score(h); if (sc > (best ? best[0] : 0)) best = [sc, sd]; if (best && best[0] >= 4) break; }
  const res = sim(best ? best[1] : (D.seed || 1), true);
  REC = res.rec; HIST = res.hist; NF = REC.length; const last = HIST[NF - 1]; WIN = last.indexOf(Math.max(...last)); TT = NF / FPS + 3;
  const lastT = {};
  for (const [t, k, old] of res.ev) { if (old === 0) { if (t - (lastT[k] ?? -1) < .07) continue; lastT[k] = t; } sfx(t, old === -2 ? 'power' : old === -3 ? 'out' : 'pluck', { k }); }
  sfx(NF / FPS, 'fanfare');
  return { frames: Math.round(TT * FPS), fps: FPS, winner: NAMES[WIN], description: `${NAMES.join(' vs ')}: which color takes 80% of the board first? Pick your color before the end!` };
}
function frameMap(f) {
  const t = f / FPS, fi = Math.min(f, NF - 1), [g, balls, pw] = REC[fi], h = HIST[fi];
  world(f);
  if (!MASK) board(BX, BY, BS, BS); tiles(N, BX, BY, CS, g, [1, 2, 3, 4, 5, 6, 7].map(j => REC[Math.max(0, fi - j)][0]));
  pw.forEach((p, i) => { const o = ST.use('pw' + i, () => ST.ball(CS * .8 / U, ST.mat('gold'))), s = 1 + .12 * Math.sin((t - p[2]) * 10); ST.at(o, BX + p[0], BY + p[1], .35, 0, s, s, s); text('x2', BX + p[0], BY + p[1], CS * .78, '#3a2300'); });
  const bq = ST.use('balls', () => ({ q: ST.inst(new T3.SphereGeometry(1, 28, 20), ST.mat('candy', '#fff'), 400), e: ST.inst(new T3.SphereGeometry(1, 28, 20), ST.mat('candy', '#fff'), 400) })).data;
  for (let i = 0; i < 400; i++) { const b = balls[i]; if (!b) { ST.put(bq.q, i, 540, 960, -9, .0001); ST.put(bq.e, i, 540, 960, -9, .0001); continue; } const r = CS * .5 / U; ST.put(bq.q, i, BX + b[0], BY + b[1], .2, r); ST.tint(bq.q, i, '#ffffff'); ST.put(bq.e, i, BX + b[0], BY + b[1], .2 + r * .42, r * .72); ST.tint(bq.e, i, COLS[b[2]]); }
  heads(MASK ? 'WHO TAKES THE ' + MASKN + '?' : 'WHICH COLOR WINS?', 'First to 80% wins');
  for (let k = 0; k < 4; k++) {
    const y = 1510 + k * 64, w = 760 * h[k];
    X.fillStyle = 'rgba(15,18,40,.35)'; rrect(230, y, 760, 46, 23); X.fill();
    if (w > 2) { X.fillStyle = COLS[k]; rrect(230, y, Math.max(46, w), 46, 23); X.fill(); }
    text(NAMES[k], 210, y + 23, 38, '#fff', { align: 'right', stroke: 9 }); text(Math.round(h[k] * 100) + '%', 230 + Math.max(46, w) + 14, y + 23, 34, '#fff', { align: 'left', stroke: 8 });
  }
  if (f >= NF) {
    const s = .6 + .4 * back((t - NF / FPS) / .5); ST.buddy('win', W / 2, 700, 190 * s, COLS[WIN], 0, 2.4); X.save(); X.translate(W / 2, 1100); X.scale(s, s);
    text(NAMES[WIN], 0, -80, 190, COLS[WIN], { stroke: 18, scol: '#fff' }); text('WINS!', 0, 120, 150, '#fff', { stroke: 16 }); X.globalAlpha = 1; X.restore();
  }
}
function soundMap() {
  const pent = [0, 2, 4, 7, 9, 12, 14, 16], base = [72, 67, 76, 64], pan = [-.5, .5, -.3, .3]; let i = 0;
  return renderSound(TT, { bpm: 118, key: 57 }, (ac, d, t, kind, o) => {
    if (kind === 'pluck') osc(ac, d, t, NOTE(base[o.k] + pent[(i++ * 5 + o.k) % 8]), 'triangle', .22, .22, .002, pan[o.k]);
    if (kind === 'power') { osc(ac, d, t, 880, 'sine', .5, .25, .002); osc(ac, d, t, 1320, 'sine', .3, .25, .002); }
    if (kind === 'hit') { nz(ac, d, t, .12, .5, 'highpass', 2500, 1, .002); osc(ac, d, t, 1500, 'triangle', .3, .18, .002, 0, 700); }
    if (kind === 'out') osc(ac, d, t, 110, 'square', .3, .6, .003, 0, 70);
    if (kind === 'fanfare') [72, 76, 79, 84].forEach((m, j) => osc(ac, d, t + j * .12, NOTE(m), 'triangle', .5, 1.2, .004));
  }, .55);
}

// ---------- 28.12.2026: viac hier, aby sa videá nepodobali (Oliver: „veľa sa to opakuje“) ----------
// map = územie (aj v tvare srdca, hviezdy…), ring = padajú cez medzeru v kruhu, brawl = súboj so životmi, virus = rozrastanie, tug = kto dotiahne loptu
let MASKN = '', G2, OUT = [], END;
const THEMES = [['#0f0f17', '#1d1a33'], ['#062a3f', '#0b6f8f'], ['#3a0d2e', '#8f1f5c'], ['#0f2b17', '#2f7d3b'], ['#2b1606', '#a34d12'], ['#efe9ff', '#b9a6ff'], ['#fff3d6', '#ffc56b'], ['#dff6ff', '#8fd0f5']];
// svet = svetlé štúdio; tabuľa a guľky sú skutočné 3D veci (štúdio js/_stage3d.js), texty ostávajú navrchu
const ROOM = [['#8fa7ff', '#3b4bc9'], ['#7fe3f5', '#1c8fb5'], ['#ffb3d9', '#d14a93'], ['#b9f0b4', '#3d9e55'], ['#ffd59a', '#e8822f'], ['#efe9ff', '#a996ff'], ['#fff3d6', '#ffbd57'], ['#e6f7ff', '#7cc4f0']];
function world(f) { if (!ST.R) ST.init(); if (!ST.built) { ST.built = 1; const c = ROOM[THEMES.indexOf(TH.c)]; ST.reset({ sunk: 2.3, eye: [1.2, 4.5] }); ST.wall(c[0], c[1], -1.6); } ST.begin(); }
const board = (x, y, w, h) => ST.use('board', () => { const b = ST.rbox((w + 56) / U, (h + 56) / U, .7, .16, ST.mat('candy', '#fdfdff')); b.position.set(px(x + w / 2), py(y + h / 2), -.75); const q = ST.rbox(w / U, h / U, .2, .04, ST.mat('rubber', '#23253a')); q.position.set(px(x + w / 2), py(y + h / 2), -.44); });
// farebné kocky, ktoré pri prefarbení vyskočia
function tiles(M, x0, y0, cs, grid, prev, first, show) {
  const g = ST.use('tiles', () => ({ q: ST.inst(new T3.BoxGeometry(1, 1, 1), ST.mat('candy', '#fff'), M * M) })).data, k = cs / U; g.q.castShadow = M < 60;
  for (let i = 0; i < M * M; i++) { const v = grid[i]; if (v < 0) { ST.put(g.q, i, 540, 960, -9, .0001); continue; } let a = 9; for (let j = 0; j < prev.length; j++) if (prev[j][i] !== v) { a = j; break; } const up = a < 7 ? Math.sin((a + 1) / 8 * Math.PI) : 0; ST.put(g.q, i, x0 + (i % M + .5) * cs, y0 + ((i / M | 0) + .5) * cs, -.3 + up * .35, k * (.94 + up * .12), 0, 0, 0, k * (.94 + up * .12), .34); ST.tint(g.q, i, COLS[v]); }
}
const MASKS = {
  HEART: (x, y) => { x *= 1.18; y = -y * 1.18 + .12; return (x * x + y * y - .82) ** 3 - x * x * y * y * y * 1.25 < 0; },
  CIRCLE: (x, y) => x * x + y * y < .97, DONUT: (x, y) => { const d = Math.hypot(x, y); return d < .98 && d > .3; },
  STAR: (x, y) => Math.hypot(x, y + .04) < .66 + .32 * Math.cos(5 * Math.atan2(x, -y)), CROSS: (x, y) => Math.abs(x) < .42 || Math.abs(y) < .42,
  DIAMOND: (x, y) => Math.abs(x) + Math.abs(y) < 1.12,
};
function pickCols(D, n) { const rnd = RNG(D.seed + 5); return ALL.slice().sort(() => rnd() - .5).slice(0, n); }
const cap = s => s[0] + s.slice(1).toLowerCase();
function face(x, y, r, col, mood = 0) {
  X.fillStyle = 'rgba(0,0,0,.28)'; circle(x + 5, y + 7, r); X.fill(); const c = hex(col), g = X.createRadialGradient(x - r * .35, y - r * .4, r * .1, x, y, r); g.addColorStop(0, rgba(c.map(v => Math.min(1, v + .35)))); g.addColorStop(1, rgba(c.map(v => v * .82))); X.fillStyle = g; circle(x, y, r); X.fill();
  X.strokeStyle = 'rgba(0,0,0,.45)'; X.lineWidth = Math.max(2, r * .07); circle(x, y, r); X.stroke();
  for (const s of [-1, 1]) { X.fillStyle = '#fff'; circle(x + s * r * .34, y - r * .14, r * .22); X.fill(); X.fillStyle = '#15151f'; circle(x + s * r * .34, y - r * .12, r * .11); X.fill(); }
  X.strokeStyle = '#15151f'; X.lineWidth = r * .09; X.lineCap = 'round'; X.beginPath(); if (mood < 0) X.arc(x, y + r * .55, r * .25, Math.PI * 1.15, Math.PI * 1.85); else X.arc(x, y + r * .16, r * .3, .15 * Math.PI, .85 * Math.PI); X.stroke();
}
function winner(f, at) { if (f < at) return;  const t = (f - at) / FPS, a = ease(t / .4), s = .6 + .4 * back(t / .5); ST.buddy('win', W / 2, 700, 190 * s, COLS[WIN], 0, 2.4); X.save(); X.translate(W / 2, 1100); X.scale(s, s); text(NAMES[WIN], 0, -80, 190, COLS[WIN], { stroke: 18, scol: '#fff', maxw: 940 }); text('WINS!', 0, 110, 150, '#fff', { stroke: 16 }); X.restore(); }
const heads = (a, b) => { text(a, W / 2, 215, 92, '#fff', { stroke: 16, maxw: 900 }); text(b, W / 2, 318, 50, '#fff', { stroke: 11, maxw: 860 }); };
// --- ring: všetky farby v kruhu s medzerou, kto vypadne, končí; medzera rastie ---
function simRing(sd) {
  const r = RNG(sd), n = NAMES.length, R = 440, br = n > 8 ? 34 : 46, rec = [], ev = []; let bs = COLS.map((c, k) => { const a = k / n * 6.283; return { k, x: Math.cos(a) * 200, y: Math.sin(a) * 200, vx: r.range(-300, 300), vy: r.range(-300, 300), on: 1 }; });
  const w = r.range(.5, .9) * (r() < .5 ? -1 : 1), out = []; let f = 0, last = 0;
  for (; f < 60 * FPS; f++) { const t = f / FPS, gap = .2 + Math.min(.5, Math.max(0, t - last - 2) * .07);
    for (let s = 0; s < 6; s++) { const dt = 1 / 180, ga = w * (t + s * dt) * 1.0; for (const b of bs) { if (b.on !== 1) { if (b.on === 2) { b.vy += 1700 * dt; b.x += b.vx * dt; b.y += b.vy * dt; } continue; }
        b.vy += 620 * dt; b.x += b.vx * dt; b.y += b.vy * dt; const d = Math.hypot(b.x, b.y);
        if (d > R - br) { const a = Math.atan2(b.y, b.x); let da = Math.atan2(Math.sin(a - ga), Math.cos(a - ga)); if (Math.abs(da) < gap - br / R * .55 && t > 1.5) { if (d > R + br * .5) { b.on = 2; out.push(b.k); last = t; ev.push([t, 'out', b.k]); } } else { const nx = b.x / d, ny = b.y / d, vn = b.vx * nx + b.vy * ny; b.x = nx * (R - br); b.y = ny * (R - br); if (vn > 0) { b.vx -= 2 * vn * nx; b.vy -= 2 * vn * ny; const sp = Math.hypot(b.vx, b.vy), g = Math.max(720, Math.min(900, sp)) / sp, q = r.normal() * .12, c = Math.cos(q), z = Math.sin(q), vx = b.vx * g; b.vx = vx * c - b.vy * g * z; b.vy = vx * z + b.vy * g * c; ev.push([t, 'tap', b.k]); } } } }
      for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) { const a = bs[i], b = bs[j]; if (a.on !== 1 || b.on !== 1) continue; const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy); if (d < 2 * br && d > 0) { const nx = dx / d, ny = dy / d, o = (2 * br - d) / 2, v = (a.vx - b.vx) * nx + (a.vy - b.vy) * ny; a.x -= nx * o; a.y -= ny * o; b.x += nx * o; b.y += ny * o; if (v > 0) { a.vx -= v * nx; a.vy -= v * ny; b.vx += v * nx; b.vy += v * ny; } } } }
    rec.push({ b: bs.map(b => [b.x, b.y, b.on, b.vy]), ga: w * t, gap, o: out.length }); if (out.length >= n - 1) break; }
  const alive = bs.findIndex(b => b.on === 1); return { rec, ev, ok: out.length === n - 1 && alive >= 0, L: f / FPS, win: alive, br, R, out };
}
function frameRing(f) { const q = REC[Math.min(f, NF - 1)], { br, R } = G2; world(f); heads(`${NAMES.length} COLORS, 1 SURVIVOR`, 'Fall through the gap = you are out');
  const rg = ST.use('ring', () => { const d = ST.cyl(W / 2, 900, R + 4, -1.5, -.85, ST.mat('rubber', '#2b2e4a'), 90); return { q: ST.inst(new T3.CapsuleGeometry(.17, .22, 6, 14), ST.mat('chrome', '#f3f6ff'), 120) }; }).data.q;
  for (let i = 0; i < 120; i++) { const a = i / 120 * 6.283, da = Math.atan2(Math.sin(a - q.ga), Math.cos(a - q.ga)); if (Math.abs(da) < q.gap) ST.put(rg, i, 540, 900, -9, .0001); else ST.put(rg, i, W / 2 + Math.cos(a) * (R + 18), 900 + Math.sin(a) * (R + 18), 0, 1, 0, 0, -a); }
  q.b.forEach((b, k) => { if (b[2] && b[1] < 1300) ST.buddy(k, W / 2 + b[0], 900 + b[1], br, COLS[k], b[2] === 2 ? -1 : 0); });
  text(`${NAMES.length - q.o} LEFT`, W / 2, 1500, 100, '#fff', { stroke: 16 }); const outN = G2.out.slice(0, q.o); COLS.forEach((c, k) => { const x = W / 2 + (k - (COLS.length - 1) / 2) * Math.min(108, 940 / COLS.length), o = outN.includes(k); ST.buddy('l' + k, x, 1640, 38, o ? '#8a8fa3' : c, o ? -1 : 0, .4); if (o) text('✕', x, 1642, 74, '#FF2D45', { stroke: 8, scol: '#fff' }); }); winner(f, NF); }
// --- brawl: guľky so životmi, každý náraz berie, zbraň krúži ---
function simBrawl(sd) {
  const r = RNG(sd), n = NAMES.length, A = 450, br = 62, rec = [], ev = []; const HPM = 100, bs = COLS.map((c, k) => { const a = k / n * 6.283 + .5; return { k, x: Math.cos(a) * 280, y: Math.sin(a) * 280, vx: r.range(-1, 1), vy: r.range(-1, 1), hp: HPM, w: r() * 6.28, hit: -9, cd: 0, len: 95, sp: r.range(3.4, 4.6) * (k % 2 ? 1 : -1) }; }); let f = 0;
  for (; f < 60 * FPS; f++) { const t = f / FPS; for (let s = 0; s < 4; s++) { const dt = 1 / 120, L = bs.filter(b => b.hp > 0);
      for (const b of L) { const sp = Math.hypot(b.vx, b.vy) || 1, g = 430 / sp; b.vx = b.vx * g; b.vy = b.vy * g; b.x += b.vx * dt; b.y += b.vy * dt; b.w += b.sp * dt; if (Math.abs(b.x) > A - br) { b.x = Math.sign(b.x) * (A - br); b.vx *= -1; } if (Math.abs(b.y) > A - br) { b.y = Math.sign(b.y) * (A - br); b.vy *= -1; } }
      for (const a of L) for (const b of L) { if (a === b) continue; const d = Math.hypot(b.x - a.x, b.y - a.y); if (d < 2 * br && a.k < b.k) { const nx = (b.x - a.x) / d, ny = (b.y - a.y) / d, v = (a.vx - b.vx) * nx + (a.vy - b.vy) * ny, o = br - d / 2; a.x -= nx * o; a.y -= ny * o; b.x += nx * o; b.y += ny * o; if (v > 0) { a.vx -= v * nx; a.vy -= v * ny; b.vx += v * nx; b.vy += v * ny; } }
        const tx = a.x + Math.cos(a.w) * (br + a.len), ty = a.y + Math.sin(a.w) * (br + a.len), mx = a.x + Math.cos(a.w) * (br + a.len * .5), my = a.y + Math.sin(a.w) * (br + a.len * .5); if (t > a.cd && b.hp > 0 && (Math.hypot(tx - b.x, ty - b.y) < br + 8 || Math.hypot(mx - b.x, my - b.y) < br + 8)) { a.cd = t + .3; b.hit = f; b.hp = Math.max(0, b.hp - r.int(7, 14)); a.len = Math.min(190, a.len + 7); a.sp *= -1; const e = Math.hypot(b.x - a.x, b.y - a.y) || 1; b.vx = (b.x - a.x) / e * 430; b.vy = (b.y - a.y) / e * 430; ev.push([t, b.hp ? 'hit' : 'out', b.k]); } } }
    rec.push(bs.map(b => [b.x, b.y, b.hp, b.w, b.len, f - b.hit])); if (bs.filter(b => b.hp > 0).length <= 1) break; }
  return { rec, ev, ok: bs.filter(b => b.hp > 0).length === 1, L: f / FPS, win: bs.findIndex(b => b.hp > 0), A, br };
}
function frameBrawl(f) { const q = REC[Math.min(f, NF - 1)], { A, br } = G2; world(f); heads(NAMES.length > 2 ? 'SWORD FIGHT ROYALE' : `${NAMES[0]} vs ${NAMES[1]}`, 'Every hit makes your sword longer'); ST.use('arena', () => { const f0 = ST.rbox((2 * A + 20) / U, (2 * A + 20) / U, .3, .05, ST.mat('rubber', '#3a3f66')); f0.position.set(0, py(880), -1.1); const w = ST.mat('candy', '#ffffff'), a = A + 24; for (const l of [[-a, -a, a, -a], [a, -a, a, a], [a, a, -a, a], [-a, a, -a, -a]]) ST.bar(W / 2 + l[0], 880 + l[1], W / 2 + l[2], 880 + l[3], 22, -1.2, .6, w); });
  q.forEach((b, k) => { if (b[2] <= 0) return; const x = W / 2 + b[0], y = 880 + b[1], c = b[5] < 4 ? '#ffffff' : COLS[k]; ST.buddy(k, x, y, br, c, b[2] < 35 ? -1 : 0);
    const sw = ST.use('sw' + k, () => { const h = ST.bar(540, 960, 576, 960, 12, -.12, .12, ST.mat('wood', '#7a4a22')), gd = ST.rbox(.14, .62, .3, .05, ST.mat('gold')); gd.position.x = .42; const bl = ST.plate([[0, -.14], [.86, -.14], [1, 0], [.86, .14], [0, .14]], .1, .02, ST.mat('chrome', '#eef3fa')); bl.position.x = .48; return { bl }; });
    sw.data.bl.scale.x = (b[4] - 30) / U; ST.at(sw, x + Math.cos(b[3]) * (br - 10), y + Math.sin(b[3]) * (br - 10), .1, b[3]); text(String(b[2]), x, y - br - 26, 46, '#fff', { stroke: 10 }); });
  q.forEach((b, k) => { const y = 1450 + k * Math.min(78, 310 / q.length); text(NAMES[k], 330, y, 40, '#fff', { align: 'right', stroke: 9 }); X.fillStyle = 'rgba(0,0,0,.35)'; rrect(360, y - 20, 600, 40, 20); X.fill(); if (b[2] > 0) { X.fillStyle = COLS[k]; rrect(360, y - 20, Math.max(40, 6 * b[2]), 40, 20); X.fill(); } }); winner(f, NF); }
// --- virus: farby sa rozrastajú po mape, silnejšia požiera slabšiu, sila sa mení ---
function simVirus(sd) {
  const r = RNG(sd), M = 80, n = NAMES.length, g = new Int8Array(M * M).fill(-1), rec = [], hist = [], ev = [], pw = COLS.map(() => r.range(.7, 1.1)); COLS.forEach((c, k) => { const a = k / n * 6.283 + r(); const x = Math.round(M / 2 + Math.cos(a) * 28), y = Math.round(M / 2 + Math.sin(a) * 28); for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) g[(y + j) * M + x + i] = k; }); let f = 0, top = -1;
  for (; f < 50 * FPS; f++) { if (f % 75 === 74) { const k = r.int(0, n - 1); pw.forEach((_, i) => pw[i] = r.range(.55, 1)); pw[k] = r.range(1.3, 1.7) + f / FPS * .02; ev.push([f / FPS, 'boost', k]); top = k; }
    for (let q = 0; q < 5200; q++) { const x = r.int(0, M - 1), y = r.int(0, M - 1), c = g[y * M + x]; if (c < 0) continue; const [dx, dy] = r.pick([[1, 0], [-1, 0], [0, 1], [0, -1]]), X2 = x + dx, Y2 = y + dy; if (X2 < 0 || Y2 < 0 || X2 >= M || Y2 >= M) continue; const o = g[Y2 * M + X2]; if (o === c) continue; if (o < 0 ? r() < .22 : r() < .5 * Math.max(0, pw[c] - pw[o] * .72)) g[Y2 * M + X2] = c; }
    const cnt = COLS.map(() => 0); let tot = 0; for (const v of g) if (v >= 0) { cnt[v]++; tot++; } hist.push(cnt.map(c => c / M / M)); rec.push([g.slice(), top]); if (Math.max(...cnt) > M * M * .85) break; }
  const last = hist[hist.length - 1], win = last.indexOf(Math.max(...last)); return { rec, ev, ok: Math.max(...last) > .85, L: f / FPS, win, M, hist };
}
function frameVirus(f) { const fi = Math.min(f, NF - 1), [g, top] = REC[fi], { M, hist } = G2, h = hist[fi], c = 960 / M; world(f); heads('COLOR VIRUS', 'It spreads until only one is left'); board(60, 420, 960, 960); tiles(M, 60, 420, c, g, [1, 2, 3, 4, 5, 6, 7].map(j => REC[Math.max(0, fi - j)][0]));
  if (top >= 0 && f % 75 < 40 && f < NF) text(`${NAMES[top]} MUTATED!`, W / 2, 900, 100, COLS[top], { stroke: 18, scol: '#fff', maxw: 940 });
  h.forEach((v, k) => { const y = 1470 + k * 310 / COLS.length; X.fillStyle = 'rgba(0,0,0,.35)'; rrect(330, y - 22, 560, 44, 22); X.fill(); X.fillStyle = COLS[k]; rrect(330, y - 22, Math.max(44, 560 * v), 44, 22); X.fill(); text(NAMES[k], 310, y, 38, '#fff', { align: 'right', stroke: 9 }); text(Math.round(v * 100) + '%', 905, y, 36, '#fff', { align: 'left', stroke: 7 }); }); winner(f, NF); }
// --- climb: stĺpce rastú padajúcimi guľkami cez kolíky, kto prvý naplní svoj ---
function simClimb(sd) {
  const r = RNG(sd), n = NAMES.length, cw = 960 / n, rec = [], ev = [], cnt = COLS.map(() => 0), need = 22, pegs = []; for (let j = 0; j < 6; j++) for (let i = 0; i <= 8; i++) { const x = 60 + (i + (j % 2) * .5) * 120; if (x < 1030) pegs.push([x, 500 + j * 95]); } let bl = [], f = 0;
  for (; f < 60 * FPS; f++) { if (f % 9 === 0 && bl.length < 40) bl.push([540 + r.range(-26, 26), 400, r.range(-160, 160), 60]);
    for (let s = 0; s < 4; s++) { const dt = 1 / 120; for (const b of bl) { b[3] += 1500 * dt; b[0] += b[2] * dt; b[1] += b[3] * dt; if (b[0] < 78 || b[0] > 1002) { b[2] *= -.7; b[0] = clamp(b[0], 78, 1002); } for (const p of pegs) { const dx = b[0] - p[0], dy = b[1] - p[1], d = Math.hypot(dx, dy); if (d < 32 && d > 0) { const nx = dx / d, ny = dy / d, v = b[2] * nx + b[3] * ny; b[0] = p[0] + nx * 32; b[1] = p[1] + ny * 32; if (v < 0) { b[2] -= 1.55 * v * nx; b[3] -= 1.55 * v * ny; b[2] += r.normal() * 60; } } } } }
    for (let i = bl.length - 1; i >= 0; i--) { const b = bl[i], k = clamp(Math.floor((b[0] - 60) / cw), 0, n - 1), y = 1640 - cnt[k] * 25; if (b[1] > Math.max(1070, y)) { cnt[k]++; bl.splice(i, 1); ev.push([f / FPS, 'tap', k]); } }
    rec.push([bl.map(b => [b[0], b[1]]), cnt.slice()]); if (Math.max(...cnt) >= need) break; }
  const s = cnt.slice().sort((a, b) => b - a); return { rec, ev, ok: s[0] >= need && s[1] >= need * .75, L: f / FPS, win: cnt.indexOf(need), pegs, need, cw };
}
function frameClimb(f) { const [bl, cnt] = REC[Math.min(f, NF - 1)], { pegs, need, cw } = G2; world(f); heads('FILL YOUR COLUMN FIRST', 'Pure luck. Pick your color!'); const top = 1640 - need * 25;
  COLS.forEach((c, k) => { const x = 60 + (k + .5) * cw, hh = Math.max(.01, cnt[k] * .25), w = (cw - 34) / U;
    ST.use('col' + k, () => { const g = ST.tube(w / 2 + .08, w / 2 + .08, need * .25, (() => { const m = ST.mat('glass', '#eaf6ff'); m.opacity = .3; return m; })()); g.position.set(px(x), py(1640) + need * .125, 0); const b = ST.tube(w / 2 + .16, w / 2 + .2, .22, ST.mat('chrome', '#eef1f6')); b.position.set(px(x), py(1640) - .1, 0); });
    const q = ST.use('fill' + k, () => { const g = ST.tube(w / 2, w / 2, 1, ST.mat('candy', c)); g.position.y = .5; }); ST.at(q, x, 1640, 0, 0, 1, hh, 1); const r = Math.min(50, cw * .32); ST.buddy(k, x, 1640 - cnt[k] * 25 - r, r, c); text(String(cnt[k]), x, 1715, 60, '#fff', { stroke: 12 }); });
  X.strokeStyle = '#FFE36B'; X.setLineDash([22, 16]); X.lineWidth = 7; X.beginPath(); X.moveTo(60, top); X.lineTo(1020, top); X.stroke(); X.setLineDash([]); ST.use('pegs', () => { const m = ST.mat('chrome', '#f1f4fb'); for (const p of pegs) ST.cyl(p[0], p[1], 15, -1.6, .55, m); }); const bq = ST.use('gb', () => ({ q: ST.inst(new T3.SphereGeometry(.19, 24, 16), ST.mat('gold'), 60) })).data.q; for (let i = 0; i < 60; i++) bl[i] ? ST.put(bq, i, bl[i][0], bl[i][1], .15, 1) : ST.put(bq, i, 540, 960, -9, .0001);
  winner(f, NF); }
const MODES = { ring: [simRing, frameRing, n => `${n} Colors, 1 Survivor: Who Stays In?`, [6, 8, 10], [16, 44]], brawl: [simBrawl, frameBrawl, () => NAMES.length > 2 ? 'Sword Fight Royale: Which Color Wins?' : `${cap(NAMES[0])} vs ${cap(NAMES[1])}: Sword Fight`, [2, 3, 4], [16, 45]],
  virus: [simVirus, frameVirus, n => `Color Virus: Which of ${n} Colors Takes Over?`, [4, 5, 6], [18, 46]], climb: [simClimb, frameClimb, () => 'Fill Your Column First: Pick a Color', [4, 5, 6], [16, 46]] };
function setup(D) {
  TH = { c: THEMES[(D.world || 0) % THEMES.length] }; MODE = D.mode || 'map'; if (MODE === 'map' || !MODES[MODE]) { MODE = 'map'; if (D.shape && MASKS[D.shape]) { MASKN = D.shape; MASK = new Uint8Array(N * N); for (let i = 0; i < N * N; i++) MASK[i] = MASKS[D.shape](((i % N) + .5) / N * 2 - 1, (Math.floor(i / N) + .5) / N * 2 - 1) ? 1 : 0; } const o = setupMap({ ...D, title: '' }); o.title = MASK ? `Which Color Takes the ${cap(MASKN)}?` : `${NAMES.map(cap).join(' vs ')}`; return o; }
  const [sim2, , ttl, ns, [lo, hi]] = MODES[MODE], c = pickCols(D, RNG(D.seed + 9).pick(ns)); NAMES = c.map(x => x[0]); COLS = c.map(x => x[1]); let best = null; for (let s = 0; s < 40; s++) { const g = sim2(D.seed * 13 + s); if (!best || (g.ok && !best.ok)) best = g; if (g.ok && g.L >= lo && g.L <= hi) { best = g; break; } }
  if (!best.ok) throw new Error('súboj nemá víťaza'); G2 = best; REC = best.rec; NF = REC.length; WIN = best.win; TT = NF / FPS + 2.4; let lt = -1; for (const [t, k, i] of best.ev) { if (k === 'tap') { if (t - lt < .06) continue; lt = t; } sfx(t, { tap: 'pluck', hit: 'hit', out: 'out', boost: 'power' }[k], { k: i % 4 }); } sfx(NF / FPS, 'fanfare');
  return { frames: Math.round(TT * FPS), fps: FPS, winner: NAMES[WIN], title: ttl(NAMES.length), description: `${NAMES.map(cap).join(', ')}: pick your color before the end!` };
}
function frame(f) { (MODE === 'map' ? frameMap : MODES[MODE][1])(f); ST.end(); if (f >= NF) X.globalAlpha = 1; }
function sound() { return soundMap(); }
