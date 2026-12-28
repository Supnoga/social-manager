// Domino Bliss: satisfying domino chain reaction, everything from code (layout, fall, camera, sound).
// window.init(spec) -> info; window.renderFrame(i) -> jpeg dataURL; window.audioWav() -> wav base64.
import * as THREE from './three.module.min.js';
const W = 1080, H = 1920, FPS = 30;
const UH = 1, UT = 0.15, UW = 0.5, SP = 0.6, GAP = SP - UT;

// ---------- seeded random ----------
let _s = 1; const rnd = () => (_s = (_s * 16807) % 2147483647) / 2147483647;
const rr = (a, b) => a + (b - a) * rnd();
const lerp = (a, b, k) => a + (b - a) * k, sm = x => x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x);

// ---------- fall profile of a unit domino ----------
const prof = [];
{ const I = (UH * UH + UT * UT) / 3; let th = 0, om = 0.55; const dt = 0.0005;
  for (let i = 0; i < 400000 && th < Math.PI / 2; i++) { om += (UH / 2 * Math.sin(th) - UT / 2 * Math.cos(th)) / I * dt; th += om * dt; if (i % 2 === 0) prof.push(Math.min(th, Math.PI / 2)); } }
let TC = 0.085, PDT = 0, TFALL = 0;
function setSpeed(tc) { TC = tc; PDT = TC / prof.findIndex(v => v >= Math.asin(GAP / UH)); TFALL = prof.length * PDT; }
function freeTheta(tau, s) {
  if (tau <= 0) return 0; const q = Math.sqrt(s), k = tau / (PDT * q);
  if (k < prof.length - 1) { const i = Math.floor(k), f = k - i; return prof[i] * (1 - f) + prof[i + 1] * f; }
  const tb = (k - prof.length) * PDT; return Math.PI / 2 - 0.07 * Math.abs(Math.sin(tb * 22 / q)) * Math.exp(-tb * 9);
}
const timeToAngle = (a, s) => { const i = prof.findIndex(v => v >= a); return (i < 0 ? prof.length : i) * PDT * Math.sqrt(s); };

// ---------- layout ----------
let D = [], FOCUS = [], MODS = [];
function add(x, z, dx, dz, s, col, kind, plate = null) { const l = Math.hypot(dx, dz) || 1; D.push({ x, z, dx: dx / l, dz: dz / l, s, col, kind, plate, t: Infinity, front: -1, kids: [], lat: -1 }); return D.length - 1; }
function link(a, b) { D[a].kids.push(b); if (D[a].front < 0) D[a].front = b; }
function gapOf(a, b) { const A = D[a], B = D[b]; return (B.x - A.x) * A.dx + (B.z - A.z) * A.dz - A.s * UT / 2 - B.s * UT / 2; }
const contactDelay = (a, b) => timeToAngle(Math.asin(Math.min(0.99, Math.max(0.05, gapOf(a, b) / (D[a].s * UH)))), D[a].s);
let PAL;
const hueCol = (h, l) => new THREE.Color().setHSL(((h % 1) + 1) % 1, PAL.sat, l ?? PAL.light);
function lineAlong(poly, prev, colFn) {
  const ids = []; let acc = 0, last = poly[0], first = true;
  for (let i = 1; i < poly.length; i++) {
    const p = poly[i], seg = Math.hypot(p[0] - last[0], p[1] - last[1]); if (seg < 1e-6) continue;
    const dx = (p[0] - last[0]) / seg, dz = (p[1] - last[1]) / seg;
    let pos = first && prev < 0 ? 0 : SP - acc; first = false;
    while (pos <= seg) { const x = last[0] + dx * pos, z = last[1] + dz * pos; const id = add(x, z, dx, dz, 1, colFn(x, z, ids.length), 'line'); if (prev >= 0) link(prev, id); prev = id; ids.push(id); pos += SP; }
    acc = seg - (pos - SP); last = p;
  }
  return ids;
}
function extendTo(ids, tx, tz, colFn) { // make sure the chain reaches (tx,tz) within one spacing
  let L = D[ids[ids.length - 1]];
  while (Math.hypot(tx - L.x, tz - L.z) > SP * 0.9) { const dx = tx - L.x, dz = tz - L.z, l = Math.hypot(dx, dz); const id = add(L.x + dx / l * SP, L.z + dz / l * SP, dx, dz, 1, colFn(L.x, L.z + SP, 0), 'line'); link(ids[ids.length - 1], id); ids.push(id); L = D[id]; }
  return ids;
}
const bez = (p0, c1, c2, p3, n = 60) => { const o = []; for (let i = 0; i <= n; i++) { const t = i / n, u = 1 - t; o.push([0, 1].map(j => u * u * u * p0[j] + 3 * u * u * t * c1[j] + 3 * u * t * t * c2[j] + t * t * t * p3[j])); } return o; };
let head = -1, hueZ = 0;
const rainbow = (x, z) => hueCol(hueZ + z * PAL.hueRate);
function headPt() { const H0 = D[head]; return [H0.x, H0.z]; }

