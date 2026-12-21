// Lullaloop: nekonečné „satisfying“ 3D slučky bez AI. Každý stroj je presne periodický (20 s = celé video),
// takže koniec videa nadväzuje na začiatok. Stroj vracia aj udalosti (dopad, cvaknutie...), z ktorých sa robí zvuk.
import * as THREE from './three.module.min.js';
import { RoundedBoxGeometry } from './RoundedBoxGeometry.js';
import { RoomEnvironment } from './RoomEnvironment.js';

const TAU = Math.PI * 2;
const PALS = {
  pastel: { c: ['#ff8fab', '#ffb38a', '#ffd97d', '#a8e6a1', '#7fd3e6', '#9fa8ff', '#c99bff'], bg: '#f3d9e6', fl: '#eccfdd' },
  mint: { c: ['#5fd4b4', '#8fdc95', '#c9ea8c', '#ffe58f', '#ffc49b', '#ff9fb2'], bg: '#e1f3ec', fl: '#cfe9df' },
  sunset: { c: ['#ff5d8f', '#ff8a6b', '#ffb55c', '#ffd65c', '#ff9ec4', '#c98bff'], bg: '#ffe4d6', fl: '#f6d2c3' },
  ocean: { c: ['#1fb5a8', '#3f9fd6', '#62b6cb', '#8fd0e0', '#b6ddff', '#8aa8ff'], bg: '#dcecf8', fl: '#c9dff0' },
  candy: { c: ['#ff5fa2', '#ff8f6b', '#ffd24f', '#b8f05a', '#4fd0ff', '#9a7bff'], bg: '#fff0f6', fl: '#f7dbe8' },
  neon: { c: ['#ff3cac', '#a259ff', '#2b9bff', '#00f5d4', '#fee440', '#ff6b3d'], bg: '#100b22', fl: '#1b1536', night: true },
};

let R, scene, cam, M, P, frame;

function setup(p) {
  P = p;
  const W = p.w || 1080, H = p.h || 1920, pal = PALS[p.pal] || PALS.pastel;
  R = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  R.setSize(W, H); R.setPixelRatio(1);
  R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
  R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = pal.night ? 1.0 : 1.08;
  document.body.appendChild(R.domElement);
  scene = new THREE.Scene();
  const bg = new THREE.Color(pal.bg);
  scene.background = bg; scene.fog = new THREE.Fog(bg, 30, 70);
  const pm = new THREE.PMREMGenerator(R);
  scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = pal.night ? 0.25 : 0.45;
  cam = new THREE.PerspectiveCamera(38, W / H, .1, 200);
  scene.add(new THREE.HemisphereLight(pal.night ? '#6a5acd' : '#fff6fb', pal.night ? '#120c24' : '#c9a7c9', pal.night ? 0.5 : 1.2));
  const sun = new THREE.DirectionalLight('#fff', pal.night ? 0.8 : 2.0);
  sun.position.set(8, 20, 10); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -14, right: 14, top: 14, bottom: -14, far: 60 });
  sun.shadow.radius = 6; sun.shadow.bias = -0.0004;
  scene.add(sun);
  const floor = new THREE.Mesh(new THREE.CircleGeometry(60, 96), new THREE.MeshStandardMaterial({ color: pal.fl, roughness: .9 }));
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
  const st = p.st || 'soft', cols = pal.c.map(c => new THREE.Color(c));
  const cache = {};
  // materiál podľa štýlu obmeny
  const mat = (col, extra = {}) => {
    const c = col instanceof THREE.Color ? col : new THREE.Color(col);
    const key = c.getHexString() + st + JSON.stringify(extra);
    if (cache[key] && !extra.unique) return cache[key];
    let m;
    if (st === 'gloss') m = new THREE.MeshPhysicalMaterial({ color: c, roughness: .18, clearcoat: 1, clearcoatRoughness: .08 });
    else if (st === 'metal') m = new THREE.MeshStandardMaterial({ color: c.clone().lerp(new THREE.Color('#ffffff'), .25), roughness: .28, metalness: .85 });
    else if (st === 'matte') m = new THREE.MeshStandardMaterial({ color: c, roughness: .85 });
    else m = new THREE.MeshStandardMaterial({ color: c, roughness: .45 });
    if (pal.night) { m.emissive = c.clone(); m.emissiveIntensity = .55; }
    Object.assign(m, extra.props || {});
    return (cache[key] = m);
  };
  const col = i => cols[((i % cols.length) + cols.length) % cols.length];
  const grad = t => { t = Math.min(1, Math.max(0, t)); const n = cols.length - 1, x = t * n, i = Math.min(n - 1, Math.floor(x)); return cols[i].clone().lerp(cols[i + 1], x - i); };
  const add = (geo, m, x = 0, y = 0, z = 0) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); o.castShadow = o.receiveShadow = true; scene.add(o); return o; };
  const neutral = new THREE.MeshStandardMaterial({ color: pal.night ? '#2a2350' : '#fbeef5', roughness: .55 });
  M = { THREE, scene, mat, col, grad, add, neutral, night: !!pal.night, cols, RB: RoundedBoxGeometry, seed: p.seed || 1 };
  const mk = MACHINES[p.m] || MACHINES.tower;
  frame = mk(M);
  return { events: frame.events || [], dur: DUR };
}

