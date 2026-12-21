// „Which color wins?“ súboj farieb (21.12.2026, podľa skúšky 3-suboj-farieb). 4 farby, každá má guľku, ktorá prefarbuje políčka,
// biele „x2“ zdvojí guľky. Simulácia sa vyhľadá podľa semienka tak, aby trvala 30–44 s, vedenie sa striedalo a víťaz začal slabo.
const N = 32, BX = 60, BY = 470, BS = 960, CS = BS / N, T_MAX = 46, SUB = 6, DT = 1 / FPS / SUB;
const ALL = [['RED', '#FF3B5C'], ['BLUE', '#2F7BFF'], ['YELLOW', '#FFC300'], ['GREEN', '#17D17A'], ['PURPLE', '#B45CFF'], ['ORANGE', '#FF8A00'], ['PINK', '#FF5CC8'], ['CYAN', '#00D5FF']];
let COLS, NAMES, REC, HIST, NF, WIN, TT;
function sim(seed, record) {
  const r = RNG(seed), g = new Int8Array(N * N), h = N / 2, R = CS * .42, SP = 760;
  for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) g[i * N + j] = (i < h ? 0 : 2) + (j < h ? 0 : 1);
  let balls = [[h / 2, h / 2], [h * 1.5, h / 2], [h / 2, h * 1.5], [h * 1.5, h * 1.5]].map(([cx, cy], k) => { const a = r() * 6.283; return [cx * CS, cy * CS, Math.cos(a), Math.sin(a), k]; });
  const pw = [], ev = [], hist = [], rec = []; let nextp = 2;
  const nf = T_MAX * FPS;
  for (let f = 0; f < nf; f++) {
    const t = f / FPS;
    if (t >= nextp && pw.length < 4) { pw.push([r.range(2, N - 2) * CS, r.range(2, N - 2) * CS, t]); nextp = t + r.range(.7, 1.3); }
    for (let s = 0; s < SUB; s++) {
      for (const b of balls) {
        let [x, y, vx, vy, k] = b; const nx = x + vx * SP * DT, ny = y + vy * SP * DT;
        for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
          const px = nx + dx * R, py = ny + dy * R;
          if (px < 0 || px >= BS || py < 0 || py >= BS) { if (dx && dx * vx > 0) vx = -vx; if (dy && dy * vy > 0) vy = -vy; continue; }
          const id = Math.floor(py / CS) * N + Math.floor(px / CS);
          if (g[id] !== k) { g[id] = k; if (record) ev.push([t, k, 0]); if (dx && dx * vx > 0) vx = -vx; if (dy && dy * vy > 0) vy = -vy; }
        }
        b[0] = Math.min(BS - R, Math.max(R, x + vx * SP * DT)); b[1] = Math.min(BS - R, Math.max(R, y + vy * SP * DT));
        const id = Math.floor(b[1] / CS) * N + Math.floor(b[0] / CS); if (g[id] !== k) g[id] = k;
        const a = Math.atan2(vy, vx) + r.normal() * .004; b[2] = Math.cos(a); b[3] = Math.sin(a);
      }
      for (let pi = pw.length - 1; pi >= 0; pi--) { const p = pw[pi];
        for (const b of balls) if ((b[0] - p[0]) ** 2 + (b[1] - p[1]) ** 2 < (R + CS * .7) ** 2) {
          const mine = balls.filter(q => q[4] === b[4]).slice(0, 12);
          for (const q of mine) { const a = Math.atan2(q[3], q[2]) + 2.2; balls.push([q[0], q[1], Math.cos(a), Math.sin(a), q[4]]); }
          pw.splice(pi, 1); if (record) ev.push([t, b[4], -2]); break; } }
    }
    const cnt = [0, 0, 0, 0]; for (let i = 0; i < N * N; i++) cnt[g[i]]++;
    for (let k = 0; k < 4; k++) if (!cnt[k] && balls.some(b => b[4] === k)) { balls = balls.filter(b => b[4] !== k); if (record) ev.push([t, k, -3]); }
    hist.push(cnt.map(c => c / N / N));
    if (record) rec.push([g.slice(), balls.map(b => [b[0], b[1], b[4]]), pw.map(p => p.slice())]);
    if (Math.max(...cnt) >= N * N * .8) break;
  }
  return { hist, ev, rec };
}
function score(h) {
  const L = h.length / FPS, last = h[h.length - 1]; if (Math.max(...last) < .8 || L < 30 || L > 44) return -1;
  const lead = h.map(x => x.indexOf(Math.max(...x))); let ch = 0; for (let i = 15; i < lead.length; i += 15) if (lead[i] !== lead[i - 15]) ch++;
  const win = lead[lead.length - 1]; return ch + 3 * (h[Math.floor(h.length * .5)][win] < .4);
}
function setup(D) {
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
function frame(f) {
  const t = f / FPS, fi = Math.min(f, NF - 1), [g, balls, pw] = REC[fi], h = HIST[fi];
  X.fillStyle = '#0f0f17'; X.fillRect(0, 0, W, H);
  X.save(); X.translate(BX, BY);
  for (let k = 0; k < 4; k++) { X.fillStyle = COLS[k]; X.beginPath(); for (let i = 0; i < N * N; i++) if (g[i] === k) X.rect((i % N) * CS, Math.floor(i / N) * CS, CS + .6, CS + .6); X.fill(); }
  X.strokeStyle = 'rgba(0,0,0,.1)'; X.lineWidth = 1; X.beginPath(); for (let i = 0; i <= N; i++) { X.moveTo(i * CS, 0); X.lineTo(i * CS, BS); X.moveTo(0, i * CS); X.lineTo(BS, i * CS); } X.stroke();
  for (const p of pw) { X.fillStyle = '#fff'; circle(p[0], p[1], CS * .62 * (1 + .12 * Math.sin((t - p[2]) * 10))); X.fill(); text('x2', p[0], p[1] - 2, CS * .62, '#1a1a1a'); }
  for (const [x, y, k] of balls) { X.fillStyle = 'rgba(0,0,0,.35)'; circle(x + 3, y + 4, CS * .4); X.fill(); X.fillStyle = '#fff'; circle(x, y, CS * .4); X.fill(); X.fillStyle = rgba(hex(COLS[k]).map(v => v * .45)); circle(x, y, CS * .33); X.fill(); }
  X.restore();
  X.strokeStyle = 'rgba(255,255,255,.9)'; X.lineWidth = 6; rrect(BX - 3, BY - 3, BS + 6, BS + 6, 8); X.stroke();
  text('WHICH COLOR WINS?', W / 2, 250, 92, '#fff', { stroke: 14, maxw: 1000 });
  text('First to 80% takes the board', W / 2, 360, 46, 'rgba(255,255,255,.8)', { weight: 700 });
  for (let k = 0; k < 4; k++) {
    const y = 1510 + k * 64, w = 760 * h[k];
    X.fillStyle = 'rgba(255,255,255,.12)'; rrect(230, y, 760, 46, 23); X.fill();
    if (w > 2) { X.fillStyle = COLS[k]; rrect(230, y, Math.max(46, w), 46, 23); X.fill(); }
    text(NAMES[k], 210, y + 23, 38, COLS[k], { align: 'right' }); text(Math.round(h[k] * 100) + '%', 230 + Math.max(46, w) + 14, y + 23, 34, '#fff', { align: 'left', weight: 700 });
  }
  if (f >= NF) {
    const a = ease((t - NF / FPS) / .4); X.fillStyle = `rgba(0,0,0,${.55 * a})`; X.fillRect(0, 0, W, H);
    const s = .6 + .4 * back((t - NF / FPS) / .5); X.save(); X.translate(W / 2, 940); X.scale(s, s);
    X.globalAlpha = a; text(NAMES[WIN], 0, -80, 190, COLS[WIN], { stroke: 18, scol: '#fff' }); text('WINS!', 0, 120, 150, '#fff', { stroke: 16 }); X.globalAlpha = 1; X.restore();
  }
}
function sound() {
  const pent = [0, 2, 4, 7, 9, 12, 14, 16], base = [72, 67, 76, 64], pan = [-.5, .5, -.3, .3]; let i = 0;
  return renderSound(TT, { bpm: 118, key: 57 }, (ac, d, t, kind, o) => {
    if (kind === 'pluck') osc(ac, d, t, NOTE(base[o.k] + pent[(i++ * 5 + o.k) % 8]), 'triangle', .22, .22, .002, pan[o.k]);
    if (kind === 'power') { osc(ac, d, t, 880, 'sine', .5, .25, .002); osc(ac, d, t, 1320, 'sine', .3, .25, .002); }
    if (kind === 'out') osc(ac, d, t, 110, 'square', .3, .6, .003, 0, 70);
    if (kind === 'fanfare') [72, 76, 79, 84].forEach((m, j) => osc(ac, d, t + j * .12, NOTE(m), 'triangle', .5, 1.2, .004));
  }, .55);
}