const PARTS = {
  line(p) { // wave / s-curve / straight that returns to the same x and heads +z
    const [x0, z0] = headPt(), L = p.len || 30, A = p.amp || 0, n = p.waves || 1, pts = [];
    for (let i = 0; i <= 200; i++) { const u = i / 200; pts.push([x0 + A * (1 - Math.cos(2 * Math.PI * n * u)) / 2 * (p.side || 1), z0 + u * L]); }
    const ids = lineAlong(pts, head, rainbow); head = ids[ids.length - 1]; return ids;
  },
  zigzag(p) { // sharp corners, smoothed a little
    const [x0, z0] = headPt(), seg = p.seg || 6, n = p.n || 4, A = p.amp || 4; let pts = [[x0, z0]];
    for (let k = 1; k <= n; k++) pts.push([x0 + (k % 2 ? A : -A) * (k === n ? 0 : 1), z0 + k * seg]);
    pts.push([x0, z0 + n * seg + 2]);
    const fine = []; for (let i = 0; i < pts.length - 1; i++) { const a = pts[i], b = pts[i + 1]; for (let k = 0; k < 20; k++) fine.push([lerp(a[0], b[0], k / 20), lerp(a[1], b[1], k / 20)]); } fine.push(pts[pts.length - 1]);
    // round the corners with a short moving average
    const sm2 = fine.map((q, i) => { let sx = 0, sz = 0, c = 0; for (let j = -4; j <= 4; j++) { const r = fine[Math.min(fine.length - 1, Math.max(0, i + j))]; sx += r[0]; sz += r[1]; c++; } return [sx / c, sz / c]; });
    sm2[0] = [x0, z0];
    const ids = lineAlong(sm2, head, rainbow); head = ids[ids.length - 1]; return ids;
  },
  // split tree that feeds a field: leaves end at the field's columns
  field(p) {
    const cols = p.cols || 44, rows = p.rows || 44, CS = 0.55, levels = p.levels ?? 3;
    const [hx, hz] = headPt(); const treeLen = levels ? 7.5 * levels + 3 : 4;
    const Z0 = hz + treeLen, colX = c => hx + (c - (cols - 1) / 2) * CS;
    const nLeaves = 2 ** levels; const leafCols = [];
    for (let k = 0; k < nLeaves; k++) leafCols.push(Math.round((k + 0.5) / nLeaves * cols - 0.5));
    const all = [];
    // recursive split
    function grow(nodeId, lo, hi, lvl, z) {
      if (lvl === levels) { const c = leafCols[lo]; const ids = extendTo(lineAlong(bez([D[nodeId].x, D[nodeId].z], [D[nodeId].x + D[nodeId].dx * 2, D[nodeId].z + D[nodeId].dz * 2], [colX(c), Z0 - 3], [colX(c), Z0 - SP * 0.98]), nodeId, rainbow), colX(c), Z0 - SP * 0.98, rainbow); all.push(...ids); return [{ id: ids.length ? ids[ids.length - 1] : nodeId, c }]; }
      const P = D[nodeId], nx = P.dz, nz = -P.dx, out = [];
      const mid = (lo + hi) / 2;
      [[lo, mid], [mid, hi]].forEach(([a, b], si) => {
        const sg = si ? 1 : -1; // the normal points to +x when heading +z: the low half goes to -x
        const kx = P.x + P.dx * SP + nx * 0.33 * sg, kz = P.z + P.dz * SP + nz * 0.33 * sg;
        const kid = add(kx, kz, P.dx + nx * sg * 0.35, P.dz + nz * sg * 0.35, 1, rainbow(kx, kz), 'line'); link(nodeId, kid); all.push(kid);
        const cx = (colX(leafCols[a]) + colX(leafCols[b - 1])) / 2, z2 = z + 7.5;
        if (lvl + 1 === levels) { out.push(...grow(kid, a, b, lvl + 1, z2)); return; }
        const ids = lineAlong(bez([kx, kz], [kx + (P.dx + nx * sg * 0.35) * 2.5, kz + 2.5], [cx, z2 - 2.5], [cx, z2]), kid, rainbow); all.push(...ids);
        out.push(...grow(ids.length ? ids[ids.length - 1] : kid, a, b, lvl + 1, z2));
      });
      return out;
    }
    const leaves = levels ? grow(head, 0, nLeaves, 0, hz) : (() => { const c = Math.round((cols - 1) / 2); const ids = extendTo(lineAlong([[hx, hz], [colX(c), Z0 - SP * 0.98]], head, rainbow), colX(c), Z0 - SP * 0.98, rainbow); all.push(...ids); return [{ id: ids[ids.length - 1], c }]; })();
    // picture (the camera looks along +z, so +x is on the left of the screen: columns go in reverse, otherwise words and flags are mirrored)
    const pic = drawPicture(p.picture || { kind: 'heart' }, cols, rows);
    const grid = []; const plainCol = new THREE.Color(PAL.fieldBody);
    for (let r = 0; r < rows; r++) { grid.push([]); for (let c = 0; c < cols; c++) { const id = add(colX(c), Z0 + r * SP, 0, 1, 1, plainCol, 'field', pic[r][cols - 1 - c]); grid[r].push(id); if (r) link(grid[r - 1][c], id); else D[id].lat = MODS.length; all.push(id); } }
    for (const lf of leaves) link(lf.id, grid[0][lf.c]);
    const mod = { type: 'field', ids: all, row0: grid[0], grid, cols, rows, CS, box: [colX(0) - 0.5, colX(cols - 1) + 0.5, Z0 - 0.5, Z0 + rows * SP + 0.5] };
    MODS.push(mod);
    // exit from the centre of the last row
    const ex = grid[rows - 1][Math.floor(cols / 2)];
    head = ex; mod.exit = ex; return all;
  },
  growth(p) {
    const steps = p.steps || 9, k = p.k || 1.35; let prev = head, s = D[head].s, z = D[head].z; const ids = [];
    // a few small ones first so the start of the growth is readable
    for (let i = 0; i < 4; i++) { z += SP; const id = add(D[prev].x, z, 0, 1, 1, new THREE.Color(PAL.accent), 'line'); link(prev, id); prev = id; ids.push(id); }
    for (let i = 0; i < steps; i++) {
      const ns = s * k, gap = 0.42 * s * UH; z = z + s * UT / 2 + gap + ns * UT / 2;
      const col = i === steps - 1 ? new THREE.Color(PAL.accent) : hueCol(PAL.growHue - i * 0.012, 0.52);
      const id = add(D[prev].x, z, 0, 1, ns, col, 'growth'); link(prev, id); prev = id; s = ns; ids.push(id);
    }
    head = prev; MODS.push({ type: 'growth', ids }); return ids;
  },
  spiral(p) { // spiral into the middle (ends the video)
    const [hx, hz] = headPt(), R = p.r || 10, rmin = 1.4, turns = p.turns || 4;
    const sx = hx, sz = hz + SP, cx = sx - R, cz = sz; const pts = [[hx, hz]];
    for (let i = 0; i <= turns * 400; i++) { const th = i / 400 * 2 * Math.PI, r = R - (R - rmin) * i / (turns * 400); pts.push([cx + r * Math.cos(th), cz + r * Math.sin(th)]); }
    const ids = lineAlong(pts, head, (x, z, n) => hueCol(hueZ + n * 0.006)); head = ids[ids.length - 1]; MODS.push({ type: 'spiral', ids }); return ids;
  },
};