const DUR = 20, FPS = 30;

function render(f) {
  const t = f / FPS;
  frame.update(t);
  const c = frame.cam, sway = P.cam === 1 || c.front;
  const a = sway ? (c.a0 ?? .6) + .45 * Math.sin(TAU * t / DUR) : (c.a0 ?? .6) + TAU * t / DUR;
  cam.fov = c.fov || 38; cam.updateProjectionMatrix();
  cam.position.set(Math.cos(a) * c.r, c.h + .5 * Math.sin(TAU * t / (DUR / 2)), Math.sin(a) * c.r);
  cam.lookAt(0, c.look, 0);
  R.render(scene, cam);
  return R.domElement.toDataURL('image/jpeg', .9);
}

// ---------------------------------------------------------------- stroje
const smooth = x => x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x);
const frac = x => x - Math.floor(x);

const MACHINES = {
  // 1. krútiaca sa veža + guličky skáčuce dookola
  tower(M) {
    const { THREE, add, mat, grad, col, neutral } = M, N = 26, SL = .34, tw = [];
    add(new THREE.CylinderGeometry(7.2, 7.4, .5, 96), neutral, 0, .25, 0);
    const g = new M.RB(2.6, SL * .82, 2.6, 4, .12);
    for (let i = 0; i < N; i++) tw.push(add(g, mat(grad(i / (N - 1))), 0, .5 + SL / 2 + i * SL, 0));
    const B = 12, RAD = 5.2, PB = 2.5, balls = [], pads = [], ev = [];
    for (let i = 0; i < B; i++) {
      const a = i / B * TAU, x = Math.cos(a) * RAD, z = Math.sin(a) * RAD;
      pads.push(add(new THREE.CylinderGeometry(.62, .66, .14, 40), mat(col(i), { unique: true, props: { emissive: col(i).clone(), emissiveIntensity: 0 } }), x, .57, z));
      pads[i].material.color.lerp(new THREE.Color('#ffffff'), .7);
      balls.push(add(new THREE.SphereGeometry(.42, 40, 28), mat(col(i)), x, 1, z));
      for (let k = 0; k < 9; k++) { const t = (k - i / B) * PB; if (t >= 0 && t < DUR) ev.push({ t, k: 'pling', p: [0, 2, 4, 1, 3, 5, 2, 4, 0, 3, 5, 1][i] }); }
    }
    return {
      events: ev, cam: { r: 23.5, h: 14, look: 3.6 },
      update(t) {
        for (let i = 0; i < N; i++) { const ph = TAU * t / 5 - i * .22; tw[i].rotation.y = .9 * Math.sin(ph) + Math.PI / 4; const s = 1 + .06 * Math.sin(ph - Math.PI / 2); tw[i].scale.set(s, 1, s); }
        for (let i = 0; i < B; i++) {
          const p = frac(t / PB + i / B), h = 3.2 * 4 * p * (1 - p), sq = Math.max(0, 1 - Math.min(p, 1 - p) / .06);
          balls[i].position.y = .64 + .42 * (1 - .35 * sq) + h; balls[i].scale.set(1 + .3 * sq, 1 - .35 * sq, 1 + .3 * sq);
          pads[i].material.emissiveIntensity = 1.4 * Math.exp(-p * 7); pads[i].position.y = .57 - .05 * Math.exp(-p * 18);
        }
      },
    };
  },

  // 2. kyvadlová vlna: 15 kyvadiel, všetky sa po 20 s stretnú
  pendulum(M) {
    const { THREE, add, mat, grad, neutral } = M, N = 15, bobs = [], rods = [], ev = [], L0 = 9;
    add(new M.RB(16, .5, 1.2, 3, .15), neutral, 0, 11, 0);
    add(new M.RB(1, 11, 1, 3, .2), neutral, -8, 5.5, 0); add(new M.RB(1, 11, 1, 3, .2), neutral, 8, 5.5, 0);
    add(new M.RB(18, .4, 6, 3, .15), neutral, 0, .2, 0);
    const rodM = new THREE.MeshStandardMaterial({ color: M.night ? '#8c84c4' : '#d8c8d4', roughness: .4, metalness: .3 });
    const fr = [];
    for (let i = 0; i < N; i++) {
      const x = -7 + i, f = (12 + i) / DUR, len = Math.min(L0, 2.2 / (f * f));   // dĺžka podľa frekvencie (iba vzhľad)
      fr.push(f);
      const piv = new THREE.Group(); piv.position.set(x, 10.75, 0); M.scene.add(piv);
      const rod = new THREE.Mesh(new THREE.CylinderGeometry(.03, .03, len, 8), rodM); rod.position.y = -len / 2; rod.castShadow = true; piv.add(rod);
      const b = new THREE.Mesh(new THREE.SphereGeometry(.38, 36, 24), mat(grad(i / (N - 1)))); b.position.y = -len; b.castShadow = true; piv.add(b);
      bobs.push(piv);
      for (let k = 0; k < 40; k++) { const t = k / f; if (t < DUR) ev.push({ t, k: 'tick', p: i % 7 }); }
    }
    return {
      events: ev, cam: { r: 23, h: 10, look: 7.2, a0: 1.57 - .75, front: 1 },
      update(t) { for (let i = 0; i < N; i++) bobs[i].rotation.x = .55 * Math.cos(TAU * fr[i] * t); },
    };
  },

  // 3. pole stĺpikov, cez ktoré prechádza kruhová vlna
  pins(M) {
    const { THREE, add, mat, grad, neutral } = M, n = 15, s = .62, cells = [], ev = [];
    add(new M.RB(n * s + 1, .4, n * s + 1, 3, .15), neutral, 0, .2, 0);
    const g = new M.RB(s * .86, 1, s * .86, 2, .08);
    const mats = Array.from({ length: 12 }, (_, i) => mat(grad(i / 11)));
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
      const x = (i - (n - 1) / 2) * s, z = (j - (n - 1) / 2) * s, d = Math.hypot(x, z);
      const m = add(g, mats[0], x, .9, z); cells.push({ m, d });
    }
    for (let k = 0; k < 4; k++) for (let r = 0; r < 6; r++) ev.push({ t: k * 5 + r * .35, k: 'pling', p: r });
    return {
      events: ev, cam: { r: 21, h: 17, look: 0 },
      update(t) {
        for (const c of cells) {
          const h = .5 + .5 * Math.sin(c.d * .9 - TAU * t / 5);
          c.m.scale.y = .4 + 2.6 * h * h; c.m.position.y = .4 + c.m.scale.y / 2;
          c.m.material = mats[Math.min(11, Math.floor(h * 11.99))];
        }
      },
    };
  },

  // 4. guličky po špirálovej dráhe dole, výťahom hore
  helix(M) {
    const { THREE, add, mat, col, neutral } = M, top = 10, bot = 1.2, Rh = 3.4, turns = 3, ev = [];
    add(new THREE.CylinderGeometry(2.2, 2.4, top + .5, 48), neutral, 0, top / 2, 0);
    add(new THREE.CylinderGeometry(5.5, 5.7, .5, 64), neutral, 0, .25, 0);
    const pts = []; for (let i = 0; i <= 240; i++) { const u = i / 240, a = u * turns * TAU; pts.push(new THREE.Vector3(Math.cos(a) * Rh, top - (top - bot) * u - .45, Math.sin(a) * Rh)); }
    const trackM = mat(M.night ? '#4a3f8a' : '#ffffff', { props: { emissiveIntensity: .2 } });
    add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 400, .12, 10), trackM);
    const pts2 = pts.map(p => new THREE.Vector3(p.x * 1.09, p.y + .18, p.z * 1.09)); add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts2), 400, .07, 8), trackM);
    const lift = new THREE.Mesh(new THREE.CylinderGeometry(.55, .55, top - bot + 1.2, 32, 1, true),
      new THREE.MeshPhysicalMaterial({ color: '#ffffff', transparent: true, opacity: .25, roughness: .05, side: THREE.DoubleSide }));
    lift.position.set(Rh, (top + bot) / 2, 0); scene.add(lift);
    const N = 16, PER = 10, DOWN = .78, balls = [];
    for (let i = 0; i < N; i++) {
      balls.push(add(new THREE.SphereGeometry(.36, 32, 24), mat(col(i))));
      for (let k = -1; k < 3; k++) { const t0 = (k - i / N) * PER; for (const [dt, kind, p] of [[DOWN * PER, 'clack', 0], [0, 'pling', i % 6]]) { const t = t0 + dt; if (t >= 0 && t < DUR) ev.push({ t, k: kind, p }); } }
    }
    return {
      events: ev, cam: { r: 21, h: 11, look: 5.2 },
      update(t) {
        for (let i = 0; i < N; i++) {
          const u = frac(t / PER + i / N), b = balls[i];
          if (u < DOWN) { const v = u / DOWN, a = v * turns * TAU; b.position.set(Math.cos(a) * Rh, top - (top - bot) * v - .1, Math.sin(a) * Rh); b.rotation.z = -v * 40; }
          else { const v = smooth((u - DOWN) / (1 - DOWN)); b.position.set(Rh, bot - .1 + (top - bot) * v, 0); }
        }
      },
    };
  },

  // 5. ozubené kolesá, ktoré do seba presne zapadajú
  gears(M) {
    const { THREE, add, mat, col, neutral } = M, mod = .18, teeth = [12, 24, 16, 32, 12], gs = [], ev = [];
    add(new M.RB(13, 20, .6, 3, .2), neutral, 0, 10.4, -1.1);
    const gear = (N) => {
      const r = mod * N / 2, ra = r + mod, rd = r - 1.25 * mod, sh = new THREE.Shape();
      for (let k = 0; k < N; k++) {
        const a = k / N * TAU, w = TAU / N;
        const P = [[rd, a], [rd, a + w * .18], [ra, a + w * .32], [ra, a + w * .55], [rd, a + w * .7], [rd, a + w]];
        P.forEach(([rr, aa], j) => (k === 0 && j === 0 ? sh.moveTo : sh.lineTo).call(sh, Math.cos(aa) * rr, Math.sin(aa) * rr));
      }
      const hole = new THREE.Path(); hole.absarc(0, 0, Math.max(.25, rd * .25), 0, TAU, true); sh.holes.push(hole);
      for (let h = 0; h < 4 && rd > 1.3; h++) { const p = new THREE.Path(), a = h / 4 * TAU; p.absarc(Math.cos(a) * rd * .6, Math.sin(a) * rd * .6, rd * .2, 0, TAU, true); sh.holes.push(p); }
      return new THREE.ExtrudeGeometry(sh, { depth: .5, bevelEnabled: true, bevelSize: .05, bevelThickness: .05, bevelSegments: 2, curveSegments: 6 });
    };
    // poloha: kolesá idú cikcak, vzdialenosť stredov = súčet polomerov
    let x = -7.2, y = 8.6, prev = null, dir = 1;
    teeth.forEach((N, i) => {
      const r = mod * N / 2;
      if (prev) { const d = prev.r + r, ang = dir * .6; x = prev.x + Math.sin(ang) * d; y = prev.y - Math.cos(ang) * d; dir = -dir; }
      const m = add(gear(N), mat(col(i)), x, y, 0);
      const phase = prev ? (Math.PI + Math.atan2(prev.y - y, prev.x - x)) : 0;
      gs.push({ m, N, r, x, y, ang: Math.atan2(prev ? prev.y - y : 0, prev ? prev.x - x : 1), prev: prev && gs[gs.length - 1] });
      prev = { x, y, r };
    });
    { const xs = gs.map(g => g.x), ys = gs.map(g => g.y), cx = (Math.min(...xs) + Math.max(...xs)) / 2, cy = (Math.min(...ys) + Math.max(...ys)) / 2;
      gs.forEach(g => { g.m.position.x -= cx; g.m.position.y += 10.4 - cy; }); }
    // otáčky: za 20 s prejde 72 zubov (všetky kolesá sa vrátia presne do začiatku)
    const TP = 96, rate = TP / DUR;
    for (let k = 0; k < TP; k++) ev.push({ t: k / rate, k: 'tick', p: k % 4 === 0 ? 3 : 0 });
    // fáza: zub jedného kolesa musí trafiť medzeru suseda (fáza u = poloha zubu v smere suseda, 0 = stred zubu)
    const cT = .435, off = [0], fr = (x) => x - Math.floor(x);
    for (let i = 1; i < gs.length; i++) {
      const A = gs[i - 1], B = gs[i], phi = Math.atan2(B.m.position.y - A.m.position.y, B.m.position.x - A.m.position.x);
      const uA = fr((phi - off[i - 1]) / (TAU / A.N) - cT), uB = fr(.5 - uA);
      off[i] = phi + Math.PI - (TAU / B.N) * (uB + cT);
    }
    return {
      events: ev, cam: { r: 25, h: 10.4, look: 10.4, a0: 1.57, fov: 40, front: 1 },
      update(t) { gs.forEach((g, i) => { const s = (i % 2 ? -1 : 1); g.m.rotation.z = off[i] + s * TAU * rate * t / g.N; }); },
    };
  },

  // 6. kocky, ktoré sa prevaľujú dookola po kruhu
  roll(M) {
    const { THREE, add, mat, col, neutral } = M, S = 1.4, STEPS = 32, N = 10, Rr = STEPS * S / TAU, cubes = [], ev = [];
    add(new THREE.CylinderGeometry(Rr + 1.6, Rr + 1.8, .4, 96), neutral, 0, .2, 0);
    const g = new M.RB(S, S, S, 4, .1), step = DUR / STEPS, flip = .62;
    for (let i = 0; i < N; i++) {
      const piv = new THREE.Group(); scene.add(piv);
      const c = new THREE.Mesh(g, mat(col(i))); c.castShadow = c.receiveShadow = true; piv.add(c);
      cubes.push({ piv, c, start: i * STEPS / N, lag: i * .08 });
      for (let k = 0; k < STEPS; k++) { const t = k * step + i * .08 + flip * step; if (t < DUR) ev.push({ t, k: 'thud', p: i % 6 }); }
    }
    return {
      events: ev, cam: { r: 25, h: 15, look: 0 },
      update(t) {
        for (const q of cubes) {
          const tt = (t - q.lag + DUR) % DUR, k = Math.floor(tt / step), ph = smooth(Math.min(1, (tt / step - k) / flip));
          const a0 = (q.start + k) / STEPS * TAU, a1 = (q.start + k + 1) / STEPS * TAU;
          const edge = (a0 + a1) / 2;   // hrana, okolo ktorej sa kocka preklopí
          q.piv.position.set(Math.cos(edge) * Rr, .4, Math.sin(edge) * Rr);
          q.piv.rotation.set(0, -edge, 0);
          const ang = ph * Math.PI / 2, ca = Math.cos(ang), sa = Math.sin(ang), y = S / 2, z = -S / 2;
          q.c.position.set(0, y * ca - z * sa, y * sa + z * ca);   // otočenie okolo hrany dopredu
          q.c.rotation.set(ang, 0, 0);
        }
      },
    };
  },

  // 7. nekonečný bochník: nôž krája farebné plátky
  slice(M) {
    const { THREE, add, mat, col, neutral } = M, w = .42, v = 1.0, ev = [], sl = [];
    add(new M.RB(16, .5, 4.4, 3, .15), neutral, 0, .25, 0);
    const blade = add(new M.RB(.08, 3.2, 3.2, 2, .03), new THREE.MeshStandardMaterial({ color: '#e8eef2', metalness: 1, roughness: .18 }), 0, 4, 0);
    const handle = add(new M.RB(.5, .6, 3.6, 2, .1), mat(col(0)), 0, 6, 0);
    const g = new M.RB(w * .96, 2.2, 2.6, 3, .1), PERIOD = w / v;   // nový plátok každých w/v s
    const count = 34;
    for (let k = 0; k < count; k++) sl.push(add(g, mat(col(k % 6))));
    const nCut = Math.round(DUR / PERIOD);
    for (let k = 0; k < nCut; k++) ev.push({ t: k * PERIOD, k: 'chop', p: k % 5 });
    return {
      events: ev, cam: { r: 15, h: 7.5, look: 1.4, a0: 1.57 - .7, front: 1 },
      update(t) {
        const ph = frac(t / PERIOD);
        blade.position.y = 1.7 + 2.4 * (ph < .25 ? 1 - smooth(ph / .25) : smooth((ph - .25) / .75)); handle.position.y = blade.position.y + 1.9;
        for (let k = 0; k < count; k++) {
          // plátok k: poloha na páse (záporné = ešte v bochníku vľavo od noža)
          const idx = k - Math.floor(t / PERIOD), x = (-(idx) * w) + frac(t / PERIOD) * w;
          const s = sl[k], ci = ((k % 6) + 6) % 6; s.material = mat(col(ci));
          if (x < 0) { s.position.set(x - w / 2, 1.6, 0); s.rotation.set(0, 0, 0); }
          else { const fall = smooth(Math.min(1, x / (w * 2.2))); s.position.set(x * 1.6 + .2 + fall * .6, 1.6 - fall * .95, 0); s.rotation.set(0, 0, -fall * Math.PI / 2); }
          s.visible = x < 9.5 && x > -8.5;
        }
      },
    };
  },

  // 8. kruh domín: vlna padá a zase sa dvíha
  domino(M) {
    const { THREE, add, mat, grad, neutral } = M, N = 48, Rd = 6, ds = [], ev = [], PER = 10;
    add(new THREE.CylinderGeometry(Rd + 1.4, Rd + 1.6, .4, 96), neutral, 0, .2, 0);
    const g = new M.RB(.22, 1.6, .8, 2, .06);
    for (let i = 0; i < N; i++) {
      const a = i / N * TAU, piv = new THREE.Group(); piv.position.set(Math.cos(a) * Rd, .4, Math.sin(a) * Rd); piv.rotation.y = -a; scene.add(piv);
      const d = new THREE.Mesh(g, mat(grad(i / (N - 1)))); d.castShadow = d.receiveShadow = true; d.position.set(.11, .8, 0); piv.add(d);
      ds.push(piv);
      for (let k = 0; k < 2; k++) ev.push({ t: (k + i / N) * PER, k: 'click', p: Math.floor(i / N * 7) });
    }
    return {
      events: ev, cam: { r: 22, h: 14, look: 0 },
      update(t) {
        for (let i = 0; i < N; i++) {
          const f = frac(t / PER - i / N);
          const fall = f < .5 ? smooth(f / .06) : 1 - smooth((f - .5) / .35);
          ds[i].rotation.z = -1.1 * fall;
        }
      },
    };
  },

  // 9. gyroskop: prstence sa točia okolo rôznych osí
  rings(M) {
    const { THREE, add, mat, col, neutral } = M, rs = [], ev = [];
    add(new THREE.CylinderGeometry(3.2, 3.6, .6, 64), neutral, 0, .3, 0);
    add(new THREE.CylinderGeometry(.18, .18, 2.2, 16), neutral, 0, 1.6, 0);
    const core = add(new THREE.SphereGeometry(.9, 40, 28), mat(col(0)), 0, 7, 0);
    const turns = [1, 2, 3, 2, 1, 3];
    for (let i = 0; i < 6; i++) {
      const r = 1.6 + i * .62, o = add(new THREE.TorusGeometry(r, .14, 18, 120), mat(col(i + 1)), 0, 7, 0);
      rs.push({ o, n: turns[i], ax: i % 3 });
      for (let k = 0; k < turns[i] * 2; k++) ev.push({ t: (k / (turns[i] * 2)) * DUR + i * .02, k: 'chime', p: i });
    }
    return {
      events: ev, cam: { r: 22, h: 9, look: 6.2 },
      update(t) {
        rs.forEach((q, i) => { const a = TAU * q.n * t / DUR; q.o.rotation.set(q.ax === 0 ? a : i * .3, q.ax === 1 ? a : 0, q.ax === 2 ? a : 0); });
        core.scale.setScalar(1 + .05 * Math.sin(TAU * t / 5));
      },
    };
  },

  // 10. loptička skáče po klávesoch tam a späť (melódia hore a dole)
  keys(M) {
    const { THREE, add, mat, col, neutral } = M, K = 8, keys = [], ev = [], hop = .625;
    add(new M.RB(K * 1.3 + 1, .5, 3.4, 3, .15), neutral, 0, .25, 0);
    for (let i = 0; i < K; i++) {
      const h = .5 + i * .35;
      const k = add(new M.RB(1.15, h, 2.4, 3, .1), mat(col(i), { unique: true, props: { emissive: col(i).clone(), emissiveIntensity: M.night ? .55 : 0 } }), (i - (K - 1) / 2) * 1.3, .5 + h / 2, 0);
      keys.push({ k, h, x: (i - (K - 1) / 2) * 1.3 });
    }
    const seq = []; for (let i = 0; i < K; i++) seq.push(i); for (let i = K - 2; i > 0; i--) seq.push(i);   // 14 dopadov
    const per = seq.length * hop;   // 8,75 s -> video 20 s = 2,29 kola: použijeme 16 dopadov na kolo
    const S = [...seq, seq[0], seq[1]].slice(0, 16), cyc = 16 * hop;   // 10 s
    const balls = [0, 8].map(o => ({ o, m: add(new THREE.SphereGeometry(.38, 32, 24), mat(col(3))) }));
    for (let n = 0; n < DUR / hop; n++) for (const b of balls) ev.push({ t: n * hop, k: 'pling', p: S[(n + b.o) % 16] % 7 });
    const at = (j) => keys[S[((j % 16) + 16) % 16]];
    return {
      events: ev, cam: { r: 25, h: 8, look: 2.2, a0: 1.57 - .3, front: 1 },
      update(t) {
        keys.forEach(k => { k.k.position.y = .5 + k.h / 2; if (!M.night) k.k.material.emissiveIntensity = 0; });
        for (const b of balls) {
          const n = Math.floor(t / hop), u = t / hop - n, A = at(n + b.o), B = at(n + 1 + b.o);
          const y0 = .5 + A.h + .38, y1 = .5 + B.h + .38, y = y0 + (y1 - y0) * u + 2.2 * 4 * u * (1 - u);
          b.m.position.set(A.x + (B.x - A.x) * u, y, b.o ? .6 : -.6);
          const press = Math.exp(-u * 10); A.k.position.y = .5 + A.h / 2 - .06 * press; A.k.material.emissiveIntensity = Math.max(A.k.material.emissiveIntensity, .8 * press);
        }
      },
    };
  },

  // 11. rad lopatiek ako vlna na mori
  paddles(M) {
    const { THREE, add, mat, grad, neutral } = M, N = 26, ps = [], ev = [];
    add(new M.RB(N * .5 + 1, .4, 2.4, 3, .15), neutral, 0, .2, 0);
    const g = new M.RB(.32, 3.2, 1.6, 3, .1);
    for (let i = 0; i < N; i++) {
      const p = add(g, mat(grad(i / (N - 1))), (i - (N - 1) / 2) * .5, 2.4, 0);
      ps.push(p);
      for (let k = 0; k < 4; k++) ev.push({ t: k * 5 + i * (5 / N) * .5, k: 'tick', p: Math.floor(i / N * 7) });
    }
    return {
      events: ev, cam: { r: 27, h: 7, look: 2.4, a0: 1.57 - .45, front: 1 },
      update(t) { ps.forEach((p, i) => { p.rotation.x = Math.PI * smooth(frac(t / 5 - i / N * .5) * 2 > 1 ? 1 : frac(t / 5 - i / N * .5) * 2); }); },
    };
  },

  // 12. kocka 3×3×3: vrstvy sa otáčajú a vrátia späť
  cube(M) {
    const { THREE, add, mat, grad, neutral } = M, S = 1.05, cs = [], ev = [];
    add(new THREE.CylinderGeometry(3.6, 4, .5, 64), neutral, 0, .25, 0);
    const g = new M.RB(S * .94, S * .94, S * .94, 3, .12), C = new THREE.Vector3(0, 3.4, 0);
    for (let x = -1; x <= 1; x++) for (let y = -1; y <= 1; y++) for (let z = -1; z <= 1; z++) {
      const m = add(g, mat(grad(((x + 1) * 9 + (y + 1) * 3 + (z + 1)) / 26))); cs.push({ m, p0: new THREE.Vector3(x, y, z) });
    }
    const AX = [new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, 1)];
    const half = [[1, 1], [0, -1], [2, 1], [1, -1], [0, 1], [2, -1], [1, 0], [0, 0]];   // [os, vrstva]
    const mv = [...half.map(([a, l]) => [a, l, 1]), ...half.slice().reverse().map(([a, l]) => [a, l, -1])];   // 16 ťahov, potom späť
    const step = DUR / mv.length;
    mv.forEach((_, i) => ev.push({ t: i * step + step * .7, k: 'clack', p: i % 6 }));
    const q = new THREE.Quaternion();
    return {
      events: ev, cam: { r: 15, h: 9, look: 3.2 },
      update(t) {
        const n = Math.floor(t / step), u = smooth(Math.min(1, (t / step - n) / .7));
        for (const c of cs) {
          const pos = c.p0.clone(), rot = new THREE.Quaternion();
          for (let i = 0; i <= n && i < mv.length; i++) {
            const [a, l, s] = mv[i], f = i < n ? 1 : u;
            if (Math.round(pos.getComponent(a)) !== l || f === 0) continue;
            q.setFromAxisAngle(AX[a], s * f * Math.PI / 2);
            pos.applyQuaternion(q); rot.premultiply(q);
            if (i < n) pos.set(Math.round(pos.x), Math.round(pos.y), Math.round(pos.z));
          }
          c.m.position.copy(pos.multiplyScalar(S).add(C)); c.m.quaternion.copy(rot);
        }
      },
    };
  },
};

