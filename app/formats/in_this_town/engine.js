import * as THREE from './three.module.min.js';
const QP = new URLSearchParams(location.search); const W = +QP.get('w') || 1080, H = +QP.get('h') || 1920, FPS = 30;
const D = await (await fetch('data.json')).json();
await (async () => { const f = new FontFace('LG', 'url(LuckiestGuy.ttf)'); await f.load(); document.fonts.add(f); })();

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H); renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(50, W / H, 0.1, 600);
const out = document.createElement('canvas'); out.width = W; out.height = H; const g = out.getContext('2d');

// ---------- materials ----------
const M = {}; const mat = c => (M[c] ||= new THREE.MeshStandardMaterial({ color: c, roughness: .55, metalness: 0 }));
const box = (w, h, d, c, x = 0, y = 0, z = 0, par = scene) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), typeof c === 'string' ? mat(c) : c); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; par.add(m); return m; };
const tex = (w, h, f) => { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; };

// ---------- lights ----------
const hemi = new THREE.HemisphereLight('#cfe8ff', '#6d8f4e', 1.1); scene.add(hemi);
const sun = new THREE.DirectionalLight('#fff3dd', 2.2); sun.position.set(40, 70, 50); sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -90, right: 90, top: 90, bottom: -90, far: 250 }); sun.shadow.bias = -0.0005; scene.add(sun);
const eyeLight = new THREE.PointLight('#ff2a2a', 0, 80, 1.5); scene.add(eyeLight);
const DAY = { bg: new THREE.Color('#8fd0ff'), fog: new THREE.Color('#bfe2ff') }, NIGHT = { bg: new THREE.Color('#0c1233'), fog: new THREE.Color('#141c45') };
scene.fog = new THREE.Fog('#bfe2ff', 90, 260); scene.background = new THREE.Color();
function setNight(n) {
  scene.background.copy(DAY.bg).lerp(NIGHT.bg, n); scene.fog.color.copy(DAY.fog).lerp(NIGHT.fog, n);
  hemi.intensity = 1.1 - .85 * n; sun.intensity = 2.2 - 2.0 * n; sun.color.set(n > .5 ? '#9fb4ff' : '#fff3dd');
  winLights.forEach(m => m.material.emissiveIntensity = n * 1.4);
}

// ---------- ground / town ----------
const ground = new THREE.Mesh(new THREE.PlaneGeometry(700, 700), mat('#5fbf4a')); ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
box(400, .1, 8, '#3d4048', 0, .05, 14); for (let x = -190; x < 190; x += 6) box(2.4, .12, .3, '#f4f1e6', x, .06, 14);
box(18, .14, 18, '#c9c3b6', 0, .07, 0);
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const houseCols = ['#ff7a59', '#ffd25e', '#7cc6ff', '#b58cff', '#ff9ccf', '#f2f2f2', '#9be38a'], roofCols = ['#c0392b', '#3a5a8c', '#6d4c41', '#2e7d32'];
const winLights = [];
function house(x, z, rot = 0) {
  const gr = new THREE.Group(); gr.position.set(x, 0, z); gr.rotation.y = rot; scene.add(gr);
  const w = 6 + rnd() * 2, h = 4 + rnd() * 2, c = houseCols[(rnd() * houseCols.length) | 0];
  box(w, h, 6, c, 0, h / 2, 0, gr);
  const roof = new THREE.Mesh(new THREE.CylinderGeometry(0, 4.8, 2.6, 4, 1), mat(roofCols[(rnd() * 4) | 0])); roof.rotation.y = Math.PI / 4; roof.scale.set(w / 6.2, 1, 1); roof.position.y = h + 1.3; roof.castShadow = true; gr.add(roof);
  const wm = new THREE.MeshStandardMaterial({ color: '#cfe9ff', emissive: '#ffcc66', emissiveIntensity: 0 });
  for (const sx of [-1.5, 1.5]) { const wi = box(1.2, 1.2, .1, wm, sx, h * .6, 3.02, gr); winLights.push(wi); }
  box(1.1, 2, .1, '#6b4226', 0, 1, 3.03, gr);
}
function tree(x, z) { box(.6, 2, .6, '#7a4a2a', x, 1, z); box(2.6, 2.6, 2.6, '#2f9e44', x, 3.2, z); box(1.8, 1.4, 1.8, '#3cb553', x, 4.9, z); }
for (let x = -84; x <= 84; x += 12) for (let z = -72; z <= 48; z += 12) {
  if (Math.abs(x) < 14 && Math.abs(z) < 14) continue; if (z > 4 && z < 24) continue; if (x > -50 && x < -18 && z > 18 && z < 42) continue;
  if (rnd() < .72) house(x + rnd() * 2, z + rnd() * 2, z > 14 ? Math.PI : (rnd() < .5 ? 0 : Math.PI)); else tree(x + 3, z);
}
for (let i = 0; i < 40; i++) tree(-160 + rnd() * 320, 52 + rnd() * 6 > 56 ? -90 - rnd() * 40 : -90 - rnd() * 30);
for (let i = 0; i < 9; i++) { const m = new THREE.Mesh(new THREE.ConeGeometry(30 + rnd() * 25, 40 + rnd() * 30, 5), mat(i % 2 ? '#8aa3b8' : '#9db4c6')); m.position.set(-200 + i * 50, 18, -230 - rnd() * 40); scene.add(m); }
// school
box(22, 8, 10, '#e8d7b0', -34, 4, 30); box(23, 1, 11, '#a0442f', -34, 8.5, 30); box(6, 2.2, .3, '#ffffff', -34, 6, 24.8);
const schoolSign = new THREE.Mesh(new THREE.PlaneGeometry(5.6, 1.9), new THREE.MeshBasicMaterial({ map: tex(512, 170, (c, w, h) => { c.fillStyle = '#fff'; c.fillRect(0, 0, w, h); c.fillStyle = '#1d3d8f'; c.font = '120px LG'; c.textAlign = 'center'; c.fillText('SCHOOL', w / 2, 140); }) }));
schoolSign.position.set(-34, 6, 24.6); schoolSign.rotation.y = Math.PI; scene.add(schoolSign);