// ---------- pictures for fields (drawn on a tiny canvas, one pixel per domino) ----------
const FLAGS = {
  DE: ['h', '#000000', '#dd0000', '#ffce00'], FR: ['v', '#0055a4', '#ffffff', '#ef4135'], IT: ['v', '#009246', '#ffffff', '#ce2b37'],
  AT: ['h', '#ed2939', '#ffffff', '#ed2939'], NL: ['h', '#ae1c28', '#ffffff', '#21468b'], BE: ['v', '#000000', '#fdda24', '#ef3340'],
  IE: ['v', '#169b62', '#ffffff', '#ff883e'], PL: ['h', '#ffffff', '#dc143c'], HU: ['h', '#ce2939', '#ffffff', '#477050'],
  RO: ['v', '#002b7f', '#fcd116', '#ce1126'], BG: ['h', '#ffffff', '#00966e', '#d62612'], LT: ['h', '#fdb913', '#006a44', '#c1272d'],
  EE: ['h', '#0072ce', '#000000', '#ffffff'], LU: ['h', '#ed2939', '#ffffff', '#00a1de'], UA: ['h', '#0057b7', '#ffd700'],
  ES: ['h', '#aa151b', '#f1bf00', '#f1bf00', '#aa151b'], LV: ['h', '#9e3039', '#9e3039', '#ffffff', '#9e3039', '#9e3039'],
  SE: ['x', '#006aa7', '#fecc00'], FI: ['x', '#ffffff', '#002f6c'], DK: ['x', '#c8102e', '#ffffff'], NO: ['x2', '#ba0c2f', '#ffffff', '#00205b'],
  CH: ['ch', '#da291c', '#ffffff'], CZ: ['cz', '#ffffff', '#d7141a', '#11457e'], GR: ['gr', '#0d5eaf', '#ffffff'],
};
function drawPicture(pic, cols, rows) {
  const S = 8, cv = document.createElement('canvas'); cv.width = cols * S; cv.height = rows * S; const g = cv.getContext('2d'), w = cv.width, h = cv.height;
  g.fillStyle = PAL.plateBg; g.fillRect(0, 0, w, h);
  const k = pic.kind;
  if (k === 'heart') {
    const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, pic.c1 || '#ff1f4b'); gr.addColorStop(1, pic.c2 || '#ff6b00'); g.fillStyle = gr;
    g.beginPath(); const cx = w / 2, sc = w / 2.9; for (let i = 0; i <= 200; i++) { const t = i / 200 * 2 * Math.PI; const x = 16 * Math.sin(t) ** 3, y = 13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t); g.lineTo(cx + x / 17 * sc, h * 0.47 - y / 17 * sc); } g.fill();
  } else if (k === 'star') {
    g.fillStyle = pic.c1 || '#ffc400'; g.beginPath(); for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? w * 0.19 : w * 0.46; g.lineTo(w / 2 + r * Math.cos(a), h * 0.53 + r * Math.sin(a)); } g.fill();
  } else if (k === 'smiley') {
    g.fillStyle = pic.c1 || '#ffcc00'; g.beginPath(); g.arc(w / 2, h / 2, w * 0.44, 0, 7); g.fill(); g.fillStyle = '#2b1b00';
    g.beginPath(); g.ellipse(w * 0.36, h * 0.38, w * 0.05, h * 0.085, 0, 0, 7); g.ellipse(w * 0.64, h * 0.38, w * 0.05, h * 0.085, 0, 0, 7); g.fill();
    g.lineWidth = w * 0.06; g.strokeStyle = '#2b1b00'; g.beginPath(); g.arc(w / 2, h * 0.52, w * 0.24, 0.15 * Math.PI, 0.85 * Math.PI); g.stroke();
  } else if (k === 'target') {
    const cs = pic.colors || ['#ff2d55', '#ffffff', '#ff2d55', '#ffffff', '#ff2d55']; cs.forEach((c, i) => { g.fillStyle = c; g.beginPath(); g.arc(w / 2, h / 2, w * 0.47 * (1 - i / cs.length), 0, 7); g.fill(); });
  } else if (k === 'rainbow') {
    for (let i = 0; i < 7; i++) { g.fillStyle = `hsl(${i * 45},90%,55%)`; g.beginPath(); g.arc(w / 2, h * 0.8, w * (0.48 - i * 0.045), Math.PI, 2 * Math.PI); g.lineTo(w / 2, h * 0.8); g.fill(); }
    g.fillStyle = PAL.plateBg; g.beginPath(); g.arc(w / 2, h * 0.8, w * 0.16, Math.PI, 2 * Math.PI); g.fill();
  } else if (k === 'text') {
    const txt = String(pic.value || 'WOW'); g.fillStyle = pic.c1 || '#ff6b00'; let fs = h * 0.7; g.font = `900 ${fs}px Inter, Arial Black, sans-serif`;
    while (g.measureText(txt).width > w * 0.9 && fs > 10) { fs *= 0.92; g.font = `900 ${fs}px Inter, Arial Black, sans-serif`; }
    g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, w / 2, h * 0.53);
  } else if (k === 'flag') {
    const f = FLAGS[pic.value] || FLAGS.DE, t = f[0], cs = f.slice(1);
    const fh = h * 0.66, fy = (h - fh) / 2; // flag 3:2 inside the square field
    if (t === 'h') cs.forEach((c, i) => { g.fillStyle = c; g.fillRect(0, fy + fh * i / cs.length, w, fh / cs.length + 1); });
    else if (t === 'v') cs.forEach((c, i) => { g.fillStyle = c; g.fillRect(w * i / cs.length, fy, w / cs.length + 1, fh); });
    else if (t === 'x' || t === 'x2') { g.fillStyle = cs[0]; g.fillRect(0, fy, w, fh); const cx = w * 0.36, bw = fh * (t === 'x2' ? 0.25 : 0.2); g.fillStyle = cs[1]; g.fillRect(cx - bw / 2, fy, bw, fh); g.fillRect(0, fy + fh / 2 - bw / 2, w, bw); if (t === 'x2') { const b2 = bw * 0.5; g.fillStyle = cs[2]; g.fillRect(cx - b2 / 2, fy, b2, fh); g.fillRect(0, fy + fh / 2 - b2 / 2, w, b2); } }
    else if (t === 'ch') { g.fillStyle = cs[0]; g.fillRect(w * 0.1, h * 0.1, w * 0.8, h * 0.8); g.fillStyle = cs[1]; g.fillRect(w * 0.42, h * 0.22, w * 0.16, h * 0.56); g.fillRect(w * 0.22, h * 0.42, w * 0.56, h * 0.16); }
    else if (t === 'cz') { g.fillStyle = cs[0]; g.fillRect(0, fy, w, fh / 2); g.fillStyle = cs[1]; g.fillRect(0, fy + fh / 2, w, fh / 2); g.fillStyle = cs[2]; g.beginPath(); g.moveTo(0, fy); g.lineTo(w * 0.5, fy + fh / 2); g.lineTo(0, fy + fh); g.fill(); }
    else if (t === 'gr') { for (let i = 0; i < 9; i++) { g.fillStyle = cs[i % 2]; g.fillRect(0, fy + fh * i / 9, w, fh / 9 + 1); } const q = fh * 5 / 9; g.fillStyle = cs[0]; g.fillRect(0, fy, q, q); g.fillStyle = cs[1]; g.fillRect(q * 0.4, fy, q * 0.2, q); g.fillRect(0, fy + q * 0.4, q, q * 0.2); }
  }
  const data = g.getImageData(0, 0, w, h).data, out = [];
  for (let r = 0; r < rows; r++) { out.push([]); for (let c = 0; c < cols; c++) { const px = Math.floor((c + 0.5) * S), py = Math.floor((rows - 1 - r + 0.5) * S), o = (py * w + px) * 4; out[r].push(new THREE.Color(`rgb(${data[o]},${data[o + 1]},${data[o + 2]})`)); } }
  return out;
}

