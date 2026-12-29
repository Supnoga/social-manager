// Porovnanie veľkostí (21.12.2026): kamera sa plynule odďaľuje, každá vec v skutočnej mierke s menom a veľkosťou.
// Témy: od mravca po vesmír, planéty, najväčšie hviezdy. Všetko kreslené kódom.
const RSUN = 1.3927e9;
const THEMES = {
  universe: { title: ['ANT vs UNIVERSE', 'How small are we really?'], end: 'And we are on a tiny dot inside.', items: [
    ['ANT', '5 mm', .006, .0022, 'ant', '#5A2E1A'], ['MOUSE', '9 cm', .09, .04, 'mouse', '#9A8F86'], ['CAT', '46 cm', .46, .3, 'cat', '#F08A24'],
    ['HUMAN', '1.75 m', .55, 1.75, 'human', '#FF6B00'], ['GIRAFFE', '5.5 m', 3.2, 5.5, 'giraffe', '#E8B04A'], ['BLUE WHALE', '30 m', 30, 7, 'whale', '#3E6FB0'],
    ['STATUE OF LIBERTY', '93 m', 24, 93, 'liberty', '#5FB39A'], ['EIFFEL TOWER', '330 m', 125, 330, 'eiffel', '#8C6A4F'], ['BURJ KHALIFA', '828 m', 110, 828, 'burj', '#B8C7D9'],
    ['MOUNT EVEREST', '8,849 m', 22000, 8849, 'mountain', '#8A8F98'], ['THE MOON', '3,474 km', 3.474e6, 3.474e6, 'moon', '#BFBFBF'], ['EARTH', '12,742 km', 1.2742e7, 1.2742e7, 'earth', '#2F7BFF'],
    ['JUPITER', '139,820 km', 1.398e8, 1.398e8, 'jupiter', '#D9A066'], ['THE SUN', '1.39 million km', RSUN, RSUN, 'star', '#FFB300'],
    ['STEPHENSON 2-18', '3 billion km', 2.99e12, 2.99e12, 'star', '#FF4A2A'], ['MILKY WAY', '100,000 light-years', 9.46e20, 9.46e20, 'galaxy', '#BFA8FF'],
    ['OBSERVABLE UNIVERSE', '93 billion light-years', 8.8e26, 8.8e26, 'universe', '#9F7BFF']] },
  planets: { title: ['PLANETS vs SUN', 'Real size comparison'], end: 'The Sun is 99.8% of the Solar System.', items: [
    ['THE MOON', '3,474 km', 3.474e6, 0, 'moon', '#BFBFBF'], ['MERCURY', '4,879 km', 4.879e6, 0, 'rocky', '#9C8F86'], ['MARS', '6,779 km', 6.779e6, 0, 'rocky', '#C1440E'],
    ['VENUS', '12,104 km', 1.2104e7, 0, 'rocky', '#E3BB76'], ['EARTH', '12,742 km', 1.2742e7, 0, 'earth', '#2F7BFF'], ['NEPTUNE', '49,244 km', 4.9244e7, 0, 'gas', '#3E66F9'],
    ['URANUS', '50,724 km', 5.0724e7, 0, 'gas', '#7FD1E3'], ['SATURN', '116,460 km', 1.1646e8, 0, 'saturn', '#E3C98F'], ['JUPITER', '139,820 km', 1.398e8, 0, 'jupiter', '#D9A066'],
    ['THE SUN', '1.39 million km', RSUN, 0, 'star', '#FFB300']] },
  stars: { title: ['EARTH vs BIGGEST STARS', 'Wait for the last one...'], end: 'Earth is not even a pixel now.', items: [
    ['EARTH', '12,742 km', 1.2742e7, 0, 'earth', '#2F7BFF'], ['JUPITER', '139,820 km', 1.398e8, 0, 'jupiter', '#D9A066'], ['THE SUN', '1.39 million km', RSUN, 0, 'star', '#FFC23A'],
    ['SIRIUS A', '1.7 x the Sun', 1.71 * RSUN, 0, 'star', '#CFE3FF'], ['POLLUX', '9 x the Sun', 9.06 * RSUN, 0, 'star', '#FFB066'], ['ARCTURUS', '25 x the Sun', 25.4 * RSUN, 0, 'star', '#FF9A4A'],
    ['ALDEBARAN', '45 x the Sun', 45 * RSUN, 0, 'star', '#FF8A3D'], ['RIGEL', '79 x the Sun', 78.9 * RSUN, 0, 'star', '#AFCBFF'], ['ANTARES', '680 x the Sun', 680 * RSUN, 0, 'star', '#FF5A2A'],
    ['BETELGEUSE', '764 x the Sun', 764 * RSUN, 0, 'star', '#FF6A30'], ['VY CANIS MAJORIS', '1,420 x the Sun', 1420 * RSUN, 0, 'star', '#FF4A2A'], ['STEPHENSON 2-18', '2,150 x the Sun', 2150 * RSUN, 0, 'star', '#FF3A1A']] },
  moons: { title: ['MOONS vs EARTH', 'Real size comparison'], end: 'Ganymede is bigger than Mercury!', items: [
    ['DEIMOS', '12 km', 1.24e4, 0, 'rocky', '#A89A8C'], ['PHOBOS', '22 km', 2.2e4, 0, 'rocky', '#94826F'], ['MIMAS', '396 km', 3.96e5, 0, 'rocky', '#C9CDD2'], ['ENCELADUS', '504 km', 5.04e5, 0, 'moon', '#EAF6FF'],
    ['TRITON', '2,707 km', 2.707e6, 0, 'rocky', '#D8B9B0'], ['EUROPA', '3,122 km', 3.122e6, 0, 'rocky', '#D9C6A5'], ['OUR MOON', '3,474 km', 3.474e6, 0, 'moon', '#BFBFBF'], ['IO', '3,643 km', 3.643e6, 0, 'rocky', '#E8D44D'],
    ['CALLISTO', '4,821 km', 4.821e6, 0, 'rocky', '#7A6A5C'], ['TITAN', '5,150 km', 5.15e6, 0, 'gas', '#E0A23A'], ['GANYMEDE', '5,268 km', 5.268e6, 0, 'rocky', '#A8988A'], ['EARTH', '12,742 km', 1.2742e7, 0, 'earth', '#2F7BFF']] },
  mountains: { ground: 1, title: ['MOUNTAINS COMPARED', 'Wait for the one on Mars'], end: 'Olympus Mons: 2.5 x Mount Everest.', items: [
    ['BURJ KHALIFA', '828 m', 110, 828, 'burj', '#B8C7D9'], ['VESUVIUS', '1,281 m', 3400, 1281, 'hill', '#6E5A4A'], ['MOUNT OLYMPUS', '2,918 m', 7300, 2918, 'mountain', '#7D8A78'], ['MOUNT FUJI', '3,776 m', 9400, 3776, 'mountain', '#5C6F96'],
    ['MATTERHORN', '4,478 m', 9000, 4478, 'mountain', '#77808C'], ['KILIMANJARO', '5,895 m', 14700, 5895, 'mountain', '#8A7560'], ['DENALI', '6,190 m', 15500, 6190, 'mountain', '#8792A6'], ['ACONCAGUA', '6,961 m', 17400, 6961, 'mountain', '#9A7F6B'],
    ['K2', '8,611 m', 20000, 8611, 'mountain', '#6F7A8C'], ['MOUNT EVEREST', '8,849 m', 22000, 8849, 'mountain', '#8A8F98'], ['OLYMPUS MONS (MARS)', 'about 22 km', 90000, 21900, 'hill', '#C1440E']] },
  buildings: { ground: 1, title: ['TALLEST BUILDINGS', 'Real height comparison'], end: 'Burj Khalifa: 473 people tall.', items: [
    ['HUMAN', '1.75 m', .55, 1.75, 'human', '#FF6B00'], ['GIRAFFE', '5.5 m', 3.2, 5.5, 'giraffe', '#E8B04A'], ['STATUE OF LIBERTY', '93 m', 24, 93, 'liberty', '#5FB39A'], ['GREAT PYRAMID', '139 m', 230, 139, 'pyramid', '#D9B36C'],
    ['EIFFEL TOWER', '330 m', 125, 330, 'eiffel', '#8C6A4F'], ['EMPIRE STATE BUILDING', '443 m', 129, 443, 'burj', '#B59F84'], ['ONE WORLD TRADE CENTER', '541 m', 63, 541, 'burj', '#6FA3C9'], ['SHANGHAI TOWER', '632 m', 100, 632, 'tower', '#8FB8C9'],
    ['MERDEKA 118', '679 m', 90, 679, 'burj', '#7F93B8'], ['BURJ KHALIFA', '828 m', 110, 828, 'burj', '#B8C7D9']] },
  blackholes: { title: ['BLACK HOLES COMPARED', 'Wait for the last one...'], end: 'Size here means the event horizon.', items: [
    ['BLACK HOLE GAIA BH1', '57 km', 5.7e4, 0, 'hole', '#FF9A3D'], ['EARTH', '12,742 km', 1.2742e7, 0, 'earth', '#2F7BFF'], ['JUPITER', '139,820 km', 1.398e8, 0, 'jupiter', '#D9A066'], ['THE SUN', '1.39 million km', RSUN, 0, 'star', '#FFC23A'],
    ['SAGITTARIUS A*', '25 million km', 2.5e10, 0, 'hole', '#FFB04A'], ["NEPTUNE'S ORBIT", '9 billion km', 9e12, 0, 'orbit', '#7FA8FF'], ['M87*', 'about 38 billion km', 3.8e13, 0, 'hole', '#FF7A2A'], ['TON 618', 'up to 390 billion km', 3.9e14, 0, 'hole', '#FFD27A']] },
};
let O, XS, n, HOLD = 2.15, T0 = 1.0, TT, BASE = 1450, TH, STARS = [];
function setup(D) {
  const rnd = RNG(D.seed || 1); const key = THEMES[D.theme] ? D.theme : rnd.pick(Object.keys(THEMES)); TH = THEMES[key];
  O = TH.items.map(o => o.slice());
  if (O.length > 9) for (let q = rnd.pick([0, 1, 2]); q > 0; q--) O.splice(2 + Math.floor(rnd() * (O.length - 4)), 1);   // obmena: občas vynechá 1–2 objekty zo stredu
  for (const o of O) if (!o[3]) o[3] = o[2];
  n = O.length; HOLD = n > 14 ? 2.15 : 2.6; TT = T0 + n * HOLD + 2.5;
  XS = [0]; for (let i = 1; i < n; i++) XS.push(XS[i - 1] + O[i - 1][2] + .25 * Math.max(O[i][2], O[i - 1][2]) * (O[i][4] === 'star' || i >= 10 ? .15 : .4));
  for (let i = 0; i < 260; i++) STARS.push([rnd() * W, rnd() * H, rnd.range(.8, 2.4), rnd.range(.3, .9)]);
  for (let i = 1; i < n; i++) sfx(T0 + (i - 1) * HOLD + HOLD * .55, 'zoom', { i });
  sfx(T0 + (n - 1) * HOLD + HOLD * .55 + .9, 'boom');
  return { frames: Math.round(TT * FPS), fps: FPS, kind: 'sizecomp', theme: key, title: D.title || TH.title.join(': '),
    description: O.map(o => `${o[0].split(' ').map(w => w.length <= 2 || /\d/.test(w) ? w : w[0] + w.slice(1).toLowerCase()).join(' ')}: ${o[1]}`).join('\n'), tags: ['size comparison', 'comparison', 'scale', key] };
}
function key(k) { k = Math.min(k, n - 1); const w = O[k][2], h = O[k][3]; return [Math.log(Math.min(820 / h, 760 / w)), XS[k] + w / 2]; }
function cam(t) {
  if (t < T0) { const a = key(0); return [Math.exp(a[0]), a[1], 0, 0]; }
  const u = (t - T0) / HOLD, i = Math.min(n - 1, Math.floor(u)), fr = u - i, a = key(i), b = key(i + 1);
  const m = i < n - 1 ? ease((fr - .55) / .45) : 0, ls = a[0] + (b[0] - a[0]) * m;
  const cx = a[1] > 0 ? Math.exp(Math.log(a[1]) * (1 - m) + Math.log(b[1]) * m) : a[1] * (1 - m) + b[1] * m;
  return [Math.exp(ls), cx, i, m];
}
// 29.12.2026: skutočná 3D guľa s povrchom z kódu; vykreslí sa raz na objekt, potom sa už len mení veľkosť
const BK = {};
function skin(kind, c, seed) {
  const w = 1024, h = 512, cv = document.createElement('canvas'), bv = document.createElement('canvas'); cv.width = bv.width = w; cv.height = bv.height = h; const g = cv.getContext('2d'), b = bv.getContext('2d'), im = g.createImageData(w, h), bm = b.createImageData(w, h), R = RNG(seed), P = new Uint8Array(512), perm = Array.from({ length: 256 }, (_, i) => i).sort(() => R() - .5); for (let i = 0; i < 512; i++) P[i] = perm[i & 255];
  const ns = (x, y, z) => { const X0 = Math.floor(x), Y0 = Math.floor(y), Z0 = Math.floor(z), u = ease(x - X0), v = ease(y - Y0), q = ease(z - Z0), H3 = (i, j, k) => P[P[P[(X0 + i) & 255] + ((Y0 + j) & 255)] + ((Z0 + k) & 255)] / 255, L = (a, b, t) => a + (b - a) * t; return L(L(L(H3(0, 0, 0), H3(1, 0, 0), u), L(H3(0, 1, 0), H3(1, 1, 0), u), v), L(L(H3(0, 0, 1), H3(1, 0, 1), u), L(H3(0, 1, 1), H3(1, 1, 1), u), v), q); };
  const fb = (x, y, z, o = 5) => { let a = .5, t = 0, n = 0; for (let i = 0; i < o; i++) { t += a * ns(x, y, z); n += a; a *= .52; x *= 2.03; y *= 2.03; z *= 2.03; } return t / n; };
  const cr = kind === 'moon' || kind === 'rocky' ? Array.from({ length: 150 }, () => { const u = R() * 2 - 1, a = R() * 6.2832, q = Math.sqrt(1 - u * u); return [q * Math.cos(a), u, q * Math.sin(a), .02 + .13 * Math.pow(R(), 4)]; }) : [], mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const la = (y / h - .5) * Math.PI, lo = x / w * 6.2832, X1 = Math.cos(la) * Math.cos(lo), Y1 = -Math.sin(la), Z1 = Math.cos(la) * Math.sin(lo); let k, e = .5;
    if (kind === 'earth') { const n = fb(X1 * 1.7 + 5, Y1 * 1.7 + 5, Z1 * 1.7 + 5, 6), l = n > .52, cl = fb(X1 * 3 + 20, Y1 * 5 + 20, Z1 * 3 + 20), ice = Math.abs(Y1) + .1 * (n - .5) > .9; k = l ? mix([.16, .5, .2], [.72, .62, .36], clamp((fb(X1 * 4 + 9, Y1 * 4 + 9, Z1 * 4 + 9) - .42) * 5)) : mix([.02, .17, .5], [.08, .45, .78], clamp((n - .38) * 7)); if (ice) k = [.95, .97, 1]; k = mix(k, [1, 1, 1], clamp((cl - .55) * 6) * .9); e = l ? .5 + (n - .52) * 2 : .45; }
    else if (kind === 'jupiter' || kind === 'gas' || kind === 'saturn') { const w0 = fb(X1 * 2.4 + 8, Y1 * 5 + 8, Z1 * 2.4 + 8), str = kind === 'jupiter' ? 1 : kind === 'saturn' ? .55 : .3, q = .5 + .5 * Math.sin((Y1 + (w0 - .5) * .14 * str) * (kind === 'gas' ? 9 : 24)), q2 = fb(X1 * 2 + 3, Y1 * 26 + 3, Z1 * 2 + 3, 4); k = mix(c.map(v => v * .72), c.map(v => Math.min(1, v * 1.12 + .16)), clamp(.5 + (q * .65 + q2 * .7 - .65) * str * 1.2)); if (kind === 'jupiter') { const dx = Math.cos(lo - 1.9) > 0 ? Math.sin(lo - 1.9) / .3 : 9, dy = (Y1 + .34) / .13, d = dx * dx + dy * dy; if (d < 1.3) k = mix([.74, .28, .16], k, clamp((d - .7) * 2)); } }
    else if (kind === 'star') { const n = fb(X1 * 6 + 5, Y1 * 6 + 5, Z1 * 6 + 5), m2 = fb(X1 * 22 + 5, Y1 * 22 + 5, Z1 * 22 + 5, 3); k = mix([c[0] * .85, c[1] * .5, c[2] * .45], c.map(v => Math.min(1, v * 1.02 + .3)), clamp((n - .35) * 2.6) * .75 + m2 * .4); }
    else { const n = fb(X1 * 2.2 + 5, Y1 * 2.2 + 5, Z1 * 2.2 + 5, 6); e = n; let sh = .68 + .62 * n; for (const q of cr) { const d = Math.hypot(X1 - q[0], Y1 - q[1], Z1 - q[2]) / q[3]; if (d < 1.25) { const rim = d < .85 ? -.55 * (1 - d * d * .8) : .5 * (1 - Math.abs(d - 1) / .25); e += rim * .35; sh += rim * .13; } } k = c.map(v => Math.min(1, v * sh * 1.05)); }
    const o = (y * w + x) * 4; for (let i = 0; i < 3; i++) { im.data[o + i] = 255 * k[i]; bm.data[o + i] = 255 * clamp(e); } im.data[o + 3] = bm.data[o + 3] = 255; }
  g.putImageData(im, 0, 0); b.putImageData(bm, 0, 0); return [cv, bv];
}
function bake(kind, c) {
  const id = kind + c.map(v => v.toFixed(2)).join(); if (BK[id]) return BK[id]; if (!ST.R) ST.init({ alpha: true, dark: 1 }); ST.reset({ sunk: 3.4, envk: .32, sun: '#fff6e8', eye: [0, 0] }); ST.sun.castShadow = kind === 'saturn'; ST.S.background = null; ST.R.setClearColor(0, 0); ST.sun.position.set(-14, 11, 15); ST.sun.target.position.set(0, 0, 0);
  const rs = kind === 'saturn' ? 2.3 : 5, [a, b] = skin(kind, c, id.length * 97 + Math.round(c[0] * 1000)), t = new T3.CanvasTexture(a), bt = new T3.CanvasTexture(b); t.colorSpace = T3.SRGBColorSpace; t.anisotropy = 8;
  const m = kind === 'star' ? new T3.MeshBasicMaterial({ map: t, toneMapped: false }) : new T3.MeshStandardMaterial({ map: t, bumpMap: bt, bumpScale: kind === 'earth' ? 3 : 9, roughness: kind === 'earth' ? .55 : .9 }); if (kind !== 'star') m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', `float fr=pow(1.-max(0.,dot(normalize(vNormal),normalize(vViewPosition))),3.);outgoingLight+=vec3(${kind === 'earth' ? '.35,.6,1.' : '.25,.25,.28'})*fr*.6;\n#include <opaque_fragment>`); };
  const q = ST.add(new T3.Mesh(new T3.SphereGeometry(rs, 128, 80), m)); q.rotation.set(.18, kind === 'jupiter' ? 1.2 : .6, .12);
  if (kind === 'saturn') { const rc = document.createElement('canvas'); rc.width = 512; rc.height = 4; const g = rc.getContext('2d'), R = RNG(5); for (let i = 0; i < 512; i++) { const gap = i > 330 && i < 360; g.fillStyle = `rgba(${225 - R() * 60 | 0},${205 - R() * 60 | 0},${165 - R() * 50 | 0},${gap ? .06 : .55 + .4 * R()})`; g.fillRect(i, 0, 1, 4); } const rt = new T3.CanvasTexture(rc); rt.colorSpace = T3.SRGBColorSpace; const ge = new T3.RingGeometry(rs * 1.25, rs * 2.15, 160, 1), po = ge.attributes.position, uv = ge.attributes.uv; for (let i = 0; i < po.count; i++) uv.setXY(i, (Math.hypot(po.getX(i), po.getY(i)) / rs - 1.25) / .9, .5); const r = ST.add(new T3.Mesh(ge, new T3.MeshStandardMaterial({ map: rt, side: T3.DoubleSide, transparent: true, roughness: 1 }))); r.rotation.set(-1.22, .2, 0); }
  ST.C.updateMatrixWorld(); ST.R.render(ST.S, ST.C); const o = document.createElement('canvas'); o.width = o.height = 1080; o.getContext('2d').drawImage(ST.R.domElement, 0, 420, 1080, 1080, 0, 0, 1080, 1080); return (BK[id] = [o, 540 / (rs * 100)]);
}
function sphere(cx, cy, r, c, kind) {
  if (kind !== 'hole' && kind !== 'orbit' && window.THREE) { if (r > 6000) { X.fillStyle = rgba(c); circle(cx, cy, r); X.fill(); return; } if (kind === 'star') { X.save(); X.globalCompositeOperation = 'lighter'; const gl = X.createRadialGradient(cx, cy, r * .92, cx, cy, r * 1.5); gl.addColorStop(0, rgba(c, .75)); gl.addColorStop(.3, rgba(c, .28)); gl.addColorStop(1, rgba(c, 0)); X.fillStyle = gl; circle(cx, cy, r * 1.5); X.fill(); X.restore(); } const [o, k] = bake(kind, c); X.imageSmoothingQuality = 'high'; X.drawImage(o, cx - r * k, cy - r * k, 2 * r * k, 2 * r * k); return; }
  if (kind === 'hole') { const gl = X.createRadialGradient(cx, cy, r * .95, cx, cy, r * 1.35); gl.addColorStop(0, rgba(c, 1)); gl.addColorStop(.35, rgba(c, .55)); gl.addColorStop(1, rgba(c, 0)); X.fillStyle = gl; circle(cx, cy, r * 1.35); X.fill();
    X.fillStyle = '#000'; circle(cx, cy, r); X.fill(); return; }
  if (kind === 'orbit') { X.strokeStyle = rgba(c, .9); X.lineWidth = Math.max(2, r * .012); for (const q of [1, .64, .32, .17]) { circle(cx, cy, r * q); X.stroke(); } X.fillStyle = '#FFC23A'; circle(cx, cy, Math.max(3, r * .015)); X.fill(); return; }
  if (kind === 'star') { const gl = X.createRadialGradient(cx, cy, r * .9, cx, cy, r * 1.6); gl.addColorStop(0, rgba(c, .5)); gl.addColorStop(1, rgba(c, 0)); X.fillStyle = gl; circle(cx, cy, r * 1.6); X.fill(); }
  if (kind === 'saturn') { X.strokeStyle = rgba(c.map(v => v * .85), .9); X.lineWidth = Math.max(1, r * .18); X.beginPath(); X.ellipse(cx, cy, r * 2.1, r * .45, -.25, Math.PI, 2 * Math.PI); X.stroke(); }
  const g = X.createRadialGradient(cx - r * .35, cy - r * .35, r * .1, cx, cy, r); g.addColorStop(0, rgba(c.map(v => Math.min(1, v + .3)))); g.addColorStop(1, rgba(c.map(v => v * .45)));
  X.fillStyle = g; circle(cx, cy, r); X.fill();
  X.save(); circle(cx, cy, r); X.clip();
  if (kind === 'earth') { X.fillStyle = 'rgba(51,179,77,.9)'; for (const [a, b, rr] of [[-.3, -.2, .35], [.25, .1, .3], [-.1, .35, .22], [.4, -.4, .2]]) { circle(cx + a * r, cy + b * r, rr * r); X.fill(); }
    X.fillStyle = 'rgba(255,255,255,.6)'; circle(cx + .1 * r, cy - .55 * r, .25 * r); X.fill(); }
  if (kind === 'jupiter' || kind === 'gas' || kind === 'saturn') for (let j = 0; j < 9; j++) { X.fillStyle = kind === 'jupiter' ? `rgba(140,77,38,${j % 2 ? .35 : .15})` : `rgba(255,255,255,${j % 2 ? .12 : .04})`; X.fillRect(cx - r, cy + (-.8 + j * .2) * r, 2 * r, .13 * r); }
  if (kind === 'jupiter') { X.fillStyle = 'rgba(190,77,51,.8)'; X.beginPath(); X.ellipse(cx + .3 * r, cy + .35 * r, .22 * r, .12 * r, 0, 0, 7); X.fill(); }
  if (kind === 'moon' || kind === 'rocky') { X.fillStyle = 'rgba(80,80,80,.35)'; for (const [a, b, rr] of [[-.3, -.2, .15], [.3, .2, .2], [0, .5, .1], [.4, -.4, .12], [-.5, .3, .1]]) { circle(cx + a * r, cy + b * r, rr * r); X.fill(); } }
  X.restore();
  if (kind === 'saturn') { X.strokeStyle = rgba(c.map(v => v * .85), .9); X.lineWidth = Math.max(1, r * .18); X.beginPath(); X.ellipse(cx, cy, r * 2.1, r * .45, -.25, 0, Math.PI); X.stroke(); }
}
function drawObj(k, sx, sy, s) {
  const [name, lab, w, h, kind, col] = O[k], pw = w * s, ph = h * s;
  if (Math.max(pw, ph) < 1.2) return;
  const c = hex(col);
  if (['moon', 'earth', 'jupiter', 'star', 'rocky', 'gas', 'saturn', 'hole', 'orbit'].includes(kind)) return sphere(sx + pw / 2, sy - pw / 2, pw / 2, c, kind);
  if (kind === 'galaxy' || kind === 'universe') {
    const r = pw / 2, cx = sx + r, cy = sy - r, rg = RNG(kind === 'galaxy' ? 2 : 3);
    if (kind === 'universe') { const g = X.createRadialGradient(cx, cy, 0, cx, cy, r); g.addColorStop(0, 'rgba(64,31,115,.9)'); g.addColorStop(.85, 'rgba(31,15,77,.8)'); g.addColorStop(1, 'rgba(230,128,255,.9)'); X.fillStyle = g; circle(cx, cy, r); X.fill();
      for (let j = 0; j < 900; j++) { const px = rg.normal() * .45, py = rg.normal() * .45; if (Math.hypot(px, py) < .97) { X.fillStyle = 'rgba(204,179,255,.55)'; circle(cx + px * r, cy + py * r, Math.max(.6, r * .006)); X.fill(); } } }
    else { const g = X.createRadialGradient(cx, cy, 0, cx, cy, r * .35); g.addColorStop(0, 'rgba(255,242,204,.9)'); g.addColorStop(1, 'rgba(255,230,204,0)'); X.fillStyle = g; circle(cx, cy, r * .35); X.fill();
      for (let arm = 0; arm < 2; arm++) for (let j = 0; j < 700; j++) { const q = j / 700, a = arm * Math.PI + q * 4.2 + rg.normal() * .25, rad = r * (.08 + .92 * q) * (1 + rg.normal() * .05);
        X.fillStyle = `rgba(${200 + rg() * 55 | 0},180,255,${.55 * (1 - q * .6)})`; circle(cx + rad * Math.cos(a), cy + rad * Math.sin(a) * .9, Math.max(.6, r * .006)); X.fill(); } }
    return;
  }
  X.save(); X.translate(sx, sy); X.scale(pw, ph); X.fillStyle = rgba(c);
  const ell = (x, y, a, b) => { X.beginPath(); X.ellipse(x, y, a, b, 0, 0, 7); X.fill(); };
  const poly = p => { X.beginPath(); X.moveTo(p[0][0], p[0][1]); for (const q of p.slice(1)) X.lineTo(q[0], q[1]); X.closePath(); X.fill(); };
  if (kind === 'ant') { for (const x of [.3, .45, .6]) { poly([[x, -.5], [x - .12, -.02], [x - .09, -.02], [x + .03, -.5]]); poly([[x, -.5], [x + .12, -.02], [x + .15, -.02], [x + .03, -.5]]); }
    ell(.2, -.55, .2, .4); ell(.47, -.55, .12, .22); ell(.72, -.6, .13, .3); poly([[.8, -.8], [.98, -1], [.99, -.97], [.83, -.75]]); }
  else if (kind === 'mouse') { ell(.45, -.45, .4, .45); ell(.85, -.45, .15, .3); ell(.75, -.85, .1, .15); X.fillStyle = '#D99999'; poly([[.05, -.3], [-.25, -.1], [-.25, -.05], [.05, -.22]]); }
  else if (kind === 'cat') { ell(.45, -.55, .35, .3); ell(.85, -.75, .15, .22); poly([[.75, -.9], [.78, -1.05], [.85, -.92]]); poly([[.88, -.92], [.95, -1.05], [.97, -.88]]);
    for (const x of [.2, .3, .6, .68]) poly([[x, -.4], [x, 0], [x + .07, 0], [x + .07, -.4]]); poly([[.1, -.6], [0, -.95], [.05, -.97], [.15, -.65]]); }
  else if (kind === 'human') { ell(.5, -.9, .16, .09); poly([[.25, -.8], [.75, -.8], [.7, -.45], [.3, -.45]]); poly([[.3, -.47], [.48, -.47], [.46, 0], [.32, 0]]); poly([[.52, -.47], [.7, -.47], [.68, 0], [.54, 0]]);
    poly([[.25, -.8], [.15, -.42], [.22, -.42], [.33, -.75]]); poly([[.75, -.8], [.85, -.42], [.78, -.42], [.67, -.75]]); }
  else if (kind === 'giraffe') { ell(.35, -.48, .25, .1); poly([[.5, -.5], [.75, -.95], [.85, -.92], [.6, -.45]]); ell(.85, -.95, .12, .04);
    for (const x of [.15, .22, .45, .52]) poly([[x, -.45], [x, 0], [x + .05, 0], [x + .05, -.45]]); X.fillStyle = 'rgba(153,89,38,.9)'; for (const [x, y] of [[.25, -.5], [.4, -.45], [.33, -.55], [.62, -.65], [.7, -.8]]) ell(x, y, .03, .02); }
  else if (kind === 'whale') { ell(.45, -.5, .45, .45); poly([[.05, -.5], [-.08, -.95], [.02, -.6], [-.08, -.1]]); X.fillStyle = 'rgba(204,217,230,.5)'; ell(.55, -.25, .3, .15); }
  else if (kind === 'liberty') { poly([[.2, 0], [.8, 0], [.75, -.12], [.25, -.12]]); poly([[.3, -.12], [.7, -.12], [.62, -.45], [.38, -.45]]); poly([[.4, -.45], [.6, -.45], [.58, -.75], [.42, -.75]]); ell(.5, -.8, .07, .04);
    poly([[.55, -.72], [.6, -.95], [.65, -.95], [.6, -.7]]); X.fillStyle = '#FFB31A'; ell(.625, -.97, .04, .02); }
  else if (kind === 'eiffel') { poly([[0, 0], [.2, 0], [.5, -.35], [.8, 0], [1, 0], [.58, -.6], [.53, -1], [.47, -1], [.42, -.6]]); X.fillStyle = 'rgba(0,0,0,.25)'; poly([[.15, -.3], [.85, -.3], [.82, -.33], [.18, -.33]]); }
  else if (kind === 'burj') poly([[0, 0], [1, 0], [.85, -.25], [.7, -.5], [.6, -.75], [.52, -1], [.48, -1], [.4, -.75], [.3, -.5], [.15, -.25]]);
  else if (kind === 'pyramid') { poly([[0, 0], [.5, -1], [1, 0]]); X.fillStyle = 'rgba(0,0,0,.18)'; poly([[.5, -1], [1, 0], [.6, 0]]); }
  else if (kind === 'hill') { poly([[0, 0], [.2, -.45], [.38, -.93], [.46, -1], [.5, -.94], [.55, -1], [.63, -.93], [.8, -.45], [1, 0]]); X.fillStyle = 'rgba(0,0,0,.16)'; poly([[.55, -1], [.63, -.93], [.8, -.45], [1, 0], [.6, 0]]); }
  else if (kind === 'tower') { poly([[.05, 0], [.95, 0], [.82, -.5], [.7, -.96], [.62, -1], [.34, -.97], [.18, -.5]]); X.fillStyle = 'rgba(255,255,255,.22)'; for (let j = 1; j < 14; j++) X.fillRect(.2, -j * .068, .6, .012); }
  else if (kind === 'mountain') { poly([[0, 0], [.48, -1], [.55, -.9], [.62, -.95], [1, 0]]); X.fillStyle = 'rgba(255,255,255,.95)'; poly([[.39, -.8], [.48, -1], [.55, -.9], [.62, -.95], [.68, -.82], [.6, -.85], [.55, -.78], [.47, -.85]]); }
  X.restore();
}
function frame(f) {
  const t = f / FPS, [s, cx, idx, m] = cam(t);
  const space = TH.ground ? 0 : TH === THEMES.universe ? clamp((-1.6 - Math.log10(s)) / 1.6) : 1;
  const g = X.createLinearGradient(0, 0, 0, H), top = [.45, .7, .95].map((v, i) => v * (1 - space) + [.03, .05, .17][i] * space), bot = [.85, .92, 1].map((v, i) => v * (1 - space) + [.2, .09, .36][i] * space);
  g.addColorStop(0, rgba(top)); g.addColorStop(1, rgba(bot)); X.fillStyle = g; X.fillRect(0, 0, W, H);
  for (const [x, y, r, a] of STARS) { X.fillStyle = `rgba(255,255,255,${space * a})`; circle(x, y, r); X.fill(); }
  if (space < 1) { X.fillStyle = `rgba(77,140,64,${1 - space})`; X.fillRect(0, BASE, W, H - BASE); X.fillStyle = `rgba(56,107,51,${1 - space})`; X.fillRect(0, BASE, W, 14); }
  for (let k = 0; k < n && k <= idx + 1; k++) { const sx = W / 2 + (XS[k] - cx) * s; if (sx > W + 50 || sx + O[k][2] * s < -50) continue; drawObj(k, sx, BASE, s); }
  for (const k of [idx, idx + 1]) {   // vždy len jeden popis naraz, aby sa neprekrývali
    if (k < 0 || k >= n) continue; const w = O[k][2] * s, h = O[k][3] * s;
    if (Math.max(w, h) < 60 || Math.max(w, h) > 2400) continue;
    const a = Math.min(1, (Math.max(w, h) - 60) / 120) * (k === idx ? 1 - clamp(m * 2) : ease(clamp((m - .5) * 2))); if (a <= 0) continue;
    const sx = W / 2 + (XS[k] - cx) * s, ly = Math.max(520, BASE - h - 120), lx = Math.min(W - 300, Math.max(300, sx + w / 2));
    const mw = 2 * Math.min(lx, W - lx) - 40; text(O[k][0], lx, ly - 40, 54, '#fff', { stroke: 10, alpha: a, maxw: mw }); text(O[k][1], lx, ly + 18, 42, '#FFC300', { weight: 700, stroke: 8, alpha: a, maxw: mw });
  }
  text(TH.title[0], W / 2, 190, 100, '#fff', { stroke: 16, maxw: 1000 }); text(TH.title[1], W / 2, 300, 50, 'rgba(255,255,255,.9)', { weight: 700, stroke: 8, maxw: 1000 });
  const z = Math.log10(820 / O[0][3] / s); text(`ZOOM  x10^${Math.max(0, Math.round(z))}`, W / 2, 1800, 46, 'rgba(255,255,255,.85)', { weight: 700, stroke: 8 });
  const te = T0 + n * HOLD - .3;
  if (t > te) { const a = ease((t - te) / .6); X.fillStyle = `rgba(0,0,0,${.4 * a})`; X.fillRect(0, 1560, W, 140); text(TH.end, W / 2, 1630, 50, '#fff', { weight: 700, alpha: a, maxw: 1000 }); }
}
function sound() {
  return renderSound(TT, { bpm: 96, key: 50, prog: [[0, 3, 7], [-4, 0, 3], [-7, -3, 0], [-2, 2, 5]], vol: 1.2 }, (ac, d, t, kind, o) => {
    if (kind === 'zoom') { nz(ac, d, t, HOLD * .45, .35, 'bandpass', 300, 1.5, HOLD * .3, 0, 3000); osc(ac, d, t + HOLD * .45, NOTE(36 + o.i), 'sawtooth', .25, 1.1, .005);
      osc(ac, d, t + HOLD * .45, NOTE(72 + [0, 2, 4, 7, 9][o.i % 5]), 'triangle', .2, .5, .003); }
    if (kind === 'boom') { osc(ac, d, t, 80, 'sine', 1, 2.5, .01, 0, 30); nz(ac, d, t, 2.5, .6, 'lowpass', 400, 1, .01, 0, 60); }
  }, .5);
}