// ---------- tower ----------
const tower = new THREE.Group(); scene.add(tower);
const TH = 46;
{ const m = new THREE.Mesh(new THREE.CylinderGeometry(2.2, 4.2, TH, 6), new THREE.MeshStandardMaterial({ color: '#2a2d36', roughness: .4, metalness: .3 })); m.position.y = TH / 2; m.castShadow = true; tower.add(m);
  for (let y = 6; y < TH; y += 7) { const r = new THREE.Mesh(new THREE.CylinderGeometry(4.3 - y * .04, 4.3 - y * .04, .5, 6), new THREE.MeshStandardMaterial({ color: '#111', emissive: '#ff2020', emissiveIntensity: .9 })); r.position.y = y; tower.add(r); }
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(3.6, 2.4, 3, 6), mat('#1c1e25')); cap.position.y = TH + 1; tower.add(cap); }
const eye = new THREE.Group(); eye.position.y = TH + 5.5; tower.add(eye);
const sclera = new THREE.Mesh(new THREE.SphereGeometry(3.4, 32, 24), new THREE.MeshStandardMaterial({ color: '#f4f4f4', roughness: .2 })); eye.add(sclera);
const irisM = new THREE.MeshStandardMaterial({ color: '#ff1a1a', emissive: '#ff0000', emissiveIntensity: 1.6 });
const iris = new THREE.Mesh(new THREE.SphereGeometry(1.7, 24, 16), irisM); iris.scale.z = .35; iris.position.z = 3.0; eye.add(iris);
const pupil = new THREE.Mesh(new THREE.SphereGeometry(.85, 16, 12), new THREE.MeshBasicMaterial({ color: '#000' })); pupil.scale.z = .3; pupil.position.z = 3.45; eye.add(pupil);
const beamM = new THREE.MeshBasicMaterial({ color: '#ff3030', transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending });
const beam = new THREE.Mesh(new THREE.ConeGeometry(1, 1, 24, 1, true), beamM); scene.add(beam);
function aimBeam(from, to, rad, op) { const d = to.clone().sub(from), L = d.length(); beam.scale.set(rad, L, rad); beam.position.copy(from).add(to).multiplyScalar(.5); beam.quaternion.setFromUnitVectors(new THREE.Vector3(0, -1, 0), d.normalize()); beamM.opacity = op; }
const eyeWorld = () => eye.getWorldPosition(new THREE.Vector3());

