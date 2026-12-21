// ASMR rezanie mydla v 3D (formát „Cubed Calm“). Všetko sa počíta z času t, žiadna AI.
// Nastavenie príde v window.CFG: {seed, palette, pattern, shape, toolA, toolB, finale, w, h}
import * as THREE from 'three';
import { RoomEnvironment } from './RoomEnvironment.js';

const CFG = Object.assign({ seed: 1, palette: 0, pattern: 'bands', shape: 'heart', toolA: 'cleaver', toolB: 'cleaver', finale: 'mound', w: 1080, h: 1920 }, window.CFG || {});
const W = CFG.w, H = CFG.h, FPS = 30;
let seed = (CFG.seed * 7919) % 2147483646 + 1; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

// ---------------- palety mydiel (4 vrstvy zdola nahor, pozadie, vnútro a jeho okraj) ----------------
export const PALETTES = [
  { name: 'Rainbow', L: ['#8c6bf2', '#4dccb3', '#ffa861', '#fff0cc'], bg: '#c7b3e6', in: '#ff4d8c', rim: '#ffffff' },
  { name: 'Lavender', L: ['#7d5bd6', '#a98bf0', '#d2c1fa', '#f5efff'], bg: '#bfd8ec', in: '#ffd84d', rim: '#ffffff' },
  { name: 'Mint', L: ['#2fae8f', '#5fd6b5', '#a9f0db', '#eefcf6'], bg: '#f2c9d8', in: '#ff6f91', rim: '#ffffff' },
  { name: 'Peach', L: ['#ff8a5c', '#ffad85', '#ffd2b5', '#fff3ea'], bg: '#b9d7f0', in: '#3fb6e0', rim: '#ffffff' },
  { name: 'Ocean', L: ['#1f6fd1', '#3fa3e8', '#8fd3f5', '#e8f8ff'], bg: '#f5dcb8', in: '#ffcf3f', rim: '#ffffff' },
  { name: 'Sunset', L: ['#e8457a', '#ff7a59', '#ffb24d', '#ffe7a8'], bg: '#b7c3f2', in: '#7b4dff', rim: '#fff6e0' },
  { name: 'Candy', L: ['#ff6fae', '#ffa3cf', '#9be3ff', '#fff2fa'], bg: '#c9f0d9', in: '#6a5cff', rim: '#ffffff' },
  { name: 'Galaxy', L: ['#2b1d6b', '#4b2fa8', '#7e57e8', '#c8b6ff'], bg: '#f3d6ea', in: '#ffd34d', rim: '#ffffff' },
  { name: 'Cherry Blossom', L: ['#f06b9a', '#ff9fbf', '#ffd0e0', '#fff5f8'], bg: '#c9e6c3', in: '#ffffff', rim: '#7a3b52' },
  { name: 'Lemon', L: ['#f2b705', '#ffd23f', '#ffe98a', '#fffbe0'], bg: '#c7d2f5', in: '#34c759', rim: '#ffffff' },
  { name: 'Matcha', L: ['#5e8c31', '#8cbf5a', '#c5e39b', '#f3fae6'], bg: '#f0cfc4', in: '#ff6f61', rim: '#ffffff' },
  { name: 'Berry', L: ['#7a1f5c', '#b8327f', '#e870a8', '#ffd6ea'], bg: '#c6ece6', in: '#3fe0c5', rim: '#ffffff' },
];
const PAL = PALETTES[CFG.palette % PALETTES.length];
const col3 = h => { const c = new THREE.Color(h); return `vec3(${c.r.toFixed(3)},${c.g.toFixed(3)},${c.b.toFixed(3)})`; };