// ---------- palettes / environments ----------
const PALS = {
  dark: { bg: '#15171c', floorA: '#3a3f4a', floorB: '#1a1c22', sat: 0.85, light: 0.55, fieldBody: '#e9e9e9', plateBg: '#f2f2f2', accent: '#ff6b00', growHue: 0.15, hueRate: 0.0155, exposure: 1.1, rough: 0.32, emissive: 0 },
  light: { bg: '#dfe3ea', floorA: '#f4f5f8', floorB: '#c9ced8', sat: 0.8, light: 0.55, fieldBody: '#ffffff', plateBg: '#ffffff', accent: '#ff6b00', growHue: 0.6, hueRate: 0.0155, exposure: 1.0, rough: 0.35, emissive: 0 },
  wood: { bg: '#2a1d14', floorA: '#8a5a35', floorB: '#4a2e1a', sat: 0.75, light: 0.55, fieldBody: '#f3ece2', plateBg: '#f6efe4', accent: '#ff6b00', growHue: 0.12, hueRate: 0.0155, exposure: 1.05, rough: 0.4, emissive: 0, grain: true },
  candy: { bg: '#ffd3e6', floorA: '#ffe9f3', floorB: '#f3a9cb', sat: 0.85, light: 0.58, fieldBody: '#ffffff', plateBg: '#ffffff', accent: '#ff2d8a', growHue: 0.9, hueRate: 0.012, exposure: 1.0, rough: 0.28, emissive: 0 },
  ocean: { bg: '#06283d', floorA: '#1b6a8c', floorB: '#0a3147', sat: 0.8, light: 0.6, fieldBody: '#e8f6ff', plateBg: '#f2fbff', accent: '#ffb300', growHue: 0.5, hueRate: 0.01, exposure: 1.1, rough: 0.2, emissive: 0 },
  sunset: { bg: '#4a1942', floorA: '#c2563d', floorB: '#5a1f3f', sat: 0.9, light: 0.6, fieldBody: '#fff1e0', plateBg: '#fff6ea', accent: '#ffd23f', growHue: 0.05, hueRate: 0.008, exposure: 1.1, rough: 0.35, emissive: 0 },
  mint: { bg: '#c9f0df', floorA: '#e9fbf3', floorB: '#94d3b8', sat: 0.75, light: 0.5, fieldBody: '#ffffff', plateBg: '#ffffff', accent: '#ff6b00', growHue: 0.4, hueRate: 0.014, exposure: 1.0, rough: 0.35, emissive: 0 },
  neon: { bg: '#05060a', floorA: '#141826', floorB: '#05060a', sat: 1.0, light: 0.55, fieldBody: '#20232c', plateBg: '#11131a', accent: '#ff6b00', growHue: 0.55, hueRate: 0.02, exposure: 1.15, rough: 0.25, emissive: 0.55 },
};