// ---------- characters ----------
const faceCache = {};
function faceTex(kind, skin) {
  const k = kind + skin; if (faceCache[k]) return faceCache[k];
  return faceCache[k] = tex(256, 256, (c) => {
    c.fillStyle = skin; c.fillRect(0, 0, 256, 256); c.fillStyle = '#1a1a1a'; c.strokeStyle = '#1a1a1a'; c.lineWidth = 12; c.lineCap = 'round';
    const eyes = (ry = 22) => { c.beginPath(); c.ellipse(88, 105, 13, ry, 0, 0, 7); c.ellipse(168, 105, 13, ry, 0, 0, 7); c.fill(); c.fillStyle = '#fff'; c.beginPath(); c.arc(92, 96, 5, 0, 7); c.arc(172, 96, 5, 0, 7); c.fill(); c.fillStyle = '#1a1a1a'; };
    if (kind === 'happy') { eyes(); c.beginPath(); c.arc(128, 150, 42, .15 * Math.PI, .85 * Math.PI); c.stroke(); }
    if (kind === 'smug') { eyes(16); c.beginPath(); c.moveTo(70, 72); c.lineTo(105, 80); c.moveTo(186, 72); c.lineTo(151, 80); c.stroke(); c.beginPath(); c.arc(140, 150, 36, .1 * Math.PI, .6 * Math.PI); c.stroke(); }
    if (kind === 'shock') { eyes(28); c.beginPath(); c.ellipse(128, 180, 22, 30, 0, 0, 7); c.fill(); }
    if (kind === 'sad') { eyes(18); c.beginPath(); c.arc(128, 205, 36, 1.2 * Math.PI, 1.8 * Math.PI); c.stroke(); c.fillStyle = '#5fb7ff'; c.beginPath(); c.ellipse(170, 140, 8, 14, 0, 0, 7); c.fill(); }
    if (kind === 'sleep') { c.beginPath(); c.moveTo(72, 108); c.lineTo(104, 108); c.moveTo(152, 108); c.lineTo(184, 108); c.stroke(); c.beginPath(); c.arc(128, 165, 14, 0, 7); c.stroke(); }
    if (kind === 'angry') { eyes(16); c.lineWidth = 16; c.beginPath(); c.moveTo(66, 66); c.lineTo(108, 86); c.moveTo(190, 66); c.lineTo(148, 86); c.stroke(); c.lineWidth = 12; c.beginPath(); c.arc(128, 200, 34, 1.2 * Math.PI, 1.8 * Math.PI); c.stroke(); }
    if (kind === 'blank') { c.fillStyle = '#ff1a1a'; c.beginPath(); c.arc(88, 105, 16, 0, 7); c.arc(168, 105, 16, 0, 7); c.fill(); c.strokeStyle = '#1a1a1a'; c.beginPath(); c.moveTo(96, 170); c.lineTo(160, 170); c.stroke(); }
  });
}
function dude(o) {
  const skin = o.skin || '#f3c99b';
  const root = new THREE.Group(); scene.add(root); const s = { root, skin, face: o.face || 'happy' };
  const limb = (w, h, d, c, x, y) => { const p = new THREE.Group(); p.position.set(x, y, 0); root.add(p); box(w, h, d, c, 0, -h / 2, 0, p); return p; };
  s.lL = limb(.48, 1.05, .5, o.pants, -.26, 1.05); s.lR = limb(.48, 1.05, .5, o.pants, .26, 1.05);
  box(1.02, 1.05, .52, o.shirt, 0, 1.57, 0, root);
  if (o.tie) box(.16, .8, .05, '#c0392b', 0, 1.62, .28, root);
  s.aL = limb(.46, 1.05, .48, o.shirt, -.76, 2.07); s.aR = limb(.46, 1.05, .48, o.shirt, .76, 2.07);
  for (const a of [s.aL, s.aR]) box(.44, .3, .46, skin, 0, -.95, 0, a);
  s.head = new THREE.Group(); s.head.position.set(0, 2.12, 0); root.add(s.head);
  const fm = new THREE.MeshStandardMaterial({ map: faceTex(s.face, skin), roughness: .6 }), sm = mat(skin);
  s.faceMat = fm; box(.82, .78, .76, [sm, sm, sm, sm, fm, sm], 0, .42, 0, s.head);
  if (o.hair) { box(.9, .26, .84, o.hair, 0, .86, -.02, s.head); box(.9, .5, .2, o.hair, 0, .62, -.36, s.head); }
  if (o.cap) { box(.9, .24, .86, o.cap, 0, .88, 0, s.head); box(.9, .08, .45, o.cap, 0, .78, .55, s.head); }
  if (o.glasses) { box(.7, .08, .05, '#111', 0, .5, .41, s.head); box(.22, .2, .05, '#111', -.18, .5, .41, s.head); box(.22, .2, .05, '#111', .18, .5, .41, s.head); }
  if (o.bun) box(.4, .4, .4, o.hair, 0, 1.0, -.25, s.head);
  s.setFace = k => { if (s.face !== k) { s.face = k; fm.map = faceTex(k, skin); fm.needsUpdate = true; } };
  s.pose = () => { for (const p of [s.lL, s.lR, s.aL, s.aR]) p.rotation.set(0, 0, 0); s.head.rotation.set(0, 0, 0); root.position.y = 0; root.rotation.set(0, root.rotation.y, 0); };
  s.walk = (t, sp = 1) => { const a = Math.sin(t * 9 * sp) * .7; s.lL.rotation.x = a; s.lR.rotation.x = -a; s.aL.rotation.x = -a * .8; s.aR.rotation.x = a * .8; root.position.y = Math.abs(Math.cos(t * 9 * sp)) * .08; };
  s.idle = t => { s.aL.rotation.z = -.06 - Math.sin(t * 2) * .03; s.aR.rotation.z = .06 + Math.sin(t * 2) * .03; root.position.y = Math.sin(t * 2.4) * .02; };
  return s;
}
const kid = dude({ shirt: '#ff6b00', pants: '#24325e', hair: '#3b2416', face: 'smug' });
const mom = dude({ shirt: '#e84a8a', pants: '#3d3d55', hair: '#6b3b1e', bun: true, skin: '#f0c08e' });
const teacher = dude({ shirt: '#e9e9e9', pants: '#444', hair: '#9a9a9a', glasses: true, tie: true, skin: '#eab88a' });
const dad = dude({ shirt: '#2f6fd6', pants: '#3b3b3b', hair: '#4a2c17', skin: '#e9b98c' });
const mayor = dude({ shirt: '#1d1d24', pants: '#1d1d24', hair: '#bbbbbb', tie: true, skin: '#eab88a' });
const friend = dude({ shirt: '#27ae60', pants: '#2c3e50', cap: '#c0392b' });
const bully = dude({ shirt: '#c0392b', pants: '#222', hair: '#111', skin: '#d9a77a' }); bully.root.scale.setScalar(1.22);
const grandma = dude({ shirt: '#8e5bc7', pants: '#5a4a6a', hair: '#d8d8d8', bun: true, glasses: true, skin: '#f0c9a0' });
const girl = dude({ shirt: '#ff7eb6', pants: '#7b3f99', hair: '#f2c14e', bun: true, skin: '#f3c99b' });
const robot = dude({ shirt: '#9aa5b1', pants: '#6b7682', skin: '#c7d0d9' });
const CAST = { hero: kid, mom, dad, teacher, mayor, friend, bully, grandma, girl, robot };
const walkers = [0, 1, 2, 3, 4, 5].map(i => dude({ shirt: ['#3fa9f5', '#9b59b6', '#27ae60', '#e74c3c', '#f1c40f', '#1abc9c'][i], pants: ['#2c3e50', '#555', '#1f2a44', '#333', '#4a3b2a', '#22313f'][i], hair: ['#111', '#7a4a1e', null, '#d9a441', '#111', '#552'][i], cap: i === 2 ? '#c0392b' : null, face: 'sad' }));