// ---------------- renderer / scéna ----------------
const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
r.setSize(W, H); r.setPixelRatio(1);
r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap;
r.toneMapping = THREE.NeutralToneMapping; r.toneMappingExposure = 0.95;
r.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(r.domElement);
const scene = new THREE.Scene();
const BG = new THREE.Color(PAL.bg);
scene.background = BG; scene.fog = new THREE.Fog(BG, 45, 95);
const pm = new THREE.PMREMGenerator(r);
scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.45;
const cam = new THREE.PerspectiveCamera(34, W / H, .1, 300);
scene.add(new THREE.HemisphereLight('#fffaff', '#cdb6d8', 1.1));
const sun = new THREE.DirectionalLight('#fff6ee', 2.4); sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -15, right: 15, top: 15, bottom: -15, near: 1, far: 70 });
sun.shadow.radius = 5; sun.shadow.bias = -0.0005; sun.shadow.normalBias = 0.02;
scene.add(sun); scene.add(sun.target);
const fill = new THREE.DirectionalLight('#e6ecff', 0.7); fill.position.set(-12, 8, -6); scene.add(fill);
const floor = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.MeshStandardMaterial({ color: BG.clone().multiplyScalar(0.92), roughness: .95 }));
floor.rotation.x = -Math.PI / 2; floor.position.y = -0.36; floor.receiveShadow = true; scene.add(floor);
const board = new THREE.Mesh(new THREE.BoxGeometry(30, .35, 20), new THREE.MeshStandardMaterial({ color: '#fbf8fb', roughness: .28 }));
board.position.set(-0.5, -0.175, 0); board.receiveShadow = true; scene.add(board);

// ---------------- materiál mydla: farba podľa miesta v pôvodnom bloku ----------------
const SHAPES = {
  // 2D tvar v rovine (u = šírka, v = výška, približne -1..1); vráti < 0 vnútri
  heart: 'float a=u*u+vv*vv-1.0; float f=a*a*a-u*u*vv*vv*vv; return f; ',
  star: 'float ang=atan(u,v); float rr=length(vec2(u,v)); float k=0.55+0.45*pow(abs(cos(2.5*ang)),3.0)*1.0; return rr-k*0.95; ',
  planet: 'float rr=length(vec2(u,v)); float ring=abs(length(vec2(u*0.78,(v+u*0.3)*2.4))-0.82)-0.075; return min(rr-0.56, ring); ',
  smiley: 'float rr=length(vec2(u,v)); float e=min(length(vec2(u-0.32,v-0.25)),length(vec2(u+0.32,v-0.25)))-0.13; float m=abs(length(vec2(u,v+0.05))-0.48)-0.07; m=max(m,v+0.05); float hole=min(e,m); return max(rr-0.92,-hole); ',
  diamond: 'return abs(u)*1.0+abs(v-0.15)*0.85-0.85+ (v>0.45? (v-0.45)*1.6:0.0); ',
  flower: 'float ang=atan(u,v); float rr=length(vec2(u,v)); return rr-(0.5+0.38*pow(abs(cos(2.5*ang)),0.6));  ',
  moon: 'float a=length(vec2(u,v))-0.85; float b=length(vec2(u-0.42,v+0.15))-0.72; return max(a,-b); ',
  donut: 'float rr=length(vec2(u,v)); return abs(rr-0.62)-0.3; ',
};
const SHAPE_KEYS = Object.keys(SHAPES);
const shapeCode = SHAPES[CFG.shape] || SHAPES.heart;
const pattern = CFG.pattern;
const soapMat = new THREE.MeshStandardMaterial({ roughness: .5, metalness: 0 });
soapMat.onBeforeCompile = (sh) => {
  sh.vertexShader = sh.vertexShader
    .replace('#include <common>', '#include <common>\nattribute vec3 aOrig;\nvarying vec3 vBP;')
    .replace('#include <begin_vertex>', '#include <begin_vertex>\nvBP = aOrig + position + vec3(0.3,0.5,0.5);');
  sh.fragmentShader = sh.fragmentShader
    .replace('#include <common>', `#include <common>
varying vec3 vBP;
float hsh(vec3 p){ return fract(sin(dot(p, vec3(127.1,311.7,74.7)))*43758.5453); }
float shp(float u, float v){ float vv=-v; ${shapeCode} }
vec3 soapCol(vec3 p){
  float w = 0.12*sin(p.x*2.1+p.z*1.3) + 0.08*sin(p.z*2.7-p.x*0.9);
  ${pattern === 'swirl' ? 'w += 0.75*sin(p.z*1.1+p.x*0.6)+0.35*sin(p.z*2.3-p.x*1.7);' : ''}
  float h = p.y + w;
  vec3 c; vec3 L0=${col3(PAL.L[0])}, L1=${col3(PAL.L[1])}, L2=${col3(PAL.L[2])}, L3=${col3(PAL.L[3])};
  if (h < 1.7) c = L0; else if (h < 3.3) c = L1; else if (h < 4.7) c = L2; else c = L3;
  float edge = min(min(abs(h-1.7),abs(h-3.3)),abs(h-4.7));
  c = mix(vec3(1.0), c, smoothstep(0.03,0.07,edge));
  ${pattern === 'terrazzo' ? 'vec3 q=floor(p*4.0); float tz=hsh(q); vec3 jc=vec3(hsh(q+1.3),hsh(q+2.7),hsh(q+4.1))-0.5; if(tz>0.8 && length(fract(p*4.0)-0.5-jc*0.4)<0.2) c=mix(c, (tz>0.9? L0 : L3)*0.97, 0.9);' : ''}
  float sw = sin(p.x*1.7 + 3.0*sin(p.y*0.9+p.z*0.7) + p.z*0.8);
  c = mix(c, c*1.07+0.03, smoothstep(0.92,0.99,sw));
  float s = 1.0 - pow((p.x-3.0)/2.92, 2.0);
  if (s > 0.0) {
    float sc = 2.35*sqrt(s);
    float u = (p.z-3.0)/sc, v = (p.y-3.15)/sc;
    float f = shp(u, v);
    vec3 ic = ${col3(PAL.in)};
    float rr = length(vec2(u, v+0.1));
    vec3 hc = mix(ic*1.08, ic*0.78, smoothstep(0.2,1.1,rr));
    float sp = step(0.985, hsh(floor(p*22.0)));
    hc = mix(hc, vec3(1.0,0.95,0.97), sp*0.85);
    float rim = ${CFG.shape === 'heart' ? '0.018/sc+0.004' : '0.055/sc'};
    if (f < 0.0) c = hc; else if (f < rim) c = ${col3(PAL.rim)};
  }
  return c;
}`)
    .replace('vec4 diffuseColor = vec4( diffuse, opacity );', 'vec4 diffuseColor = vec4( soapCol(vBP), opacity );');
};