// ---------- trigger times ----------
function propagate(T0) {
  D.forEach(d => d.t = Infinity); D[0].t = T0; const done = new Set();
  for (let i = 0; i < D.length; i++) {
    const A = D[i];
    if (A.lat >= 0 && !done.has(A.lat)) { // first row of a field: wave spreads sideways from where the lines arrive
      done.add(A.lat); const m = MODS[A.lat], r0 = m.row0.map(id => D[id].t), lat = TC / SP * 1.1;
      m.row0.forEach((id, c) => { let b = Infinity; r0.forEach((v, c2) => { if (isFinite(v)) b = Math.min(b, v + Math.abs(c - c2) * m.CS * lat); }); D[id].t = b; });
    }
    if (!isFinite(A.t)) continue;
    for (const b of A.kids) { const tt = A.t + contactDelay(i, b); if (tt < D[b].t) D[b].t = tt; }
  }
}

// ---------- scene ----------
let renderer, scene, camera, sun, inst, pinst, marble, plateIdx = [], TH, order, frames = 0, CAM = [], out, g2, T_END = 0, INFO = {}, T0 = 1;
const PC = new THREE.Color(), M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), P = new THREE.Vector3(), S3 = new THREE.Vector3();
function bevelBox(w, h, d, r) { const sh = new THREE.Shape(); const x = -w / 2; sh.moveTo(x + r, 0); sh.lineTo(x + w - r, 0); sh.quadraticCurveTo(x + w, 0, x + w, r); sh.lineTo(x + w, h - r); sh.quadraticCurveTo(x + w, h, x + w - r, h); sh.lineTo(x + r, h); sh.quadraticCurveTo(x, h, x, h - r); sh.lineTo(x, r); sh.quadraticCurveTo(x, 0, x + r, 0); const g = new THREE.ExtrudeGeometry(sh, { depth: d - r, bevelEnabled: true, bevelThickness: r * 0.5, bevelSize: r * 0.3, bevelSegments: 2, curveSegments: 3 }); g.translate(0, 0, -d + r * 0.5); return g; }
function lean(a, b, phi) {
  const A = D[a], B = D[b], g = gapOf(a, b), tb = B.s * UT, h = A.s * UH, arg = ((g + tb) * Math.cos(phi) - tb) / h;
  if (arg > 1) return Math.PI / 2; if (arg < -1) return phi - Math.PI / 2; return Math.min(Math.PI / 2, phi + Math.asin(arg));
}
function solve(t) { for (const i of order) { const A = D[i]; let th = freeTheta(t - A.t, A.s); if (A.front >= 0 && t > A.t) th = Math.min(th, lean(i, A.front, TH[A.front])); TH[i] = Math.max(0, th); } }