// ---------------------------------------------------------------- zvuk (bez súborov, syntéza v prehliadači)
const SCALE = [0, 2, 4, 7, 9, 12, 14, 16, 19];
async function audio(events, key = 0) {
  const sr = 44100, tail = 3, ctx = new OfflineAudioContext(2, sr * (DUR + tail), sr);
  const out = ctx.createGain(); out.gain.value = .5; out.connect(ctx.destination);
  const rev = ctx.createConvolver(), ir = ctx.createBuffer(2, sr * 2, sr);
  for (let ch = 0; ch < 2; ch++) { const d = ir.getChannelData(ch); for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / d.length, 3); }
  rev.buffer = ir; const wet = ctx.createGain(); wet.gain.value = .22; rev.connect(wet); wet.connect(out);
  const bus = ctx.createGain(); bus.connect(out); bus.connect(rev);
  const noise = ctx.createBuffer(1, sr, sr); { const d = noise.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; }
  const base = 523.25 * Math.pow(2, key / 12), hz = p => base * Math.pow(2, SCALE[p % SCALE.length] / 12);
  const tone = (t, f, dec, amp, type = 'sine') => { const o = ctx.createOscillator(), g = ctx.createGain(); o.type = type; o.frequency.value = f; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(amp, t + .004); g.gain.exponentialRampToValueAtTime(.0001, t + dec); o.connect(g); g.connect(bus); o.start(t); o.stop(t + dec + .05); };
  const nz = (t, f, q, dec, amp) => { const s = ctx.createBufferSource(), b = ctx.createBiquadFilter(), g = ctx.createGain(); s.buffer = noise; b.type = 'bandpass'; b.frequency.value = f; b.Q.value = q; g.gain.setValueAtTime(amp, t); g.gain.exponentialRampToValueAtTime(.0001, t + dec); s.connect(b); b.connect(g); g.connect(bus); s.start(t, Math.random() * .5); s.stop(t + dec + .05); };
  const thump = (t, amp) => { const o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.setValueAtTime(140, t); o.frequency.exponentialRampToValueAtTime(45, t + .12); g.gain.setValueAtTime(amp, t); g.gain.exponentialRampToValueAtTime(.0001, t + .18); o.connect(g); g.connect(bus); o.start(t); o.stop(t + .2); };
  for (const e of events) {
    const t = e.t + .001, p = e.p || 0;
    if (e.k === 'pling') { tone(t, hz(p), 1.4, .22); tone(t, hz(p) * 4, .12, .05); thump(t, .25); }
    else if (e.k === 'chime') { tone(t, hz(p), 2.6, .16); tone(t, hz(p) * 2.01, 1.6, .06); tone(t, hz(p) * 3.02, .9, .03); }
    else if (e.k === 'tick') { tone(t, hz(p) * 2, .09, .07); nz(t, 4200, 3, .03, .08); }
    else if (e.k === 'click') { nz(t, 2600 + p * 180, 6, .045, .35); tone(t, hz(p) * 2, .08, .05); }
    else if (e.k === 'clack') { nz(t, 1800, 4, .06, .4); thump(t, .3); tone(t, hz(p), .5, .08); }
    else if (e.k === 'thud') { thump(t, .55); nz(t, 900, 2, .05, .15); tone(t, hz(p) / 2, .6, .1); }
    else if (e.k === 'chop') { nz(t, 3200, 1.5, .07, .5); thump(t, .45); tone(t, hz(p), .35, .05); }
  }
  // tichý podklad: akordy, ktoré sa menia každých 5 s (opakuje sa presne s videom)
  const chords = [[0, 4, 7], [-3, 0, 4], [-7, -3, 0], [-5, -1, 2]];
  chords.forEach((ch, i) => ch.forEach(s => {
    const f = base / 2 * Math.pow(2, s / 12);
    for (const st of [i * 5 - 1, i * 5 + 19]) {
      if (st > DUR + tail || st + 7 < 0) continue;
      const o = ctx.createOscillator(), g = ctx.createGain(), t0 = Math.max(0, st);
      o.frequency.value = f; g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(.025, st + 3.5); g.gain.linearRampToValueAtTime(0, st + 7);
      o.connect(g); g.connect(out); o.start(t0); o.stop(Math.max(t0 + .01, st + 7.1));
    }
  }));
  const buf = await ctx.startRendering(), n = sr * DUR;
  const L = buf.getChannelData(0), Rr = buf.getChannelData(1);
  for (let i = 0; i < sr * tail; i++) { L[i] += L[n + i]; Rr[i] += Rr[n + i]; }   // dozvuk z konca na začiatok = plynulá slučka
  const wav = new DataView(new ArrayBuffer(44 + n * 4)), s = (o, x) => [...x].forEach((c, i) => wav.setUint8(o + i, c.charCodeAt(0)));
  s(0, 'RIFF'); wav.setUint32(4, 36 + n * 4, true); s(8, 'WAVEfmt '); wav.setUint32(16, 16, true); wav.setUint16(20, 1, true); wav.setUint16(22, 2, true);
  wav.setUint32(24, sr, true); wav.setUint32(28, sr * 4, true); wav.setUint16(32, 4, true); wav.setUint16(34, 16, true); s(36, 'data'); wav.setUint32(40, n * 4, true);
  let pk = 1e-6; for (let i = 0; i < n; i++) pk = Math.max(pk, Math.abs(L[i]), Math.abs(Rr[i]));
  for (let i = 0; i < n; i++) { wav.setInt16(44 + i * 4, L[i] / pk * 30000, true); wav.setInt16(46 + i * 4, Rr[i] / pk * 30000, true); }
  const bytes = new Uint8Array(wav.buffer); let bin = ''; for (let i = 0; i < bytes.length; i += 32768) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 32768));
  return btoa(bin);
}

window.LOOP = { setup, render, audio, FPS, DUR, machines: Object.keys(MACHINES) };