// ---------- rooms (open front, window in back wall facing the tower) ----------
function room(x, wall, floor) {
  const gr = new THREE.Group(); gr.position.set(x, 0, 66); scene.add(gr);
  box(14, .3, 10, floor, 0, .15, 0, gr); box(14, .3, 10, '#f2efe8', 0, 8.15, 0, gr);
  box(5, 8, .3, wall, -4.5, 4, -5, gr); box(5, 8, .3, wall, 4.5, 4, -5, gr); box(4, 2.2, .3, wall, 0, 1.1, -5, gr); box(4, 2.6, .3, wall, 0, 6.7, -5, gr);
  box(.3, 8, 10, wall, -7, 4, 0, gr); box(.3, 8, 10, wall, 7, 4, 0, gr);
  box(4.2, .25, .4, '#ffffff', 0, 2.2, -4.9, gr); box(4.2, .25, .4, '#ffffff', 0, 5.4, -4.9, gr);
  const l = new THREE.PointLight('#fff1d6', 25, 22, 1.6); l.position.set(0, 7, 1); gr.add(l); gr.userData.light = l; return gr;
}
const kitchen = room(-30, '#ffe3a3', '#c8a27a'); box(6, 2.4, 2, '#ffffff', -3, 1.2, -3.6, kitchen); box(6, .2, 2.1, '#5a5a5a', -3, 2.45, -3.6, kitchen); box(1.6, 3.8, 1.8, '#dfe6ea', 5.6, 1.9, -3.8, kitchen);
const bedroom = room(0, '#bfe0ff', '#9c7b5c');
const bed = new THREE.Group(); bed.position.set(-3.6, 0, -1); bedroom.add(bed); box(3, 1, 5.4, '#6d4c41', 0, .5, 0, bed); box(2.9, .4, 5.3, '#ffffff', 0, 1.2, 0, bed); box(2.9, .45, 3.4, '#4f7cff', 0, 1.28, .9, bed);
const desk = new THREE.Group(); desk.position.set(3.2, 0, -2.6); bedroom.add(desk); box(4, .25, 2.2, '#b5835a', 0, 2.3, 0, desk); for (const [a, b] of [[-1.8, -.9], [1.8, -.9], [-1.8, .9], [1.8, .9]]) box(.2, 2.3, .2, '#8a5d3b', a, 1.15, b, desk);
const paperTex = tex(256, 330, (c, w, h) => { c.fillStyle = '#fff'; c.fillRect(0, 0, w, h); c.strokeStyle = '#9ec5ff'; c.lineWidth = 3; for (let y = 50; y < h; y += 24) { c.beginPath(); c.moveTo(14, y); c.lineTo(w - 14, y); c.stroke(); } c.fillStyle = '#555'; for (let y = 46; y < h - 20; y += 24) c.fillRect(20, y - 10, 80 + ((y * 37) % 120), 6); });
const paperM = new THREE.MeshStandardMaterial({ map: paperTex, side: THREE.DoubleSide, roughness: .8 });
const papers = Array.from({ length: 10 }, () => { const m = new THREE.Mesh(new THREE.PlaneGeometry(.9, 1.15), paperM); m.castShadow = true; scene.add(m); return m; });
const stack = box(1.2, 1, 1.5, new THREE.MeshStandardMaterial({ color: '#fbfbf5', roughness: .9 }), 0, 0, 0, desk);
const aPaper = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 1.95), new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, map: tex(300, 390, (c, w, h) => { c.fillStyle = '#fff'; c.fillRect(0, 0, w, h); c.strokeStyle = '#9ec5ff'; c.lineWidth = 3; for (let y = 60; y < h; y += 26) { c.beginPath(); c.moveTo(14, y); c.lineTo(w - 14, y); c.stroke(); } c.fillStyle = '#e8121b'; c.font = '200px LG'; c.textAlign = 'center'; c.fillText('A+', w / 2, 270); c.lineWidth = 10; c.strokeStyle = '#e8121b'; c.beginPath(); c.arc(w / 2, 200, 125, 0, 7); c.stroke(); }) }));
scene.add(aPaper);
const classroom = room(30, '#d8f0d0', '#b08a63');
const board = new THREE.Mesh(new THREE.PlaneGeometry(7.4, 2.6), new THREE.MeshStandardMaterial({ map: tex(740, 260, (c, w, h) => { c.fillStyle = '#1f4d36'; c.fillRect(0, 0, w, h); c.strokeStyle = '#7a5530'; c.lineWidth = 16; c.strokeRect(0, 0, w, h); c.fillStyle = '#f5f5f5'; c.font = '120px LG'; c.textAlign = 'center'; c.fillText('HOMEWORK', w / 2, 175); }) }));
board.position.set(0, 4.6, -4.8); classroom.add(board); board.position.x = 0; board.position.y = 6.2; board.scale.set(.9, .9, 1);
box(4, 2.2, 1.6, '#8a5d3b', 0, 1.1, -2.6, classroom); box(2.4, .2, 1.6, '#b5835a', -2, 1.6, 2.2, classroom);
const miniTower = tower.clone(); miniTower.scale.setScalar(.075); miniTower.position.set(30, 2.2, 63.4); scene.add(miniTower);
const miniEye = miniTower.children.find(c => c.type === 'Group');

// confetti
const conf = Array.from({ length: 60 }, (_, i) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(.18, .28), new THREE.MeshBasicMaterial({ color: ['#ff3b3b', '#ffd400', '#2ecc71', '#3fa9f5', '#ff6b00', '#b58cff'][i % 6], side: THREE.DoubleSide })); m.visible = false; scene.add(m); return m; });

// ---------- helpers ----------
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const cam = (p, t, fov = 50) => { camera.position.copy(p); camera.lookAt(t); camera.fov = fov; camera.updateProjectionMatrix(); };
const lerp = (a, b, t) => a + (b - a) * t, cl = t => Math.max(0, Math.min(1, t)), ease = t => (t = cl(t), t < .5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2);
const LV = (a, b, t) => a.clone().lerp(b, t);
function eyeLook(target, e = eye) { const wp = e.getWorldPosition(V(0, 0, 0)); const q = e.quaternion.clone(); e.lookAt(target); const to = e.quaternion.clone(); e.quaternion.copy(q).slerp(to, .35); }
const place = (d, x, z, ry = 0) => { d.root.visible = true; d.root.position.set(x, 0, z); d.root.rotation.y = ry; };

function confetti(t, c) { conf.forEach((m, i) => { m.visible = true; const ph = (t * .5 + i / conf.length) % 1; m.position.set(c.x + Math.sin(i * 7.3) * 4 + Math.sin(t * 2 + i) * .4, c.y - ph * 7, c.z + Math.cos(i * 3.1) * 2.5); m.rotation.set(t * 4 + i, t * 3 + i * 2, i); }); }