window.init = (spec) => {
  _s = (spec.seed || 1) % 2147483646 + 1; PAL = PALS[spec.palette] || PALS.dark; setSpeed(spec.tc || 0.085); hueZ = spec.hue0 ?? rnd();
  D = []; MODS = [];
  add(0, 0, 0, 1, 1, rainbow(0, 0), 'line'); head = 0;
  for (const p of spec.parts) PARTS[p.type](p);
  T0 = 1.0; propagate(T0);
  order = D.map((d, i) => i).sort((a, b) => D[b].t - D[a].t);
  const last = D.reduce((m, d, i) => d.t > D[m].t ? i : m, 0);
  T_END = D[last].t + TFALL * Math.sqrt(D[last].s) + 0.3;
  const total = T_END + (spec.hold ?? 2.0); frames = Math.round(total * FPS);
  // ----- three.js -----
  renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setSize(W, H); renderer.setPixelRatio(1); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = PAL.exposure;
  scene = new THREE.Scene(); scene.background = new THREE.Color(PAL.bg); scene.fog = new THREE.Fog(PAL.bg, 70, 190);
  camera = new THREE.PerspectiveCamera(42, W / H, 0.1, 500);
  scene.add(new THREE.HemisphereLight('#ffffff', '#30343c', spec.palette === 'neon' ? 0.6 : 1.25));
  sun = new THREE.DirectionalLight('#fff4e6', spec.palette === 'neon' ? 1.2 : 2.6); sun.castShadow = true; sun.shadow.mapSize.set(4096, 4096);
  Object.assign(sun.shadow.camera, { near: 1, far: 220 }); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02; scene.add(sun, sun.target);
  const fill = new THREE.DirectionalLight('#9fc4ff', 0.6); fill.position.set(-30, 20, -10); scene.add(fill);
  const xs = D.map(d => d.x), zs = D.map(d => d.z), bx = [Math.min(...xs), Math.max(...xs)], bz = [Math.min(...zs), Math.max(...zs)];
  const ftex = (() => { const c = document.createElement('canvas'); c.width = c.height = 1024; const g = c.getContext('2d'); const gr = g.createRadialGradient(512, 512, 40, 512, 512, 512); gr.addColorStop(0, PAL.floorA); gr.addColorStop(1, PAL.floorB); g.fillStyle = gr; g.fillRect(0, 0, 1024, 1024);
    if (PAL.grain) { for (let y = 0; y < 1024; y += 2) { g.fillStyle = `rgba(0,0,0,${0.04 + 0.05 * Math.abs(Math.sin(y * 0.05 + Math.sin(y * 0.013) * 3))})`; g.fillRect(0, y, 1024, 2); } }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; })();
  const size = Math.max(bx[1] - bx[0], bz[1] - bz[0]) + 160;
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(size, size), new THREE.MeshStandardMaterial({ map: ftex, roughness: 0.6 }));
  floor.rotation.x = -Math.PI / 2; floor.position.set((bx[0] + bx[1]) / 2, 0, (bz[0] + bz[1]) / 2); floor.receiveShadow = true; scene.add(floor);
  const geo = bevelBox(UW, UH, UT, 0.04);
  const plateGeo = new THREE.PlaneGeometry(UW * 0.9, UH * 0.92); plateGeo.rotateY(Math.PI); plateGeo.translate(0, UH / 2, -UT - 0.002);
  const mat = new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: PAL.rough, metalness: 0.05 });
  if (PAL.emissive) { mat.emissive = new THREE.Color('#ffffff'); mat.emissiveIntensity = 0; mat.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n totalEmissiveRadiance = diffuseColor.rgb * ${PAL.emissive.toFixed(2)};`); }; }
  inst = new THREE.InstancedMesh(geo, mat, D.length); inst.castShadow = inst.receiveShadow = true;
  D.forEach((d, i) => inst.setColorAt(i, d.col));
  plateIdx = []; D.forEach((d, i) => d.plate && plateIdx.push(i));
  const pmat = new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: 0.4 });
  if (PAL.emissive) pmat.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n totalEmissiveRadiance = diffuseColor.rgb * 0.45;`); };
  pinst = new THREE.InstancedMesh(plateGeo, pmat, Math.max(1, plateIdx.length)); pinst.receiveShadow = true; pinst.count = plateIdx.length;
  plateIdx.forEach((di, k) => pinst.setColorAt(k, D[di].plate));
  scene.add(inst, pinst);
  marble = new THREE.Mesh(new THREE.SphereGeometry(0.32, 32, 16), new THREE.MeshStandardMaterial({ color: PAL.accent, roughness: 0.15, metalness: 0.3 })); marble.castShadow = true; scene.add(marble);
  TH = new Float32Array(D.length);
  buildCamera();
  out = document.createElement('canvas'); out.width = W; out.height = H; g2 = out.getContext('2d');
  INFO = { count: D.length, frames, duration: total, parts: spec.parts.map(p => p.type), picture: (spec.parts.find(p => p.type === 'field') || {}).picture || null, giant: Math.max(...D.map(d => d.s)) };
  return INFO;
};

