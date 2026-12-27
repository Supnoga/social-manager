// Kvíz s odpočítavaním „Only 1% get all 5 right“ (21.12.2026, podľa skúšky 8-kviz-odpocitavanie).
// DATA: {qs:[{q, o:[3], a, qs, qe, cd0, cd1, as}], T, end, theme}. Časy z hlasu počíta Python (in quiz.py), tu len obraz + hudba + efekty.
const LOOKS = [['#120d29', '#05050f', '#2F7BFF', '#FF6B00', '#B45CFF'], ['#0B5FA5', '#05264A', '#FF3B5C', '#17B978', '#FF9F1C'], ['#A3195B', '#3D0930', '#2F7BFF', '#17B978', '#7A3CFF'], ['#0F7A5A', '#04332A', '#FF5C39', '#2F7BFF', '#C43CD9'], ['#C2461B', '#4A1406', '#1573E6', '#0FA36B', '#8E2DE2'], ['#4B2BC4', '#160A52', '#FF3B6B', '#00A8C6', '#FF8A00']];
let LK = LOOKS[0], COLS = LK.slice(2);
let D, TT;
function wrap(s, n = 18) { const out = []; let cur = ''; for (const w of s.split(' ')) { if (cur && (cur + ' ' + w).length > n) { out.push(cur); cur = w; } else cur = (cur + ' ' + w).trim(); } out.push(cur); return out; }
function setup(d) {
  D = d; TT = d.T; LK = LOOKS[(d.look || 0) % LOOKS.length]; COLS = LK.slice(2);
  for (const q of D.qs) { sfx(q.qs - .2, 'swoosh'); for (let k = 0; k < 3; k++) { sfx(q.cd0 + k * D.cd / 3, 'tick'); sfx(q.cd0 + k * D.cd / 3 + D.cd / 6, 'tock'); } sfx(q.cd1, 'buzz'); sfx(q.as, 'ding'); }
  return { frames: Math.round(TT * FPS), fps: FPS };
}
function frame(f) {
  const t = f / FPS;
  let g = X.createLinearGradient(0, 0, 0, H); g.addColorStop(0, LK[0]); g.addColorStop(1, LK[1]); X.fillStyle = g; X.fillRect(0, 0, W, H);
  [[200, 400, 420, '#2F7BFF'], [900, 1500, 520, '#B45CFF'], [850, 300, 300, '#FF6B00']].forEach(([bx, by, br, bc], j) => {
    const x = bx + 60 * Math.sin(t * .4 + j), y = by + 60 * Math.cos(t * .3 + j), c = hex(bc); const r = X.createRadialGradient(x, y, 0, x, y, br);
    r.addColorStop(0, rgba(c, .22)); r.addColorStop(1, rgba(c, 0)); X.fillStyle = r; X.fillRect(0, 0, W, H); });
  const Q = D.qs; let cur = null;
  for (let i = 0; i < Q.length; i++) if (Q[i].qs - .3 <= t && t < (i + 1 < Q.length ? Q[i + 1].qs - .3 : TT)) cur = i;
  if (cur === null) {
    // prvá snímka musí hneď povedať, že je to kvíz (26.12.2026): nadpis, bežiaci odpočet a možnosti prvej otázky, nič nenabieha z prázdna
    const k = 1 + .08 * (1 - ease(t / .4)); X.save(); X.translate(W / 2, 420); X.scale(k, k);
    text('ONLY 1%', 0, -110, 190, '#FFC300', { stroke: 18 }); text(`GET ALL ${Q.length} RIGHT`, 0, 60, 108, '#fff', { stroke: 14, maxw: 940 }); X.restore();
    if (D.theme) text(D.theme.toUpperCase(), W / 2, 630, 76, '#FF6B00', { stroke: 12, maxw: 980 });
    const u = (t % D.cd) / D.cd;
    X.lineWidth = 24; X.strokeStyle = 'rgba(255,255,255,.14)'; circle(W / 2, 860, 130); X.stroke();
    X.strokeStyle = '#17D17A'; X.lineCap = 'round'; X.beginPath(); X.arc(W / 2, 860, 130, -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * (1 - u * .999)); X.stroke();
    text(String(Math.max(1, 3 - Math.floor(u * 3))), W / 2, 862, 160, '#fff', { stroke: 12 });
    Q[0].o.forEach((o, j) => { const x = W / 2 + 10 * Math.sin(t * 3 + j * 1.4), y = 1130 + j * 190;
      X.fillStyle = 'rgba(0,0,0,.35)'; rrect(x - 422, y - 70, 860, 160, 40); X.fill(); X.fillStyle = COLS[j]; rrect(x - 430, y - 80, 860, 160, 40); X.fill();
      X.fillStyle = 'rgba(255,255,255,.95)'; circle(x - 340, y, 50); X.fill(); text('ABC'[j], x - 340, y, 60, COLS[j]); text(o, x + 40, y, 76, '#fff', { maxw: 600 }); });
    return;
  }
  const q = Q[cur], lt = t - q.qs;
  if (cur === Q.length - 1 && t >= D.end - .2) {
    const k = ease((t - D.end + .2) / .4), a = `rgba(255,255,255,${k})`, s = `rgba(0,0,0,${k})`;
    text('HOW MANY', W / 2, 760, 130, a, { stroke: 16, scol: s }); text('DID YOU GET?', W / 2, 900, 120, `rgba(255,195,0,${k})`, { stroke: 16, scol: s });
    text('Comment your score!', W / 2, 1080, 60, a, { weight: 700 }); return;
  }
  for (let j = 0; j < Q.length; j++) { X.fillStyle = j < cur ? '#17D17A' : j === cur ? '#FFC300' : 'rgba(255,255,255,.2)'; circle(W / 2 - (Q.length - 1) * 50 + j * 100, 170, 22); X.fill(); }
  text(`QUESTION ${cur + 1}`, W / 2, 270, 60, '#FFC300');
  const sl = ease(lt / .35), ls = wrap(q.q);
  ls.forEach((l, j) => text(l, W / 2 + (1 - sl) * 600, 420 + j * 100, 88, `rgba(255,255,255,${sl})`, { stroke: 12, scol: `rgba(0,0,0,${sl})`, maxw: 980 }));
  const cx = W / 2, cy = 420 + ls.length * 100 + 180;
  if (t >= q.cd0 && t < q.cd1 + .2) {
    const pr = Math.min(1, (t - q.cd0) / D.cd), num = Math.max(1, 3 - Math.floor((t - q.cd0) / (D.cd / 3)));
    X.lineWidth = 22; X.strokeStyle = 'rgba(255,255,255,.12)'; circle(cx, cy, 110); X.stroke();
    X.strokeStyle = pr < .5 ? '#17D17A' : pr < .8 ? '#FFC300' : '#FF3B30'; X.lineCap = 'round'; X.beginPath(); X.arc(cx, cy, 110, -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * (1 - pr)); X.stroke();
    text(String(num), cx, cy, 130 * (1 + .15 * (1 - ((t - q.cd0) % 1))), '#fff', { stroke: 10 });
  } else if (t >= q.cd1) text('TIME!', cx, cy, 110, '#FF3B30', { stroke: 12 });
  const reveal = t >= q.as - .05;
  q.o.forEach((o, j) => {
    const a = ease((lt - .2 - j * .12) / .3), y = cy + 240 + j * 200; if (a <= 0) return;
    const ok = j === q.a, base = reveal ? (ok ? '#17D17A' : '#40404d') : COLS[j];
    const s = (reveal && ok ? 1 + .06 * Math.sin(Math.min(1, (t - q.as) / .3) * Math.PI) : 1) * a;
    X.save(); X.translate(W / 2, y); X.scale(s, s);
    X.fillStyle = 'rgba(0,0,0,.35)'; rrect(-422, -70, 860, 160, 40); X.fill(); X.fillStyle = base; rrect(-430, -80, 860, 160, 40); X.fill();
    X.fillStyle = 'rgba(255,255,255,.95)'; circle(-340, 0, 50); X.fill(); text('ABC'[j], -340, 0, 60, base);
    text(o, 40, 0, 76, `rgba(255,255,255,${!reveal || ok ? 1 : .5})`, { maxw: 600 });
    if (reveal && ok) { X.strokeStyle = '#fff'; X.lineWidth = 14; X.lineCap = 'round'; X.beginPath(); X.moveTo(300, 0); X.lineTo(340, 40); X.lineTo(400, -40); X.stroke(); }
    X.restore();
  });
}
function sound() {
  return renderSound(TT, { bpm: 124, key: 60, vol: .8 }, (ac, d, t, kind) => {
    if (kind === 'swoosh') nz(ac, d, t, .25, .4, 'bandpass', 800, 1, .08, 0, 3000);
    if (kind === 'tick') osc(ac, d, t, 1000, 'sine', .5, .09, .001);
    if (kind === 'tock') osc(ac, d, t, 1500, 'sine', .25, .05, .001);
    if (kind === 'buzz') osc(ac, d, t, 400, 'square', .3, .35, .002, 0, 300);
    if (kind === 'ding') [76, 83, 88].forEach((m, j) => osc(ac, d, t + j * .07, NOTE(m), 'sine', .45, .7, .002));
  }, .4);
}
