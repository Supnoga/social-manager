// Porovnania s obrázkami (28.12.2026): „speed“ = preteky v skutočnom pomere rýchlostí, „howmany“ = koľko malých vyváži jedno veľké.
// Rýchlosti sú najvyššie uvádzané (km/h), hmotnosti typické (kg). Obrázky: Fluent Emoji z knižnice kina, posiela ich Python v D.pics.
const SPEED = {
  land: ['LAND ANIMALS', [['snail', 'SNAIL', .05], ['turtle', 'GIANT TORTOISE', .3], ['mouse', 'MOUSE', 13], ['crocodile', 'CROCODILE', 17], ['elephant', 'ELEPHANT', 25], ['hippopotamus', 'HIPPO', 30], ['person_running', 'USAIN BOLT', 44.7], ['cat', 'CAT', 48],
    ['bear', 'BEAR', 56], ['giraffe', 'GIRAFFE', 60], ['camel', 'CAMEL', 65], ['kangaroo', 'KANGAROO', 70], ['lion', 'LION', 80], ['horse', 'HORSE', 88]]],
  sea: ['OCEAN', [['lobster', 'LOBSTER', 18], ['person_swimming', 'HUMAN SWIMMER', 8.6], ['turtle', 'SEA TURTLE', 35], ['penguin', 'PENGUIN', 30], ['octopus', 'OCTOPUS', 40], ['dolphin', 'DOLPHIN', 55], ['shark', 'MAKO SHARK', 70], ['spouting_whale', 'BLUE WHALE', 37]]],
  machines: ['MACHINES', [['bicycle', 'BICYCLE', 25], ['tractor', 'TRACTOR', 40], ['bus', 'BUS', 100], ['sailboat', 'FASTEST SAILBOAT', 121], ['motorcycle', 'SUPERBIKE', 300], ['bullet_train', 'BULLET TRAIN', 320], ['racing_car', 'F1 CAR', 370], ['helicopter', 'FASTEST HELICOPTER', 400], ['airplane', 'AIRLINER', 900]]],
  mixed: ['ANIMAL vs MACHINE', [['horse', 'HORSE', 88], ['bicycle', 'BICYCLE', 25], ['lion', 'LION', 80], ['tractor', 'TRACTOR', 40], ['person_running', 'USAIN BOLT', 44.7], ['bus', 'BUS', 100], ['kangaroo', 'KANGAROO', 70], ['elephant', 'ELEPHANT', 25], ['snail', 'SNAIL', .05], ['motorcycle', 'SUPERBIKE', 300], ['bear', 'BEAR', 56]]],
};
const MASS = [['whale', 'BLUE WHALE', 150000], ['bus', 'BUS', 12000], ['t_rex', 'T. REX', 8000], ['elephant', 'ELEPHANT', 6000], ['rhinoceros', 'RHINO', 2300], ['hippopotamus', 'HIPPO', 1500], ['giraffe', 'GIRAFFE', 1200], ['horse', 'HORSE', 500], ['polar_bear', 'POLAR BEAR', 450],
  ['lion', 'LION', 190], ['gorilla', 'GORILLA', 160], ['person_standing', 'HUMAN', 70], ['penguin', 'EMPEROR PENGUIN', 30], ['dog', 'DOG', 25], ['cat', 'CAT', 4.5], ['hamster', 'HAMSTER', .15], ['mouse', 'MOUSE', .02]];