// ---------- automatic camera: follows what is falling, wide when a lot falls at once ----------
const TANV = Math.tan(21 * Math.PI / 180), TANH = TANV * W / H;
function buildCamera() {
  const raw = []; let last = null;
  const focusOf = (t) => { // whole field just after it finished, last module at the end
    for (const m of MODS) if (m.type === 'field') { const te = Math.max(...m.grid[m.rows - 1].map(i => D[i].t)); if (t > te - 0.25 && t < te + 1.7) return m.box; }
    if (t > T_END - 0.2) { const m = MODS[MODS.length - 1]; if (m) { if (m.type === 'field') return m.box; const xs = m.ids.map(i => D[i].x), zs = m.ids.map(i => D[i].z + D[i].s * 0.5); return [Math.min(...xs) - 1, Math.max(...xs) + 1, Math.min(...zs) - 1, Math.max(...zs) + 1]; } }
    return null;
  };
  for (let f = 0; f <= frames; f++) {
    const t = f / FPS; let cx, cz, ex, ez, smax = 1;
    const box = focusOf(t);
    if (box) { cx = (box[0] + box[1]) / 2; cz = (box[2] + box[3]) / 2; ex = (box[1] - box[0]) / 2; ez = (box[3] - box[2]) / 2; for (const m of MODS) if (m.type === 'growth' && t > T_END - 0.3) smax = Math.max(...m.ids.map(i => D[i].s)); }
    else {
      let sx = 0, sz = 0, n = 0; const act = [];
      for (let i = 0; i < D.length; i++) { const a = t - D[i].t; if (a > -0.5 && a < 0.4) { act.push(i); sx += D[i].x; sz += D[i].z; n++; } }
      if (!n) { if (last) { raw.push(last); continue; } act.push(0); sx = D[0].x; sz = D[0].z - 2; n = 1; }
      cx = sx / n; cz = sz / n; const dx = act.map(i => Math.abs(D[i].x - cx)).sort((a, b) => a - b), dz = act.map(i => Math.abs(D[i].z - cz)).sort((a, b) => a - b);
      ex = dx[Math.floor(dx.length * 0.9)] + 1.5; ez = dz[Math.floor(dz.length * 0.9)] + 1.5; smax = Math.max(...act.map(i => D[i].s));
      cz += smax * 0.6;
    }
    const spread = Math.max(ex, ez);
    const pitch = (34 + 50 * sm((spread - 3) / 9)) * Math.PI / 180;
    const d = Math.max(9, smax * 3.2 + 6, ex / TANH * 1.12, ez * Math.sin(pitch) / TANV * 1.12);
    last = [cx, cz, d, pitch, Math.min(smax * 0.45, 6)]; raw.push(last);
  }
  // centred smoothing (looks ahead a little, no jerks)
  const R = Math.round(0.7 * FPS); CAM = raw.map((_, f) => { const o = [0, 0, 0, 0, 0]; let wsum = 0; for (let j = -R; j <= R; j++) { const q = raw[Math.min(raw.length - 1, Math.max(0, f + j))], w = Math.exp(-(j * j) / (2 * (R / 2) ** 2)); for (let k = 0; k < 5; k++) o[k] += q[k] * w; wsum += w; } return o.map(v => v / wsum); });
}
function camAt(f, t) {
  const [cx, cz, d, pitch, ty] = CAM[Math.min(CAM.length - 1, f)];
  const p = new THREE.Vector3(cx + Math.sin(t * 0.25) * d * 0.06, ty + d * Math.sin(pitch), cz - d * Math.cos(pitch));
  const l = new THREE.Vector3(cx, ty, cz + d * 0.06);
  for (const m of MODS) if (m.type === 'growth') { const gi = m.ids[m.ids.length - 1], tg = t - (D[gi].t + TFALL * Math.sqrt(D[gi].s)); if (tg > 0 && tg < 0.6) { const a = 0.025 * d * Math.exp(-tg * 8); p.x += Math.sin(tg * 70) * a; p.y += Math.cos(tg * 53) * a; } }
  return [p, l];
}
function updateInstances() {
  for (let i = 0; i < D.length; i++) { const d = D[i]; E.set(TH[i], Math.atan2(d.dx, d.dz), 0, 'YXZ'); Q.setFromEuler(E); P.set(d.x + d.dx * d.s * UT / 2, 0, d.z + d.dz * d.s * UT / 2); S3.set(d.s, d.s, d.s); M4.compose(P, Q, S3); inst.setMatrixAt(i, M4); }
  const PW = new THREE.Color(PAL.fieldBody);
  plateIdx.forEach((di, k) => { inst.getMatrixAt(di, M4); pinst.setMatrixAt(k, M4); PC.copy(PW).lerp(D[di].plate, sm((TH[di] - 0.5) / 0.6)); pinst.setColorAt(k, PC); });
  inst.instanceMatrix.needsUpdate = true; pinst.instanceMatrix.needsUpdate = true; if (pinst.instanceColor) pinst.instanceColor.needsUpdate = true;
}
function marbleAt(t) { const A = D[0], k = Math.min(1, t / T0), dist = (1 - k) * 7 + 0.42; marble.position.set(A.x - A.dx * dist, 0.32, A.z - A.dz * dist); marble.rotation.x = -k * 14; if (t > T0) marble.position.z -= Math.min(0.4, (t - T0) * 1.5); }
const fmt = n => n.toLocaleString('en-US');
function overlay(t) {
  let fallen = 0; for (const d of D) if (d.t <= t) fallen++;
  g2.textAlign = 'center'; g2.lineJoin = 'round';
  g2.font = '900 120px Inter, -apple-system, "SF Pro Display", "Helvetica Neue", Arial, sans-serif'; g2.lineWidth = 16; g2.strokeStyle = 'rgba(0,0,0,.85)'; g2.fillStyle = '#ffffff';
  const y = 300; g2.strokeText(fmt(fallen), W / 2, y); g2.fillText(fmt(fallen), W / 2, y);
  g2.font = '800 46px Inter, -apple-system, "SF Pro Display", "Helvetica Neue", Arial, sans-serif'; g2.lineWidth = 10; g2.fillStyle = PAL.accent;
  const lab = `OF ${fmt(D.length)} DOMINOES`; g2.strokeText(lab, W / 2, y + 66); g2.fillText(lab, W / 2, y + 66);
}
window.renderFrame = (f) => {
  const t = f / FPS; solve(t); updateInstances(); marbleAt(t);
  const [p, l] = camAt(f, t); camera.position.copy(p); camera.lookAt(l);
  const span = Math.max(25, p.distanceTo(l) * 0.8);
  sun.target.position.copy(l); sun.position.set(l.x + 25, 50, l.z - 22); sun.target.updateMatrixWorld();
  Object.assign(sun.shadow.camera, { left: -span, right: span, top: span, bottom: -span }); sun.shadow.camera.updateProjectionMatrix();
  renderer.render(scene, camera); g2.drawImage(renderer.domElement, 0, 0); overlay(t);
  return out.toDataURL('image/jpeg', 0.9);
};