// ================= other landmarks (one per story, at the town centre) =================
const LM = { eye_tower: tower };
{ const g = new THREE.Group(); scene.add(g); LM.clock_tower = g;   // clock tower
  box(7, 34, 7, '#d9c7a3', 0, 17, 0, g); box(8, 1.2, 8, '#8a6d4a', 0, 34.6, 0, g);
  const roof = new THREE.Mesh(new THREE.ConeGeometry(6, 9, 4), mat('#7a2e2e')); roof.position.y = 39.7; roof.rotation.y = Math.PI / 4; roof.castShadow = true; g.add(roof);
  const face = new THREE.Mesh(new THREE.CircleGeometry(2.8, 40), mat('#fffaf0')); face.position.set(0, 29, 3.52); g.add(face);
  const hands = []; for (const [l, w] of [[2.2, .3], [1.5, .45]]) { const p = new THREE.Group(); p.position.set(0, 29, 3.6); g.add(p); box(w, l, .1, '#111', 0, l / 2, 0, p); hands.push(p); }
  g.userData.tick = t => { hands[0].rotation.z = -t * 2.2; hands[1].rotation.z = -t * .18; }; g.userData.top = new THREE.Vector3(0, 29, 3.6); g.userData.dist = 15; }
{ const g = new THREE.Group(); scene.add(g); LM.statue = g;   // giant statue of a person
  box(9, 4, 9, '#9e9e9e', 0, 2, 0, g); const s = dude({ shirt: '#c9b26b', pants: '#b39b55', hair: '#b39b55', skin: '#d4bf7a', face: 'smug' });
  scene.remove(s.root); g.add(s.root); s.root.scale.setScalar(9); s.root.position.y = 4; s.aR.rotation.x = -2.8; g.userData.dude = s; g.userData.top = new THREE.Vector3(0, 20, 3); g.userData.dist = 30; }
{ const g = new THREE.Group(); scene.add(g); LM.giant_coin = g;   // giant gold coin
  box(6, 3, 6, '#7c7c86', 0, 1.5, 0, g);
  const cm = new THREE.MeshStandardMaterial({ color: '#ffc61a', metalness: .5, roughness: .35, emissive: '#5a3c00', emissiveIntensity: .3 });
  const fm = new THREE.MeshStandardMaterial({ metalness: .4, roughness: .4, emissive: '#3a2600', emissiveIntensity: .4, map: tex(512, 512, (x, w, h) => { x.fillStyle = '#ffc61a'; x.fillRect(0, 0, w, h); x.strokeStyle = '#c98a00'; x.lineWidth = 30; x.beginPath(); x.arc(256, 256, 215, 0, 7); x.stroke(); x.fillStyle = '#b87800'; x.font = 'bold 330px Arial'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('$', 256, 270); }) });
  const c = new THREE.Mesh(new THREE.CylinderGeometry(9, 9, 1.6, 48), [cm, fm, fm]);
  c.rotation.x = Math.PI / 2; c.castShadow = true; const sp = new THREE.Group(); sp.position.y = 12; sp.add(c); g.add(sp); g.userData.tick = t => { sp.rotation.y = Math.sin(t * 1.3) * .5; }; g.userData.top = new THREE.Vector3(0, 11, 1); g.userData.dist = 40; }
{ const g = new THREE.Group(); scene.add(g); LM.giant_tree = g;   // giant magic tree
  box(4, 22, 4, '#6d4325', 0, 11, 0, g); for (const [x, y, z, s] of [[0, 26, 0, 16], [-6, 22, 3, 9], [6, 23, -2, 10], [0, 33, 0, 9]]) box(s, s * .8, s, '#2fae4e', x, y, z, g);
  g.userData.top = new THREE.Vector3(0, 24, 8); g.userData.dist = 30; }
for (const k in LM) LM[k].visible = false;
const LMK = LM[D.landmark] ? D.landmark : 'eye_tower';
const landmark = LM[LMK]; landmark.visible = true;
miniTower.visible = LMK === 'eye_tower';
const lmTop = () => LMK === 'eye_tower' ? eyeWorld() : landmark.userData.top.clone();

// ================= props =================
const PROP = {};
const pm = (name, build) => { const g = new THREE.Group(); build(g); g.visible = false; scene.add(g); PROP[name] = g; };
pm('money', g => { for (let i = 0; i < 6; i++) box(.9, .12, .45, '#3cb371', 0, i * .13, 0, g); });
pm('phone', g => box(.28, .5, .06, '#111', 0, 0, 0, g));
pm('ball', g => { const m = new THREE.Mesh(new THREE.SphereGeometry(.45, 20, 14), mat('#ff7a1a')); m.castShadow = true; g.add(m); });
pm('pizza', g => { const m = new THREE.Mesh(new THREE.CylinderGeometry(.6, .6, .08, 3), mat('#ffcc4d')); m.rotation.x = Math.PI / 2; g.add(m); });
pm('crown', g => { box(.9, .3, .9, '#ffd21a', 0, 0, 0, g); for (const [x, z] of [[-.35, -.35], [.35, -.35], [-.35, .35], [.35, .35]]) box(.16, .3, .16, '#ffd21a', x, .28, z, g); });
pm('trophy', g => { box(.3, .2, .3, '#8a6d1a', 0, 0, 0, g); box(.12, .4, .12, '#ffd21a', 0, .3, 0, g); const c = new THREE.Mesh(new THREE.CylinderGeometry(.42, .2, .55, 16), mat('#ffd21a')); c.position.y = .75; g.add(c); });
pm('gift', g => { box(.8, .7, .8, '#e74c3c', 0, 0, 0, g); box(.85, .72, .16, '#ffd21a', 0, 0, 0, g); box(.16, .72, .85, '#ffd21a', 0, 0, 0, g); });
pm('coin', g => { const m = new THREE.Mesh(new THREE.CylinderGeometry(.5, .5, .1, 24), mat('#ffc61a')); m.rotation.x = Math.PI / 2; g.add(m); });
pm('cake', g => { const a = new THREE.Mesh(new THREE.CylinderGeometry(.6, .6, .5, 20), mat('#ffb3d1')); g.add(a); const b = new THREE.Mesh(new THREE.CylinderGeometry(.08, .08, .3, 8), mat('#fff')); b.position.y = .4; g.add(b); });
pm('book', g => { box(.7, .9, .18, '#3366cc', 0, 0, 0, g); box(.62, .82, .2, '#f5f5f0', .04, 0, 0, g); });
pm('key', g => { box(.14, .6, .06, '#ffd21a', 0, 0, 0, g); box(.4, .3, .06, '#ffd21a', 0, .4, 0, g); });
pm('paper_a', g => { const m = aPaper.clone(); m.scale.setScalar(.55); g.add(m); });
const HOLD = ['phone', 'ball', 'pizza', 'money', 'trophy', 'gift', 'coin', 'book', 'key', 'paper_a', 'cake'];