const WORLDS = [['#8FD6FF', '#E6F8FF', '#5DB75A', '#143A52'], ['#FFB36B', '#FFE9C9', '#C9763A', '#5A2608'], ['#2B1B5E', '#6B3FA8', '#22104A', '#0E0626'], ['#FF9CC2', '#FFE3EE', '#D85A92', '#5E1238'], ['#0E3B4F', '#2A8FA3', '#0A2A38', '#031820'], ['#C9F27B', '#F6FFDF', '#7FB23A', '#2F4A0C']];
let M, C, RN = [], TT, IM = {}, DEC = [];
const plural = s => ({ MOUSE: 'MICE', 'T. REX': 'T. REXES', BUS: 'BUSES', 'POLAR BEAR': 'POLAR BEARS' }[s] || s + 'S'), cap = s => s.replace(/\S+/g, w => /^(F1|T\.|VS)$/.test(w) ? w : w[0] + w.slice(1).toLowerCase());
async function loadPics(p) {   // obrázok sa oreže na skutočný obrys, aby sedel na zemi
  for (const k in p) { const im = new Image(); im.src = 'data:image/svg+xml;base64,' + btoa(unescape(encodeURIComponent(p[k].replace('<svg width="32" height="32"', '<svg width="384" height="384"')))); await im.decode();
    const c = document.createElement('canvas'); c.width = c.height = 384; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0, 384, 384); const d = x.getImageData(0, 0, 384, 384).data; let a = 384, b = 384, e = 0, g = 0;
    for (let i = 0; i < 384; i++) for (let j = 0; j < 384; j++) if (d[(i * 384 + j) * 4 + 3] > 30) { a = Math.min(a, j); e = Math.max(e, j); b = Math.min(b, i); g = Math.max(g, i); }
    IM[k] = { c, x: a, y: b, w: e - a + 1, h: g - b + 1 }; }
}
// spodný stred v (x, y), do štvorca size; flip = otočiť doprava
function pic(k, x, y, size, o = {}) { const m = IM[k], q = size / Math.max(m.w, m.h), w = m.w * q, h = m.h * q; X.save(); X.translate(x, y); if (o.rot) X.rotate(o.rot); X.scale((o.flip ? -1 : 1) * (o.sx || 1), o.sy || 1); X.drawImage(m.c, m.x, m.y, m.w, m.h, -w / 2, -h, w, h); X.restore(); return h; }
async function setup(D) {
  const r = RNG(D.seed || 1); M = D.mode; C = WORLDS[D.world % WORLDS.length]; await loadPics(D.pics); for (let i = 0; i < 30; i++) DEC.push([r() * W, r() * 1500, r.range(20, 90), r()]);
  let t = 0, title, desc;
  if (M === 'speed') {
    const key = D.set, pool = SPEED[key][1].slice(); let best = null; TT = 0;
    for (let k = 0; k < 4; k++) {
      let L; for (let q = 0; q < 300; q++) { L = pool.slice().sort(() => r() - .5).slice(0, 4); if (k === 3) L = best.concat(L.filter(z => !best.includes(z))).slice(0, 4).sort(() => r() - .5); const v = L.map(z => z[2]).sort((a, b) => b - a); if (v[0] > v[1] * 1.08 && v[1] < v[0] * .97 && new Set(v).size === 4) break; if (k === 3 && new Set(v).size === 4 && v[0] > v[1] * 1.02) break; }
      const v = Math.max(...L.map(z => z[2])), q = { a: t, L, v, win: L.findIndex(z => z[2] === v), g: k ? 1.6 : 2.4, run: 3.6 }; q.T = q.g + q.run + 1.9; RN.push(q);
      best = [...new Set(RN.map(z => z.L[z.win]))]; sfx(t + .05, 'pop'); for (let j = 0; j < 3; j++) sfx(t + q.g - .9 + j * .3, 'tick'); sfx(t + q.g, 'go'); sfx(t + q.g + q.run, 'win'); t += q.T; }
    title = { land: ['Which Animal Wins the Race?', 'Real Animal Speeds: Pick the Winner', 'Can Usain Bolt Beat These Animals?'], sea: ['Fastest in the Ocean: Pick One', 'Shark vs Dolphin: Real Swimming Speeds'], machines: ['Real Top Speeds: Which Machine Wins?', 'Superbike vs F1 Car vs Train'], mixed: ['Animal vs Machine: Who Is Faster?', 'Horse vs Bus vs Superbike: Real Speeds'] }[key];
    if (key === 'land' && !RN.some(q => q.L.some(z => z[1] === 'USAIN BOLT'))) title.pop();
    if (key === 'sea' && !RN.some(q => ['MAKO SHARK', 'DOLPHIN'].every(n => q.L.some(z => z[1] === n)))) title.pop();
    if (key === 'machines' && !RN.some(q => ['SUPERBIKE', 'F1 CAR', 'BULLET TRAIN'].every(n => q.L.some(z => z[1] === n)))) title.pop();
    if (key === 'mixed' && !RN.some(q => ['HORSE', 'BUS', 'SUPERBIKE'].every(n => q.L.some(z => z[1] === n)))) title.pop();
    title = r.pick(title); desc = [...new Map(RN.flatMap(q => q.L).map(z => [z[1], z])).values()].sort((a, b) => b[2] - a[2]).map(z => `${cap(z[1])}: about ${z[2]} km/h`).join('\n') + '\nTop reported speeds.';
  } else {
    const used = new Set(); for (let k = 0; k < 3; k++) { let a, b, n, q = 0; do { a = r.pick(MASS); b = r.pick(MASS); n = Math.round(a[2] / b[2]); } while (++q < 2000 && (n < [3, 15, 200][k] || n > [40, 400, 400000][k] || used.has(a[1]) || used.has(b[1]) || a[2] < 100)); used.add(a[1]); used.add(b[1]);
      const o = { a: t, big: a, sm: b, n, g: 2, run: 5.2, T: 9.4, P: [] }; const cnt = Math.min(n, 90), sz = clamp(620 / Math.sqrt(cnt) * .82, 62, 230), per = Math.max(1, Math.floor(430 / (sz * .8))); let row = 0, i = 0;
      while (i < cnt) { const m = Math.max(1, per - Math.floor(row / 3)); for (let j = 0; j < m && i < cnt; j++, i++) o.P.push([(j - (m - 1) / 2) * sz * .8 + r.range(-6, 6), -row * sz * .62, r.range(-.25, .25), i / cnt]); row++; } o.sz = sz;
      const hh = (row - 1) * sz * .62 + sz; o.q = Math.min(1, 640 / hh); RN.push(o); sfx(t + .05, 'pop'); for (let i = 0; i < Math.min(cnt, 40); i++) sfx(t + 2 + 5.2 * Math.pow(i / Math.min(cnt, 40), .7), 'drop', { i }); sfx(t + 7.3, 'win'); t += o.T; }
    const h = RN[0]; title = `How Many ${cap(plural(h.sm[1]))} Weigh as Much as ${/^[AEIOU]/.test(h.big[1]) ? 'an' : 'a'} ${cap(h.big[1])}?`; desc = RN.map(o => `1 ${cap(o.big[1])} = about ${o.n.toLocaleString('en-US')} ${cap(plural(o.sm[1]))}`).join('\n') + '\nTypical adult weights.';
  }
  TT = t; return { frames: Math.round(TT * FPS), fps: FPS, kind: M, title, description: desc };
}
function back0(t) { const g = X.createLinearGradient(0, 0, 0, H); g.addColorStop(0, C[0]); g.addColorStop(1, C[1]); X.fillStyle = g; X.fillRect(0, 0, W, H); for (const [x, y, s, a] of DEC) { X.fillStyle = `rgba(255,255,255,${.12 + .2 * a})`; circle((x + t * 12 * (a + .3)) % (W + 200) - 100, y, s); X.fill(); } }
function head(a, b, n) { text(a, W / 2, 175, 92, '#fff', { stroke: 18, scol: C[3], maxw: 1000 }); text(b, W / 2, 285, 54, '#FFE14D', { stroke: 12, scol: C[3], maxw: 980 }); text(n, W / 2, 1850, 44, '#fff', { stroke: 10, scol: C[3] }); }
function chip(s, x, y, size, bg, k = 1) { X.save(); X.translate(x, y); X.scale(k, k); X.font = `900 ${size}px ${FONT}`; const w = X.measureText(s).width + size; X.fillStyle = bg; rrect(-w / 2, -size * .75, w, size * 1.5, size * .4); X.fill(); text(s, 0, 2, size, '#fff'); X.restore(); }
function frame(f) {
  const t = f / FPS, k = Math.max(0, RN.findIndex(q => t < q.a + q.T) < 0 ? RN.length - 1 : RN.findIndex(q => t < q.a + q.T)), q = RN[k], u = t - q.a; back0(t);
  if (M === 'speed') {
    const p = clamp((u - q.g) / q.run), LH = 330; head(k === 3 ? 'THE FINAL' : 'WHO IS FASTEST?', SPEED[DATA.set][0], `RACE ${k + 1}/4`);
    q.L.forEach((z, i) => { const y = 380 + i * LH, d = p * z[2] / q.v, x = 150 + 740 * d, run = u > q.g && p < 1 && z[2] > 1; X.fillStyle = i % 2 ? C[2] : rgba(hex(C[2]).map(v => v * .88)); X.fillRect(0, y, W, LH - 10); X.fillStyle = 'rgba(0,0,0,.16)'; X.fillRect(0, y + LH - 40, W, 30);
      for (let j = 0; j < 12; j++) { X.fillStyle = j % 2 ? '#fff' : '#14161F'; X.fillRect(970, y + j * (LH - 10) / 12, 26, (LH - 10) / 12); }
      const s = 190 * ease(clamp(u / .35 - i * .15)); if (s > 5) { X.fillStyle = 'rgba(0,0,0,.22)'; X.beginPath(); X.ellipse(x, y + LH - 38, s * .4, 12, 0, 0, 7); X.fill(); pic(z[0], x, y + LH - 38 - (run ? Math.abs(Math.sin(t * 13 + i)) * 16 : 0), s, { flip: !NOFLIP.has(z[0]), rot: run ? Math.sin(t * 13 + i) * .06 : 0 }); }
      const done = u > q.g + q.run + .15; text(z[1], 30, y + 42, 44, '#fff', { stroke: 10, scol: C[3], align: 'left', maxw: 560 });
      if (done) chip(`${z[2]} km/h`, 800, y + 46, 46, i === q.win ? '#17B35B' : 'rgba(0,0,0,.6)', back((u - q.g - q.run - .15) / .3)); });
    if (u < q.g) { const c = Math.ceil((q.g - u) / .3); if (q.g - u < .9) text(['GO', '1', '2', '3'][c] || '', W / 2, 1040, 300, '#fff', { stroke: 34, scol: C[3] }); else chip('PICK ONE!', 730, 1030, 76, '#14161F', back(u / .4)); }
    if (u > q.g + q.run) chip(`${q.L[q.win][1]} WINS!`, W / 2, 1735, 58, '#17B35B', Math.min(1, back((u - q.g - q.run) / .35)));
    return;
  }
  const e = clamp((u - q.g) / q.run), g = Math.pow(e, 1 / .7), c = Math.round(q.n * (e >= 1 ? 1 : g)), tilt = u < q.g ? .2 * ease(u / .6) : .2 * (1 - Math.pow(e, 3)), by = 1330;
  head('HOW MANY?', `${plural(q.sm[1])} vs 1 ${q.big[1]}`, `ROUND ${k + 1}/3`); X.fillStyle = C[2]; X.fillRect(0, 1560, W, H - 1560); X.fillStyle = 'rgba(0,0,0,.14)'; X.fillRect(0, 1560, W, 16); text(`ROUND ${k + 1}/3`, W / 2, 1850, 44, '#fff', { stroke: 10, scol: C[3] });
  X.fillStyle = C[3]; X.beginPath(); X.moveTo(W / 2, by); X.lineTo(W / 2 + 120, 1560); X.lineTo(W / 2 - 120, 1560); X.fill(); X.save(); X.translate(W / 2, by); X.rotate(-tilt); X.fillStyle = '#fff'; rrect(-510, -18, 1020, 36, 18); X.fill(); X.strokeStyle = C[3]; X.lineWidth = 8; X.stroke();
  pic(q.big[0], -270, -16, 430 * back(u / .4)); X.translate(265, -16); for (const [x, y, rot, w] of q.P) { const at = q.g + q.run * Math.pow(w, .7), d = u - at; if (d < 0) continue; const fall = Math.max(0, 1 - d / .28); pic(q.sm[0], x * q.q, y * q.q - fall * fall * 900, q.sz * q.q, { rot: rot * (1 + fall) }); } X.restore();
  if (u < q.g) chip('GUESS!', 800, 1010, 84, '#14161F', back((u - .3) / .35)); else { const z = e >= 1 ? 1 + .25 * (1 - clamp((u - q.g - q.run) / .3)) : 1; text(c.toLocaleString('en-US'), W / 2, 440, 170 * z, e >= 1 ? '#3DF08A' : '#fff', { stroke: 26, scol: C[3] }); }
  if (e >= 1) chip(`${q.n.toLocaleString('en-US')} ${plural(q.sm[1])}!`, W / 2, 1680, 58, '#17B35B', back((u - q.g - q.run) / .35));
}
const NOFLIP = new Set(['rocket', 'airplane', 'person_standing']);
function sound() {
  return renderSound(TT, { bpm: M === 'speed' ? 132 : 112, key: 52, prog: [[0, 4, 7], [-3, 0, 4], [-7, -3, 0], [-5, -1, 2]], vol: 1.1 }, (ac, d, t, kind, o) => {
    if (kind === 'pop') osc(ac, d, t, 420, 'sine', .4, .12, .004, 0, 900);
    if (kind === 'tick') osc(ac, d, t, 700, 'square', .16, .09);
    if (kind === 'go') { osc(ac, d, t, 1400, 'square', .2, .3); nz(ac, d, t, 3.4, .16, 'bandpass', 500, .8, .3, 0, 1800); }
    if (kind === 'drop') { osc(ac, d, t, 260 + (o.i || 0) * 14, 'triangle', .28, .1, .003, 0, 150); nz(ac, d, t, .05, .12, 'lowpass', 900); }
    if (kind === 'win') [0, 4, 7, 12].forEach((n, i) => osc(ac, d, t + i * .08, NOTE(72 + n), 'triangle', .32, .5));
  }, .5);
}