// ---------------- kúsky ----------------
const NS = 10, NY = 6, NZ = 6, TX = 0.6; const N = NS * NY * NZ;
const geo = new THREE.BoxGeometry(TX * 1.002, 1.002, 1.002);
const orig = new Float32Array(N * 3); const P = [];
for (let s = 0; s < NS; s++) for (let j = 0; j < NY; j++) for (let k = 0; k < NZ; k++) { const i = P.length, bx = 6 - TX * (s + 1); orig.set([bx, j, k], i * 3); P.push({ s, j, k, bx }); }
geo.setAttribute('aOrig', new THREE.InstancedBufferAttribute(orig, 3));
const inst = new THREE.InstancedMesh(geo, soapMat, N); inst.castShadow = inst.receiveShadow = true; inst.frustumCulled = false; scene.add(inst);

// ---------------- nástroje ----------------
const steel = new THREE.MeshStandardMaterial({ color: '#f2f5f8', metalness: 1, roughness: .28, envMapIntensity: 2.2 });
const dark = new THREE.MeshStandardMaterial({ color: '#2b2230', roughness: .55 });
function makeCleaver() {
  const g = new THREE.Group();
  const blade = new THREE.Mesh(new THREE.BoxGeometry(.06, 4.2, 9.4), steel); blade.position.set(0, 2.1, 0); blade.castShadow = true; g.add(blade);
  const edge = new THREE.Mesh(new THREE.BoxGeometry(.02, .25, 9.4), new THREE.MeshStandardMaterial({ color: '#fff', metalness: 1, roughness: .05 })); edge.position.set(0, .12, 0); g.add(edge);
  const handle = new THREE.Mesh(new THREE.CylinderGeometry(.32, .36, 4, 24), dark); handle.rotation.x = Math.PI / 2; handle.position.set(0, 3.5, 6.6); handle.castShadow = true; g.add(handle);
  for (const zz of [5.4, 6.6, 7.8]) { const rv = new THREE.Mesh(new THREE.CylinderGeometry(.07, .07, .7, 12), steel); rv.rotation.z = Math.PI / 2; rv.position.set(0, 3.5, zz); g.add(rv); }
  return g;
}
function makeWire() { // napnutý drôt v ráme (ako na syr)
  const g = new THREE.Group(); const wood = new THREE.MeshStandardMaterial({ color: '#c98a55', roughness: .6 });
  const wire = new THREE.Mesh(new THREE.CylinderGeometry(.025, .025, 9, 8), steel); wire.rotation.x = Math.PI / 2; g.add(wire);
  for (const zz of [-4.5, 4.5]) { const post = new THREE.Mesh(new THREE.BoxGeometry(.28, 5.5, .28), wood); post.position.set(0, 2.75, zz); post.castShadow = true; g.add(post); }
  const top = new THREE.Mesh(new THREE.BoxGeometry(.32, .32, 9.3), wood); top.position.set(0, 5.5, 0); top.castShadow = true; g.add(top);
  return g;
}
function makeSaw() { // kotúč s fialovým nábojom, točí sa
  const g = new THREE.Group(); const disc = new THREE.Group();
  const d = new THREE.Mesh(new THREE.CylinderGeometry(4, 4, .05, 96), steel); d.rotation.z = Math.PI / 2; d.castShadow = true; disc.add(d);
  const tg = new THREE.BoxGeometry(.06, .3, .3);
  for (let i = 0; i < 48; i++) { const a = i / 48 * Math.PI * 2; const t = new THREE.Mesh(tg, steel); t.position.set(0, Math.cos(a) * 4.05, Math.sin(a) * 4.05); t.rotation.x = -a + .6; disc.add(t); }
  const hub = new THREE.Mesh(new THREE.CylinderGeometry(.7, .7, .3, 32), dark); hub.rotation.z = Math.PI / 2; disc.add(hub);
  g.add(disc); g.userData.disc = disc; return g;
}
function makeGrid() { // rám s drôtmi v mriežke 6x6 (lis)
  const g = new THREE.Group(); const wg = new THREE.CylinderGeometry(.025, .025, 7.6, 6);
  for (let j = 1; j < NY; j++) { const w = new THREE.Mesh(wg, steel); w.rotation.x = Math.PI / 2; w.position.set(0.6 + j, 0, 0); g.add(w); }
  for (let k = 1; k < NZ; k++) { const w = new THREE.Mesh(wg, steel); w.rotation.z = Math.PI / 2; w.position.set(3.6, 0, k - 3); g.add(w); }
  const fm = new THREE.MeshStandardMaterial({ color: '#3a3346', metalness: .6, roughness: .35 });
  for (const [x, z, sx, sz] of [[3.6, -3.8, 7.9, .3], [3.6, 3.8, 7.9, .3], [-0.35, 0, .3, 7.9], [7.55, 0, .3, 7.9]]) { const b = new THREE.Mesh(new THREE.BoxGeometry(sx, .3, sz), fm); b.position.set(x, 0, z); b.castShadow = true; g.add(b); }
  const hd = new THREE.Mesh(new THREE.CylinderGeometry(.18, .18, 4, 12), fm); hd.position.set(3.6, 2, 0); g.add(hd);
  return g;
}
const toolA = CFG.toolA === 'wire' ? makeWire() : CFG.toolA === 'saw' ? makeSaw() : makeCleaver(); scene.add(toolA);
const toolB = CFG.toolB === 'grid' ? makeGrid() : (CFG.toolA === 'cleaver' ? toolA : makeCleaver()); if (toolB !== toolA) scene.add(toolB);