// ================= locations: where people stand, which way the camera looks =================
// c = centre of the cast, f = direction from the cast towards the camera (people face it), lat = sideways
const LOC = {
  street: { c: V(2, 0, 15.2), f: V(0, 0, 1), crowd: true },
  plaza: { c: V(1, 0, 9.2), f: V(.25, 0, 1), crowd: false, up: true },
  school: { c: V(-34, 0, 21.5), f: V(0, 0, -1), crowd: false },
  kitchen: { c: V(-30.5, 0, 64.8), f: V(0, 0, 1), room: kitchen },
  bedroom: { c: V(.8, 0, 66), f: V(0, 0, 1), room: bedroom },
  classroom: { c: V(28.5, 0, 66.5), f: V(0, 0, 1), room: classroom },
  town: { c: V(0, 0, 14), f: V(-.45, 0, 1), aerial: true },
  landmark: { c: V(0, 0, 9), f: V(0, 0, 1), close: true },
};
const norm = v => v.clone().normalize();
const lat = f => V(f.z, 0, -f.x);

// ================= effects =================
const bills = Array.from({ length: 40 }, () => { const m = box(.7, .02, .35, '#3cb371', 0, -10, 0); m.castShadow = false; m.visible = false; return m; });
const drops = Array.from({ length: 120 }, () => { const m = new THREE.Mesh(new THREE.BoxGeometry(.03, .5, .03), new THREE.MeshBasicMaterial({ color: '#9ec9ff', transparent: true, opacity: .6 })); m.visible = false; scene.add(m); return m; });
const stars = Array.from({ length: 40 }, (_, i) => { const m = new THREE.Mesh(new THREE.OctahedronGeometry(.18), new THREE.MeshBasicMaterial({ color: i % 2 ? '#fff6a0' : '#ffd21a' })); m.visible = false; scene.add(m); return m; });
function fall(arr, t, c, spread, h, speed, spin) { arr.forEach((m, i) => { m.visible = true; const ph = (t * speed / h + i / arr.length) % 1; m.position.set(c.x + Math.sin(i * 7.3) * spread, c.y + h * (1 - ph), c.z + Math.cos(i * 3.7) * spread * .6); if (spin) m.rotation.set(t * 3 + i, t * 2 + i * 2, i); }); }

// ================= reset =================
function resetAll() {
  for (const d of Object.values(CAST).concat(walkers)) { d.root.visible = false; d.pose(); d.root.scale.setScalar(d === bully ? 1.22 : 1); }
  for (const k in PROP) PROP[k].visible = false;
  papers.forEach(p => p.visible = false); conf.forEach(c => c.visible = false); bills.forEach(b => b.visible = false); drops.forEach(b => b.visible = false); stars.forEach(b => b.visible = false);
  aPaper.visible = false; beamM.opacity = 0; eyeLight.intensity = 0; setNight(0); stack.visible = false; pupil.scale.set(1, 1, .3);
  irisM.color.set('#ff1a1a'); irisM.emissive.set('#ff0000');
  for (const r of [kitchen, bedroom, classroom]) r.userData.light.intensity = 25;
}

// ================= actions =================
function act(d, a, t, p) {
  const r = d.root;
  switch (a) {
    case 'walk': d.walk(t, .8); break;
    case 'run': d.walk(t, 1.6); r.rotation.x = .18; break;
    case 'dance': { const b = Math.sin(t * 10); d.aL.rotation.z = -2.6 + b * .4; d.aR.rotation.z = 2.6 - b * .4; d.lL.rotation.z = -.15 * b; d.lR.rotation.z = -.15 * b; r.position.y = Math.abs(b) * .45; break; }
    case 'wave': d.idle(t); d.aR.rotation.z = 2.5 + Math.sin(t * 9) * .35; break;
    case 'point': d.idle(t); d.aR.rotation.x = -1.55; break;
    case 'lookup': d.idle(t); d.head.rotation.x = -.55 * ease(p * 3); break;
    case 'sit': d.lL.rotation.x = d.lR.rotation.x = -1.5; r.position.y = -.95; d.aL.rotation.x = d.aR.rotation.x = -.5; break;
    case 'sleep': r.rotation.x = -Math.PI / 2; r.position.y = .35; break;
    case 'fall': r.rotation.x = -Math.PI / 2 * ease(p * 4); r.position.y = .3 * ease(p * 4); break;
    case 'cheer': { const b = Math.abs(Math.sin(t * 7)); d.aL.rotation.z = -2.7; d.aR.rotation.z = 2.7; r.position.y = b * .6; break; }
    case 'cry': d.idle(t); d.head.rotation.x = .3; d.aL.rotation.x = d.aR.rotation.x = -1.9; d.aL.rotation.z = .5; d.aR.rotation.z = -.5; r.position.y = Math.abs(Math.sin(t * 12)) * .05; break;
    case 'phone': d.idle(t); d.aR.rotation.x = -2.4; d.aR.rotation.z = .35; d.head.rotation.z = .12; break;
    case 'hold': d.idle(t); d.aL.rotation.x = d.aR.rotation.x = -1.45; d.aL.rotation.z = .22; d.aR.rotation.z = -.22; break;
    case 'float': d.idle(t); r.position.y = 1.2 + Math.sin(t * 2.5) * .4; d.aL.rotation.z = -1.2; d.aR.rotation.z = 1.2; break;
    case 'shrink': d.idle(t); r.scale.setScalar(lerp(1, .45, ease(p * 2))); break;
    case 'grow': d.idle(t); r.scale.setScalar(lerp(1, 1.9, ease(p * 2))); break;
    case 'shake': r.position.x += Math.sin(t * 60) * .05; d.head.rotation.z = Math.sin(t * 40) * .1; break;
    case 'talk': d.idle(t); d.head.rotation.x = Math.sin(t * 9) * .06; d.aR.rotation.x = -.6 + Math.sin(t * 4) * .3; break;
    case 'angry': d.idle(t); d.aL.rotation.z = -.6; d.aR.rotation.z = .6; r.position.y = Math.abs(Math.sin(t * 14)) * .06; break;
    case 'jump': r.position.y = Math.abs(Math.sin(t * 5)) * 1.2; d.aL.rotation.z = -2; d.aR.rotation.z = 2; break;
    default: d.idle(t);
  }
}
const FACE_OF = { cry: 'sad', sleep: 'sleep', angry: 'angry', cheer: 'happy', dance: 'happy', shake: 'shock', fall: 'shock' };