// ---------- sound: every hit is a synthesised click (no files, no AI) ----------
window.audioWav = () => {
  const SR = 48000, total = frames / FPS, n = Math.ceil(total * SR) + SR; const L = new Float32Array(n), Rr = new Float32Array(n);
  _s = 7;
  const put = (t, sig, pan) => { const i0 = Math.floor(t * SR), gl = Math.sqrt(1 - pan), gr = Math.sqrt(pan); for (let j = 0; j < sig.length && i0 + j < n; j++) { L[i0 + j] += sig[j] * gl; Rr[i0 + j] += sig[j] * gr; } };
  const click = (s, amp) => {
    const len = Math.floor(0.05 * Math.sqrt(s) * SR), o = new Float32Array(len), f1 = rr(2100, 3300) / s ** 0.55, f2 = f1 * rr(1.45, 1.7), dec = 0.010 * s ** 0.6;
    for (let j = 0; j < len; j++) { const t = j / SR; let x = Math.sin(2 * Math.PI * f1 * t) * Math.exp(-t / dec) + 0.5 * Math.sin(2 * Math.PI * f2 * t) * Math.exp(-t / (dec * 0.6)) + 0.6 * (rnd() * 2 - 1) * Math.exp(-t / 0.0015);
      if (s > 1.5) x += 0.8 * Math.sin(2 * Math.PI * (140 / s ** 0.3) * t) * Math.exp(-t / (0.05 * Math.sqrt(s))); o[j] = amp * x; }
    return o;
  };
  D.forEach(d => { if (!isFinite(d.t)) return; put(d.t + rr(0, 0.004), click(d.s, d.kind === 'field' ? 0.13 : 0.45 * d.s ** 0.35), rr(0.3, 0.7)); });
  // the last big one lands: boom
  const gi = D.reduce((m, d, i) => d.s > D[m].s ? i : m, 0);
  if (D[gi].s > 3) { const tl = D[gi].t + TFALL * Math.sqrt(D[gi].s), len = 2.5 * SR, o = new Float32Array(len); let lp = 0; for (let j = 0; j < len; j++) { const t = j / SR; lp += ((rnd() * 2 - 1) - lp) * 0.02; o[j] = 1.6 * Math.sin(2 * Math.PI * (48 + 30 * Math.exp(-t * 6)) * t) * Math.exp(-t / 0.6) + 6 * lp * Math.exp(-t / 0.25); } put(tl, o, 0.5); }
  // marble rolling in
  { const len = Math.floor(T0 * SR), o = new Float32Array(len); let lp = 0; for (let j = 0; j < len; j++) { lp += ((rnd() * 2 - 1) - lp) * 0.005; o[j] = 6 * lp * Math.min(1, j / SR / 0.3); } put(0, o, 0.5); }
  // small room (comb + allpass), mixed in quietly
  const room = (x) => { const outp = new Float32Array(n); for (const [dl, fb] of [[1557, 0.7], [1617, 0.7], [1491, 0.7], [1422, 0.7]]) { const buf = new Float32Array(dl); let k = 0; for (let j = 0; j < n; j++) { const y = buf[k]; buf[k] = x[j] + y * fb; outp[j] += y * 0.25; k = (k + 1) % dl; } } return outp; };
  const rl = room(L), rR = room(Rr); let peak = 1e-6; for (let j = 0; j < n; j++) { L[j] += rl[j] * 0.12; Rr[j] += rR[j] * 0.12; peak = Math.max(peak, Math.abs(L[j]), Math.abs(Rr[j])); }
  const N = Math.floor(total * SR), buf = new ArrayBuffer(44 + N * 4), v = new DataView(buf);
  const ws = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
  ws(0, 'RIFF'); v.setUint32(4, 36 + N * 4, true); ws(8, 'WAVEfmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 2, true); v.setUint32(24, SR, true); v.setUint32(28, SR * 4, true); v.setUint16(32, 4, true); v.setUint16(34, 16, true); ws(36, 'data'); v.setUint32(40, N * 4, true);
  const g = 0.9 / peak; for (let j = 0; j < N; j++) { v.setInt16(44 + j * 4, Math.max(-1, Math.min(1, Math.tanh(L[j] * g * 1.3))) * 32767, true); v.setInt16(46 + j * 4, Math.max(-1, Math.min(1, Math.tanh(Rr[j] * g * 1.3))) * 32767, true); }
  let s = ''; const u8 = new Uint8Array(buf); for (let i = 0; i < u8.length; i += 32768) s += String.fromCharCode.apply(null, u8.subarray(i, i + 32768)); return btoa(s);
};
// the page gets its spec from data.json (served by the app)
const DATA = await (await fetch('data.json')).json();
window.DATA = DATA; window.INFO = window.init(DATA); window.TOTAL_FRAMES = window.INFO.frames;
window.READY = true;