// ---------------- omrvinky ----------------
const NC = 700; const crumbs = new THREE.InstancedMesh(new THREE.BoxGeometry(.09, .06, .09), new THREE.MeshStandardMaterial({ roughness: .7 }), NC);
crumbs.castShadow = true; crumbs.frustumCulled = false; scene.add(crumbs);
const CR = [];
const crumbCols = [PAL.L[3], PAL.L[0], PAL.L[1], PAL.L[2], PAL.in].map(c => new THREE.Color(c));

// ---------------- časová os ----------------
const EV = [];
const CUTD = CFG.toolA === 'saw' ? 0.34 : 0.2;     // ako dlho nástroj prechádza mydlom
const cutT = []; { let t = 0.5, d = 1.05; for (let s = 0; s < NS; s++) { cutT.push(t); t += d; d = Math.max(0.62, d * 0.93); } }
const TF = 0.34; const landT = cutT.map(t => t + TF);
const endA = landT[NS - 1] + 0.35;
const chops = [];
let endB;
if (CFG.toolB === 'grid') {
  const t0 = endA + 0.7, dur = 1.3; for (let j = 1; j < NY; j++) chops.push({ t: t0 + dur, ax: 'x', at: j }); for (let k = 1; k < NZ; k++) chops.push({ t: t0 + dur, ax: 'z', at: k });
  chops.grid = { t0, dur }; endB = t0 + dur + 0.6;
} else {
  let t = endA + 0.55; for (let j = 1; j < NY; j++) { chops.push({ t, ax: 'x', at: j }); t += 0.34; } t += 0.55; for (let k = 1; k < NZ; k++) { chops.push({ t, ax: 'z', at: k }); t += 0.3; }
  endB = chops[chops.length - 1].t + 0.45;
}
const startC = endB + 0.2;
const FIN = CFG.finale;
const TOTAL_T = endB + (FIN === 'reassemble' ? 3.6 : 3.9);
window.TOTAL = Math.round(TOTAL_T * FPS);