// ================= director =================
const camShake = { v: 0 };
function shot(sh, t, p, time) {
  const L = LOC[sh.loc] || LOC.street;
  const night = !!sh.night;
  setNight(night ? 1 : 0); if (L.room) L.room.userData.light.intensity = night ? 18 : 25;
  if (landmark.userData.tick) landmark.userData.tick(time);
  const f = norm(L.f), side = lat(f);
  // crowd on the street
  if (L.crowd || L.aerial) walkers.forEach((w, i) => { const dir = i % 2 ? -1 : 1, x = ((i * 9 + time * 2.4 * dir + 200) % 40) - 20; place(w, x, 12.2 + (i % 3) * 1.4, dir > 0 ? Math.PI / 2 : -Math.PI / 2); w.walk(time + i, .8); w.head.rotation.x = sh.crowd_down ? .55 : 0; w.setFace(sh.crowd_face || 'happy'); });
  // cast
  const cast = (sh.cast || []).slice(0, 3).filter(c => CAST[c.who]);
  const n = cast.length, gap = n === 3 ? 2.3 : 1.35;
  const used = new Set();
  cast.forEach((c, i) => {
    const d = CAST[c.who]; if (used.has(d)) return; used.add(d);
    const off = (i - (n - 1) / 2) * gap;
    let pos = L.c.clone().add(side.clone().multiplyScalar(off));
    if (c.act === 'walk' || c.act === 'run') pos.add(side.clone().multiplyScalar((p - .5) * (c.act === 'run' ? 5 : 2.4)));
    const moving = c.act === 'walk' || c.act === 'run';
    const face = moving ? Math.atan2(side.x, side.z) - .5 : Math.atan2(f.x, f.z) + (n > 1 ? (i - (n - 1) / 2) * -.25 : 0);
    place(d, pos.x, pos.z, face);
    act(d, c.act || 'stand', t, p);
    if (sh.loc === 'bedroom' && c.act === 'sleep') { d.root.position.set(-3.6, 1.75, 66.6); d.root.rotation.y = 0; }
    d.setFace(c.face || FACE_OF[c.act] || (c.who === 'robot' ? 'blank' : 'happy'));
    if (sh.prop && i === 0) holdProp(d, sh.prop, c.act, t);
  });
  if (sh.prop && !n) { const g = PROP[sh.prop]; if (g) { g.visible = true; g.position.copy(L.c).add(V(0, 1.2 + Math.sin(t * 2) * .15, 0)); g.rotation.y = t; g.scale.setScalar(2.2); } }
  // camera
  const lead = cast.length ? CAST[cast[0].who].root.position.clone() : L.c.clone();
  const head = lead.clone().add(V(0, 2.5 * (cast.length ? CAST[cast[0].who].root.scale.x : 1), 0));
  const centre = L.c.clone().add(V(0, 1.8, 0));
  if (cast.length) { centre.set(0, 0, 0); for (const c of cast) centre.add(CAST[c.who].root.position); centre.multiplyScalar(1 / cast.length); centre.y = Math.max(1.8, centre.y + 1.2); }
  const wide = 1 + (cast.length > 1 ? (cast.length - 1) * .38 : 0);
  let cam0 = sh.cam || 'medium'; if (cam0 === 'medium' && cast.some(c => c.act === 'sleep')) cam0 = 'high';
  const push = 1 - .1 * ease(p);
  const drift = side.clone().multiplyScalar(Math.sin(p * 1.4) * .35);
  let pos, tgt, fov = 50;
  if (L.aerial || cam0 === 'aerial') { const a = -.6 + p * .35; pos = V(Math.sin(a) * 62, 44 - p * 6, Math.cos(a) * 62 + 8); tgt = V(0, 22, 0); fov = 52; }
  else if (L.close || cam0 === 'landmark') { const tp = lmTop(); const dd = landmark.userData.dist || 13; pos = tp.clone().add(V(-2 + p * 2, -dd * .12, dd * (1 - .12 * p))); tgt = tp; fov = 44; }
  else if (cam0 === 'close') { pos = head.clone().add(f.clone().multiplyScalar(3.4 * push)).add(V(0, .25, 0)).add(drift.multiplyScalar(.4)); tgt = head.clone().add(V(0, -.1, 0)); fov = 44; }
  else if (cam0 === 'wide') { pos = centre.clone().add(f.clone().multiplyScalar(9.5 * wide * push)).add(V(0, 3, 0)).add(drift); tgt = centre; fov = 54; }
  else if (cam0 === 'low') { pos = centre.clone().add(f.clone().multiplyScalar(6.5 * wide * push)).add(V(0, -1.2, 0)).add(drift); tgt = centre.clone().add(V(0, L.up ? 6 : 1.6, 0)).sub(f.clone().multiplyScalar(L.up ? 4 : 0)); fov = 58; }
  else if (cam0 === 'high') { pos = centre.clone().add(f.clone().multiplyScalar(6.5 * wide * push)).add(V(0, 7, 0)); tgt = centre.clone().add(V(0, -.8, 0)); fov = 50; }
  else if (cam0 === 'orbit') { const a = t * .7, r = 7.5; pos = centre.clone().add(V(Math.sin(a) * r, 1.8, Math.cos(a) * r)); if (L.room) pos = centre.clone().add(f.clone().multiplyScalar(6.5)).add(side.clone().multiplyScalar(Math.sin(a) * 2.5)).add(V(0, 1.4, 0)); tgt = centre; }
  else { pos = centre.clone().add(f.clone().multiplyScalar(6.8 * wide * push)).add(V(0, 1.1, 0)).add(drift); tgt = centre.clone().add(V(0, .3, 0)); fov = 50; }
  if (L.room) { pos.z = Math.min(pos.z, 74); pos.x = Math.max(L.room.position.x - 6.3, Math.min(L.room.position.x + 6.3, pos.x)); pos.y = Math.min(pos.y, 7.4); }
  // effects
  const fx = [].concat(sh.fx || []);
  if (fx.includes('shake')) { pos.x += Math.sin(time * 70) * .08; pos.y += Math.cos(time * 63) * .08; }
  cam(pos, tgt, fov);
  if (LMK === 'eye_tower') { if (fx.includes('beam') && cast.length) { const e = eyeWorld(), to = CAST[cast[0].who].root.position.clone(); eyeLook(to.clone().add(V(0, 2.5, 0))); aimBeam(e, to, 2.4, .3 + .08 * Math.sin(t * 20)); eyeLight.position.copy(to).add(f.clone().multiplyScalar(2)).add(V(0, 4, 0)); eyeLight.intensity = 50; } else eye.lookAt(camera.position); }
  if (fx.includes('confetti')) confetti(t, centre.clone().add(V(0, 6, 0)));
  if (fx.includes('money')) fall(bills, t, centre.clone(), 4, 8, 2.2, true);
  if (fx.includes('rain')) fall(drops, t * 6, pos.clone().sub(f.clone().multiplyScalar(4)), 5, 9, 3, false);
  if (fx.includes('stars')) fall(stars, t, centre.clone(), 3, 5, 1.2, true);
  if (fx.includes('papers')) papers.forEach((m, i) => { const q = cl(p * 1.25 - i * .09); m.visible = q > 0; const a = lmTop(), b = centre.clone(); m.position.copy(LV(a, b, q)); m.position.y += Math.sin(q * Math.PI) * 3; m.rotation.set(q * 6 + i, q * 4, i); });
  if (fx.includes('stack')) { stack.visible = true; const h = .2 + 5.5 * ease(p); stack.scale.y = h; stack.position.set(-1.3, 2.42 + h / 2, -.1); }
  OV.flash = fx.includes('flash') ? Math.max(0, 1 - t * 3) : 0;
  OV.zzz = fx.includes('zzz');
  if (sh.big) OV.big = { txt: String(sh.big).slice(0, 10), p };
}
function holdProp(d, name, a, t) {
  const g = PROP[name]; if (!g) return; g.visible = true; g.scale.setScalar(1);
  if (name === 'crown') { d.head.updateMatrixWorld(); g.position.copy(d.head.localToWorld(V(0, 1.05, 0))); g.rotation.set(0, d.root.rotation.y, 0); g.scale.setScalar(d.root.scale.x); return; }
  if (name === 'phone' && a === 'phone') { d.aR.updateMatrixWorld(); g.position.copy(d.aR.localToWorld(V(0, -1.05, .2))); g.rotation.y = d.root.rotation.y; return; }
  if (HOLD.includes(name)) { if (a !== 'hold') { d.aL.rotation.x = d.aR.rotation.x = -1.45; d.aL.rotation.z = .22; d.aR.rotation.z = -.22; }
    d.root.updateMatrixWorld(); g.position.copy(d.root.localToWorld(V(0, 2.05, .95))); g.rotation.set(0, d.root.rotation.y, 0); }
}