const G = 0.07;
const ease = x => x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x);
const shiftX = (j, t) => { let o = 0; for (const c of chops) if (c.ax === 'x') o += (j >= c.at ? 1 : -1) * G / 2 * ease((t - c.t) / 0.12); return o; };
const shiftZ = (k, t) => { let o = 0; for (const c of chops) if (c.ax === 'z') o += (k >= c.at ? 1 : -1) * G / 2 * ease((t - c.t) / 0.12); return o; };

// finále: ciele kúskov
const order = P.map((p, i) => i).sort((a, b) => (P[b].s - P[a].s) || (rnd() - .5));
const tgt = new Array(N);
const JAR = { x: -3.2, z: 0, r: 4.3, h: 7.2 };
let jar = null;
if (FIN === 'jar') {
  jar = new THREE.Group();
  const glass = new THREE.MeshStandardMaterial({ color: '#ffffff', transparent: true, opacity: .16, roughness: .05, metalness: 0, envMapIntensity: 2.5, side: THREE.DoubleSide, depthWrite: false });
  const wall = new THREE.Mesh(new THREE.CylinderGeometry(JAR.r + .15, JAR.r + .15, JAR.h, 64, 1, true), glass); wall.position.y = JAR.h / 2; jar.add(wall);
  const rimM = new THREE.Mesh(new THREE.TorusGeometry(JAR.r + .15, .09, 12, 64), new THREE.MeshStandardMaterial({ color: '#ffffff', transparent: true, opacity: .45, roughness: .05 })); rimM.rotation.x = Math.PI / 2; rimM.position.y = JAR.h; jar.add(rimM);
  const bot = new THREE.Mesh(new THREE.CylinderGeometry(JAR.r + .15, JAR.r + .15, .12, 64), glass); bot.position.y = .06; jar.add(bot);
  jar.position.set(JAR.x, 0, JAR.z); scene.add(jar);
}
if (FIN === 'reassemble') {
  P.forEach((p, i) => { tgt[i] = { delay: (1 - (p.s / NS)) * 1.1 + rnd() * .3 + (p.j / NY) * .25 }; });
} else {
  let idx = 0; const cell = 1.22;
  for (let L = 0; idx < N; L++) {
    const R = FIN === 'jar' ? JAR.r - 0.55 : Math.max(2.5, 8.6 - L * 1.1); const off = (L % 2) * cell / 2; const cand = [];
    for (let gx = -12; gx <= 12; gx++) for (let gz = -12; gz <= 12; gz++) { const x = gx * cell + off, z = gz * cell + off * .7; const d = Math.hypot(x, z * (FIN === 'jar' ? 1 : 1.15)); if (d < R) cand.push([d + rnd() * .5, x, z]); }
    cand.sort((a, b) => a[0] - b[0]);
    const cx = FIN === 'jar' ? JAR.x : 3.6, cz = FIN === 'jar' ? JAR.z : 0;
    for (const c of cand) { if (idx >= N) break; tgt[order[idx]] = { x: cx + c[1] + (rnd() - .5) * .2, z: cz + c[2] + (rnd() - .5) * .2, y: .3 + L * .6 + (FIN === 'jar' ? .12 : 0), ry: (rnd() - .5) * .5 + (rnd() < .5 ? 0 : Math.PI / 2), flip: rnd() < .5, delay: (idx / N) * 1.6 + rnd() * .25 }; idx++; }
  }
}
const DURC = FIN === 'reassemble' ? 0.9 : 0.72;

// zvuk + omrvinky
cutT.forEach((t, s) => {
  EV.push([t - CUTD, 'swish', 0]); EV.push([t, 'cut', CUTD]); EV.push([landT[s], 'land', 0]);
  for (let c = 0; c < 14; c++) CR.push({ t0: t - 0.05 + rnd() * .08, x: 0.05 + (rnd() - .3) * .2, y: rnd() * 5.8, z: (rnd() - .5) * 6, vx: .5 + rnd() * 2.2, vy: rnd() * 2, vz: (rnd() - .5) * 1.5, col: rnd() });
  if (s < NS - 1) EV.push([t + 0.42, 'push', 0]);
});
if (CFG.toolB === 'grid') { EV.push([chops.grid.t0 + chops.grid.dur * 0.25, 'press', chops.grid.dur * 0.75]); EV.push([chops.grid.t0 + chops.grid.dur, 'thock', 0]); }
chops.forEach((c, n) => {
  if (CFG.toolB !== 'grid') { EV.push([c.t - 0.1, 'swish', 1]); EV.push([c.t, 'chop', 0]); }
  for (let q = 0; q < (CFG.toolB === 'grid' ? 10 : 16); q++) { const along = (rnd() - .5) * 6; CR.push({ t0: c.t - .03 + rnd() * .05, x: c.ax === 'x' ? 0.6 + c.at : 3.6 + along, y: 5.9 + rnd() * .2, z: c.ax === 'z' ? c.at - 3 : along, vx: (rnd() - .5) * 3, vy: 1 + rnd() * 2.5, vz: (rnd() - .5) * 3, col: rnd() }); }
});
if (CFG.toolA === 'saw') EV.push([0, 'motor', endA]);
P.forEach((p, i) => { const T = tgt[i]; EV.push([startC + T.delay + DURC, FIN === 'reassemble' ? 'snap' : 'tick', FIN === 'jar' ? 0.35 : (FIN === 'reassemble' ? 0.3 : T.x / 8)]); });
EV.sort((a, b) => a[0] - b[0]);
window.EVENTS = { total: TOTAL_T, ev: EV, toolA: CFG.toolA, toolB: CFG.toolB, finale: FIN };
CR.length = Math.min(CR.length, NC);