// ================= 2D overlay =================
let OV = {};
function stroked(txt, x, y, size, fill = '#ffe600', sw = .2) { g.font = `${size}px LG`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.lineWidth = size * sw; g.strokeStyle = '#000'; g.strokeText(txt, x, y); g.fillStyle = fill; g.fillText(txt, x, y); }
function overlay(time) {
  if (OV.big) { const s = 1 + .5 * Math.max(0, 1 - OV.big.p * 5); const fs = Math.min(300, 1600 / Math.max(3, OV.big.txt.length)) * s; stroked(OV.big.txt, W / 2, 360, fs, '#ff2b2b', .12); }
  if (OV.zzz) { for (let i = 0; i < 3; i++) { const q = (time * .6 + i / 3) % 1; g.globalAlpha = 1 - q; stroked('Z', W * .62 + q * 120, 760 - q * 260, 70 + i * 20, '#ffffff', .15); } g.globalAlpha = 1; }
  const w = D.words.find(o => time >= o.s && time < o.e + .06);
  if (w) { const txt = w.w.replace(/[.,?!"“”]/g, '').toUpperCase(); const q = cl((time - w.s) / .09); const fs = Math.min(175, 1500 / Math.max(4, txt.length)) * (.75 + .25 * q); stroked(txt, W / 2, 1290, fs, '#ffe600', .22); }
  if (OV.flash) { g.fillStyle = `rgba(255,255,255,${OV.flash})`; g.fillRect(0, 0, W, H); }
}

// ================= frame =================
window.TOTAL_FRAMES = Math.ceil(D.T * FPS);
window.renderFrame = (i) => {
  const time = i / FPS;
  const sh = D.shots.find(s => time >= s.s && time < s.e) || D.shots[D.shots.length - 1];
  resetAll(); OV = {};
  const t = time - sh.s, p = cl(t / Math.max(.3, sh.e - sh.s));
  shot(sh, t, p, time);
  renderer.render(scene, camera);
  g.drawImage(renderer.domElement, 0, 0); overlay(time);
  return out.toDataURL('image/jpeg', .9);
};
window.READY = true;