// ---------------- stav v čase t ----------------
const M = new THREE.Matrix4(), Qt = new THREE.Quaternion(), V = new THREE.Vector3(), S1 = new THREE.Vector3(1, 1, 1), E = new THREE.Euler(), ZA = new THREE.Vector3(0, 0, 1);
const QZ = new THREE.Quaternion().setFromAxisAngle(ZA, -Math.PI / 2);
function pushAt(t) {
  let k = 0; for (let s = 0; s < NS; s++) if (t >= cutT[s] + 0.42) k = s + 1;
  let p = TX * (k + 1); const s = k - 1;
  if (s >= 0 && s < NS - 1) p = TX * k + TX * ease((t - (cutT[s] + 0.42)) / 0.22);
  return p;
}
function stackPos(p, t) { return [1.1 + p.j + shiftX(p.j, t), TX * p.s + TX / 2, p.k + .5 - 3 + shiftZ(p.k, t)]; }
function blockPos(p, push) { return [p.bx + .3 - 6 + push, p.j + .5, p.k + .5 - 3]; }
function pieceMatrix(p, i, t) {
  const tc = cutT[p.s];
  if (t < tc) { const b = blockPos(p, pushAt(t)); V.set(b[0], b[1], b[2]); Qt.identity(); }
  else if (t < startC + tgt[i].delay) {
    const tau = t - tc; const th = Math.PI / 2 * Math.min(1, (tau / TF) ** 2);
    const land = Math.max(0, tau - TF); const bounce = tau > TF ? 0.09 * Math.abs(Math.sin(land * 22)) * Math.exp(-land * 11) : 0;
    const py = TX * p.s * ease(Math.min(1, tau / TF) ** 0.7) + bounce;
    const dx = -0.3, dy = p.j + .5; const c = Math.cos(th), sn = Math.sin(th);
    V.set(0.6 + dx * c + dy * sn, py - dx * sn + dy * c, p.k + .5 - 3); Qt.setFromAxisAngle(ZA, -th);
    if (tau >= TF) { const sp = stackPos(p, t); V.set(sp[0], sp[1] + bounce, sp[2]); }
  } else if (FIN === 'reassemble') {
    const T = tgt[i]; const u = Math.min(1, (t - startC - T.delay) / DURC); const sp = stackPos(p, startC + T.delay); const b = blockPos(p, TX);
    const e = ease(u);
    V.set(sp[0] + (b[0] - sp[0]) * e, sp[1] + (b[1] - sp[1]) * e + 2.6 * Math.sin(Math.PI * u), sp[2] + (b[2] - sp[2]) * e);
    Qt.slerpQuaternions(QZ, new THREE.Quaternion(), e);
  } else {
    const T = tgt[i]; const u = Math.min(1, (t - startC - T.delay) / DURC); const sp = stackPos(p, startC + T.delay);
    const x = sp[0] + (T.x - sp[0]) * ease(u), z = sp[2] + (T.z - sp[2]) * ease(u);
    const arc = FIN === 'jar' ? Math.max(0, JAR.h + 1.2 - Math.max(sp[1], T.y)) + 1.2 : 2.2;
    const y = sp[1] + (T.y - sp[1]) * u * u + arc * Math.sin(Math.PI * u) * (1 - u * .3);
    const lb = u >= 1 ? Math.max(0, t - startC - T.delay - DURC) : 0;
    V.set(x, y + (u >= 1 ? .1 * Math.abs(Math.sin(lb * 24)) * Math.exp(-lb * 12) : 0), z);
    E.set((T.flip ? Math.PI : 0) * ease(u), T.ry * ease(u), 0); Qt.setFromEuler(E); Qt.multiply(QZ);
  }
  M.compose(V, Qt, S1); return M;
}
const downCurve = (t, tc, dur, up = 0.32) => { const a = t - (tc - dur); if (a < 0 || a > dur + up) return null; return a < dur ? 1 - (a / dur) ** 1.6 : ((a - dur) / up) ** 0.8; };
function toolsAt(t) {
  // nástroj A (plátky)
  toolA.visible = t < endA + 0.6 || toolB === toolA;
  const back = FIN === 'reassemble' && t > TOTAL_T - 0.8 ? ease((TOTAL_T - t) / 0.8) : -1;   // slučka: nástroj sa vráti na začiatok
  if (CFG.toolA === 'saw') {
    toolA.userData.disc.rotation.x = -t * 40;
    let z = -8.5, y = 3.6;
    for (let s = 0; s < NS; s++) { const a = t - (cutT[s] - CUTD); const dir = s % 2 ? -1 : 1; if (t >= cutT[s] - CUTD) z = dir * (-8.5 + 17 * ease(Math.min(1, a / (CUTD + 0.12)))); }
    if (t > endA) y = 3.6 + (t - endA) * 12;
    if (back >= 0) { y = 3.6 + back * 10; z = -8.5; toolA.visible = true; }
    toolA.position.set(0, y, z);
  } else if (t < endA || toolB !== toolA) {
    let best = 1; for (const tc of cutT) { const d = downCurve(t, tc, CUTD); if (d !== null) best = Math.min(best, d); }
    toolA.position.set(0, -0.02 + best * 7.2 + (t > endA ? (t - endA) * 12 : 0), 0); toolA.rotation.set(0, 0, 0);
  }
  if (back >= 0 && CFG.toolA !== 'saw') { toolA.visible = true; toolA.position.set(0, 7.18 + back * 10, 0); toolA.rotation.set(0, 0, 0); if (toolB === toolA) return; }
  // nástroj B (kocky)
  if (t < endA) { if (toolB !== toolA) toolB.visible = false; return; }
  toolB.visible = true;
  if (CFG.toolB === 'grid') {
    const g = chops.grid; let y;
    if (t < g.t0) y = 12 - 5.8 * ease((t - endA) / (g.t0 - endA));
    else if (t < g.t0 + g.dur) y = 6.2 - 6.2 * ((t - g.t0) / g.dur) ** 1.2;
    else y = 0 + 11 * ease((t - g.t0 - g.dur - 0.15) / 0.6);
    toolB.position.set(0, y + 0.02, 0); toolB.visible = t < g.t0 + g.dur + 0.9;
    return;
  }
  let cur = null; for (const c of chops) { const d = downCurve(t, c.t, 0.14); if (d !== null && (cur === null || d < cur.d)) cur = { d, c }; }
  const firstZ = chops.find(c => c.ax === 'z').t; const zPhase = t > firstZ - 0.4;
  const ry = zPhase ? Math.PI / 2 * ease((t - (firstZ - 0.55)) / 0.35) : 0;
  const nx = chops.find(c => c.ax === 'x' && c.t + 0.35 > t) || chops.find(c => c.ax === 'x' && c.at === 5);
  const nz = chops.find(c => c.ax === 'z' && c.t + 0.3 > t) || chops[chops.length - 1];
  let x, z = 0, y = 6.05 + (cur ? cur.d : 1) * 4.5;
  if (!zPhase) x = 0.6 + nx.at; else { x = 2.6; z = nz.at - 3; }
  if (t < chops[0].t - 0.5) { const e = ease((t - endA) / 0.4); x = 1.6 * e; y = (toolB === toolA ? 7.2 : 12) + (10.5 - (toolB === toolA ? 7.2 : 12)) * e; }
  if (t > endB) y = 10.5 + (t - endB) * 14;
  toolB.position.set(x, y, z); toolB.rotation.set(0, ry, 0);
}
function camAt(t) {
  const fin = FIN === 'jar' ? [[-1.5, 3.2, 0.5], [-1.8, 2.6, 0.8]] : FIN === 'reassemble' ? [[-1.5, 3.2, 0], [-1.2, 3.4, 0]] : [[2.6, 1.8, 1.6], [2.4, 1.0, 1.8]];
  const finPos = FIN === 'reassemble' ? [[16.4, 15.6, 22.5], [18.6, 16.6, 25.4]] : [[18.7, 26.7, 26.1], [16.5, 25.6, 23.2]];
  const K = [
    [0, [18.6, 16.6, 25.4], [0.6, 3.4, 0]],
    [endA - 1, [16.7, 15.1, 22.5], [1.6, 3.6, 0]],
    [endA + .4, [16.7, 19.0, 21.0], [3.2, 4.6, 0]],
    [endB, [15.2, 19.5, 18.6], [3.4, 4.6, 0]],
    [endB + .9, finPos[0], fin[0]],
    [TOTAL_T, finPos[1], FIN === 'reassemble' ? [0.6, 3.4, 0] : fin[1]],
  ];
  let a = K[0], b = K[K.length - 1];
  for (let q = 0; q < K.length - 1; q++) if (t >= K[q][0] && t <= K[q + 1][0]) { a = K[q]; b = K[q + 1]; break; }
  const u = ease((t - a[0]) / Math.max(1e-3, b[0] - a[0]));
  cam.position.set(...a[1].map((v, q) => v + (b[1][q] - v) * u));
  cam.lookAt(...a[2].map((v, q) => v + (b[2][q] - v) * u));
}
const CM = new THREE.Matrix4();
function setT(t) {
  for (let i = 0; i < N; i++) inst.setMatrixAt(i, pieceMatrix(P[i], i, t));
  inst.instanceMatrix.needsUpdate = true;
  const nCut = cutT.filter(x => x < t).length;
  for (let q = 0; q < CR.length; q++) {
    const c = CR[q]; const a = t - c.t0; if (a < 0 || (FIN !== 'mound' && t > startC + 0.3)) { CM.makeScale(0, 0, 0); crumbs.setMatrixAt(q, CM); continue; }
    let y = c.y + c.vy * a - 4.9 * a * a; const onStack = c.x > 0.6 && c.x < 6.8 && Math.abs(c.z) < 3.3;
    const base = onStack ? (t < startC ? Math.min(6, TX * nCut) : 0) : 0;
    let tl = a; if (y < base + .035) { const A = -4.9, B = c.vy, C = c.y - base - .035; const disc = B * B - 4 * A * C; tl = disc > 0 ? (-B - Math.sqrt(disc)) / (2 * A) : a; y = base + .035; }
    tl = Math.min(tl, a);
    CM.makeTranslation(c.x + c.vx * tl, y, c.z + c.vz * tl); crumbs.setMatrixAt(q, CM);
    crumbs.setColorAt(q, crumbCols[Math.floor(c.col * crumbCols.length)]);
  }
  crumbs.instanceMatrix.needsUpdate = true; if (crumbs.instanceColor) crumbs.instanceColor.needsUpdate = true;
  toolsAt(t); camAt(t);
  if (jar) { const e = ease((t - endB + 0.4) / 0.5); jar.visible = e > 0; jar.scale.set(1, Math.max(0.001, e), 1); }
  sun.position.set(cam.position.x * .2 + 10, 22, 14); sun.target.position.set(1, 0, 0);
}
window.renderAt = (t, q = 0.92) => { setT(t); r.render(scene, cam); return r.domElement.toDataURL('image/jpeg', q); };
window.renderFrame = (i) => window.renderAt(i / FPS, 0.93);
window.SHAPE_KEYS = SHAPE_KEYS;
window.READY = true;
