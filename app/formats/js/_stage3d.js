// Spoločné 3D štúdio pre formáty na plátne (29.12.2026, Oliver: „vizuálne sú ešte slabučké“).
// Fyzika formátu ostáva v 2D (pixely 1080x1920), štúdio ju nakreslí ako skutočné 3D: mäkké svetlo, tiene, lesk, materiály.
// Rovina z = 0 sedí presne na pixely plátna, takže texty z X (2D) sadnú na veci v 3D. 1 jednotka = 100 px.
const T3 = window.THREE, U = 100;
const px = x => (x - 540) / U, py = y => (960 - y) / U;
const ST = {
  init(o = {}) {
    const c = document.createElement('canvas'); c.width = W; c.height = H;
<<<<<<< HEAD
    const R = this.R = new T3.WebGLRenderer({ canvas: c, antialias: true, preserveDrawingBuffer: true, alpha: !!o.alpha }); R.setPixelRatio(1); R.setSize(W, H, false);
=======
    const R = this.R = new T3.WebGLRenderer({ canvas: c, antialias: true, preserveDrawingBuffer: true }); R.setPixelRatio(1); R.setSize(W, H, false);
>>>>>>> origin/main
    R.shadowMap.enabled = true; R.shadowMap.type = T3.VSMShadowMap; R.toneMapping = T3.NeutralToneMapping; R.toneMappingExposure = o.exposure || .92;
    this.env = this.softboxes(o.dark); this.reset(o); return this;
  },
  // štúdiové svetlá, ktoré sa odrážajú v lesklých veciach (namiesto HDRI fotky)
  softboxes(dark) {
    const s = new T3.Scene(), box = (x, y, z, w, h, d, c, k) => { const m = new T3.Mesh(new T3.BoxGeometry(w, h, d), new T3.MeshBasicMaterial({ color: new T3.Color(c).multiplyScalar(k), side: T3.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); s.add(m); };
    const room = new T3.Mesh(new T3.SphereGeometry(40, 32, 16), new T3.ShaderMaterial({ side: T3.BackSide, uniforms: { a: { value: new T3.Color(dark ? '#1a1c2e' : '#dfe6f2') }, b: { value: new T3.Color(dark ? '#05060c' : '#77808f') } },
      vertexShader: 'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'uniform vec3 a,b;varying vec3 p;void main(){gl_FragColor=vec4(mix(b,a,smoothstep(-.6,.9,p.y)),1.);}' })); s.add(room);
    box(-14, 13, 13, 11, 11, .1, '#ffffff', 9); box(17, 5, 9, 3.2, 17, .1, '#dfeaff', 6); box(0, 20, -2, 16, 7, .1, '#fff4e0', 5); box(-18, -3, 5, 2.2, 13, .1, '#ffd9b8', 3); box(4, -14, 14, 14, 3, .1, '#ffffff', 1.2);
    const g = new T3.PMREMGenerator(this.R), t = g.fromScene(s, .025, .1, 100).texture; g.dispose(); return t;
  },
  reset(o = {}) {
    if (this.S) this.S.traverse(m => { if (m.geometry) m.geometry.dispose(); });
    const S = this.S = new T3.Scene(); S.environment = this.env; S.environmentIntensity = o.envk || .9; this.cam = 0;
    // kamera s posunutým hľadáčikom: vidno hrany zhora aj zboku, ale rovina z = 0 ostáva presne na pixeloch
    this.dist = o.dist || 46; this.eye = o.eye || [1.6, 6.5]; this.C = new T3.PerspectiveCamera(20, W / H, 1, 200);
    const sun = this.sun = new T3.DirectionalLight(o.sun || '#fff1dc', o.sunk || 2.2); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.radius = 6; sun.shadow.blurSamples = 12; sun.shadow.bias = -.0006; sun.shadow.normalBias = .03;
    const sc = sun.shadow.camera; sc.left = -9; sc.right = 9; sc.top = 13; sc.bottom = -13; sc.near = 1; sc.far = 60; S.add(sun, sun.target);
    const rim = new T3.DirectionalLight(o.rim || '#bcd4ff', .8); rim.position.set(9, 2, 8); S.add(rim);
    this.view(0, 0, 0);
  },
  view(camY, sx = 0, sy = 0) {
    this.cam = camY; const cy = -camY / U, [ex, ey] = this.eye, C = this.C, d = this.dist, n = 1, k = n / d;
    C.position.set(ex, cy + ey, d); C.quaternion.identity(); C.updateMatrixWorld(true);
    const l = -5.4 - ex + sx / U, r = 5.4 - ex + sx / U, b = -9.6 - ey + sy / U, t = 9.6 - ey + sy / U;
    C.projectionMatrix.makePerspective(l * k, r * k, t * k, b * k, n, 200); C.projectionMatrixInverse.copy(C.projectionMatrix).invert();
    this.sun.position.set(-5, cy + 13, 24); this.sun.target.position.set(0, cy, 0); this.sun.target.updateMatrixWorld();
  },
  draw() { this.R.render(this.S, this.C); X.drawImage(this.R.domElement, 0, 0); },
  add(m, cast = true, recv = true) { m.castShadow = cast; m.receiveShadow = recv; this.S.add(m); return m; },
  // ---------- materiály ----------
  mat(kind, col = '#888') {
    const c = new T3.Color(col), P = T3.MeshPhysicalMaterial;
    switch (kind) {
      case 'chrome': return new P({ color: c, metalness: 1, roughness: .13 });
      case 'gold': return new P({ color: '#ffbf47', metalness: 1, roughness: .2 });
      case 'steel': return new P({ color: c, metalness: .92, roughness: .36 });
      case 'rubber': return new P({ color: c, roughness: .55, clearcoat: .25, clearcoatRoughness: .5 });
      case 'jelly': { const m = new P({ color: c, roughness: .12, clearcoat: 1, clearcoatRoughness: .03, transparent: true, opacity: .96 }); m.envMapIntensity = .7; return this.glow(m, c); }
      case 'candy': return new P({ color: c, roughness: .28, clearcoat: 1, clearcoatRoughness: .06 });
      case 'glass': return new P({ color: c, roughness: .04, clearcoat: 1, transparent: true, opacity: .2, depthWrite: false, side: T3.DoubleSide });
      case 'concrete': return new P({ color: c, roughness: .92, map: this.noise('concrete'), bumpMap: this.noise('concrete'), bumpScale: 1.2 });
      case 'marble': return new P({ color: c, roughness: .22, clearcoat: .6, clearcoatRoughness: .1, map: this.noise('marble') });
      case 'wood': return new P({ color: c, roughness: .5, clearcoat: .35, clearcoatRoughness: .3, map: this.noise('wood') });
      default: return new P({ color: c, roughness: .8 });
    }
  },
  // svetlo prechádzajúce hmotou: okraje rôsolu žiaria vlastnou farbou
  glow(m, c) { m.onBeforeCompile = s => { s.uniforms.gc = { value: c.clone().offsetHSL(0, .1, .02) }; s.fragmentShader = 'uniform vec3 gc;\n' + s.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\nfloat gf=pow(1.-abs(dot(normalize(vNormal),normalize(vViewPosition))),1.6);totalEmissiveRadiance+=gc*(.10+.3*gf);'); }; return m; },
  noise(kind) {
    this.nz = this.nz || {}; if (this.nz[kind]) return this.nz[kind];
    const n = 512, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d'), r = RNG(kind.length * 977), im = g.createImageData(n, n), lat = {};
    const v = (x, y, f, k) => { x *= f; y *= f; const xi = Math.floor(x), yi = Math.floor(y), u = ease(x - xi), w = ease(y - yi), q = (a, b) => { const key = k * 1e6 + (((b % f) + f) % f) * 1000 + ((a % f) + f) % f; return lat[key] ?? (lat[key] = r()); }; return (q(xi, yi) * (1 - u) + q(xi + 1, yi) * u) * (1 - w) + (q(xi, yi + 1) * (1 - u) + q(xi + 1, yi + 1) * u) * w; };
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const a = x / n, b = y / n; let s = 0, am = .5; const fs = kind === 'wood' ? [4, 8, 64] : [4, 8, 16, 32, 64, 128]; for (let i = 0; i < fs.length; i++) { s += am * v(a, b, fs[i], i); am *= .55; }
      let q; if (kind === 'concrete') q = 205 + 70 * (s - .5) + (r() < .004 ? -70 : 0) + (r() - .5) * 16; else if (kind === 'marble') { const l = Math.abs(Math.sin((a * 2 + b * 3 + s * 2.6) * Math.PI)); q = 246 - 95 * Math.pow(1 - l, 7) - 18 * s; } else q = 200 + 45 * Math.sin((b * 14 + s * 5) * Math.PI) + (r() - .5) * 14;
      const o = (y * n + x) * 4; im.data[o] = q; im.data[o + 1] = q; im.data[o + 2] = q; im.data[o + 3] = 255; }
    g.putImageData(im, 0, 0); const t = new T3.CanvasTexture(c); t.wrapS = t.wrapT = T3.RepeatWrapping; t.repeat.set(.18, .18); t.colorSpace = T3.SRGBColorSpace; t.anisotropy = 4; return (this.nz[kind] = t);
  },
  // ---------- tvary ----------
  // tyč medzi dvoma bodmi (px), hrúbka r (px), hĺbka z0..z1, zaoblené hrany
  bar(x1, y1, x2, y2, r, z0, z1, m) {
    const L = Math.hypot(x2 - x1, y2 - y1) / U, w = r / U, bv = Math.min(w * .45, .05), s = new T3.Shape(), q = w - bv; s.absarc(L / 2, 0, q, -Math.PI / 2, Math.PI / 2); s.absarc(-L / 2, 0, q, Math.PI / 2, Math.PI * 1.5); s.closePath();
    const g = new T3.ExtrudeGeometry(s, { depth: z1 - z0 - 2 * bv, bevelThickness: bv, bevelSize: bv, bevelSegments: 3, curveSegments: 10 }); g.translate(0, 0, z0 + bv);
    const b = this.add(new T3.Mesh(g, m)); b.position.set(px((x1 + x2) / 2), py((y1 + y2) / 2), 0); b.rotation.z = -Math.atan2(y2 - y1, x2 - x1); return b;
  },
<<<<<<< HEAD
  rbox(w, h, d, bv, m) { const a = w / 2 - bv, b = h / 2 - bv, r = Math.min(bv * 1.2, a, b) * .999, P = []; for (const [x, y, q] of [[a - r, -b + r, 3], [a - r, b - r, 0], [-a + r, b - r, 1], [-a + r, -b + r, 2]]) for (let i = 0; i < 8; i++) { const t = (q + i / 7) * Math.PI / 2; P.push(new T3.Vector2(x + r * Math.cos(t), y + r * Math.sin(t))); } const s = new T3.Shape(P);
=======
  rbox(w, h, d, bv, m) { const s = new T3.Shape(), a = w / 2 - bv, b = h / 2 - bv, r = Math.min(bv * 1.2, a, b); s.moveTo(-a + r, -b); s.lineTo(a - r, -b); s.absarc(a - r, -b + r, r, -Math.PI / 2, 0); s.lineTo(a, b - r); s.absarc(a - r, b - r, r, 0, Math.PI / 2); s.lineTo(-a + r, b); s.absarc(-a + r, b - r, r, Math.PI / 2, Math.PI); s.lineTo(-a, -b + r); s.absarc(-a + r, -b + r, r, Math.PI, Math.PI * 1.5);
>>>>>>> origin/main
    const g = new T3.ExtrudeGeometry(s, { depth: d - 2 * bv, bevelThickness: bv, bevelSize: bv, bevelSegments: 4, curveSegments: 6 }); g.translate(0, 0, -d / 2 + bv); return this.add(new T3.Mesh(g, m)); },
  cyl(x, y, r, z0, z1, m, seg = 40) { const s = new T3.Shape(), bv = Math.min(r / U * .3, .06); s.absarc(0, 0, r / U - bv, 0, Math.PI * 2); const g = new T3.ExtrudeGeometry(s, { depth: z1 - z0 - 2 * bv, bevelThickness: bv, bevelSize: bv, bevelSegments: 3, curveSegments: seg / 2 }); g.translate(0, 0, z0 + bv); const b = this.add(new T3.Mesh(g, m)); b.position.set(px(x), py(y), 0); return b; },
  // zadná stena s jemným prechodom, na ktorú padajú tiene
  wall(c1, c2, z = -1.9, kind = '') {
    const g = new T3.PlaneGeometry(40, 400), m = this.mat(kind, '#ffffff'); m.envMapIntensity = .5; const a = new T3.Color(c1), b = new T3.Color(c2);
    m.onBeforeCompile = s => { s.uniforms.wa = { value: a }; s.uniforms.wb = { value: b }; s.fragmentShader = 'uniform vec3 wa,wb;\n' + s.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\nvec2 wq=gl_FragCoord.xy/vec2(1080.,1920.);diffuseColor.rgb*=mix(wb,wa,smoothstep(.05,.95,wq.y))*(1.-.35*smoothstep(.35,.95,length(wq-vec2(.5,.55))));'); };
    const w = this.add(new T3.Mesh(g, m), false); w.position.z = z; return w;
  },
  // mäkké teleso z obrysu: nafúkne sa do hĺbky podľa toho, aký je široký (objem ostáva)
  blob(n, m, thick) {
    const K = 9, N = n * 3, pos = new Float32Array((2 * (K * N) + 2 - N) * 3), idx = [], g = new T3.BufferGeometry(), F = k => 1 + (k - 1) * N, front = (k, i) => k === 0 ? 0 : F(k) + i % N, B0 = 1 + K * N, back = (k, i) => k === K ? front(K, i) : k === 0 ? B0 : B0 + 1 + (k - 1) * N + i % N;
    for (const [fn, fl] of [[front, 0], [back, 1]]) for (let k = 0; k < K; k++) for (let i = 0; i < N; i++) { const a = fn(k, i), b = fn(k + 1, i), c = fn(k + 1, i + 1), d = fn(k, i + 1); const t = k === 0 ? [[a, b, c]] : [[a, b, c], [a, c, d]]; for (const q of t) idx.push(...(fl ? q : [q[0], q[2], q[1]])); }
    g.setAttribute('position', new T3.BufferAttribute(pos, 3)); g.setIndex(idx); const me = this.add(new T3.Mesh(g, m)); me.frustumCulled = false;
    const us = Array.from({ length: K + 1 }, (_, k) => Math.sin(k / K * Math.PI / 2)), zs = us.map(u => Math.pow(Math.max(0, 1 - Math.pow(u, 2.5)), .5));
    me.set = (p, cx, cy, T) => { const q = []; for (let i = 0; i < n; i++) { const p0 = p[(i + n - 1) % n], a = p[i], b = p[(i + 1) % n], p3 = p[(i + 2) % n]; for (let s = 0; s < 3; s++) { const t = s / 3, t2 = t * t, t3 = t2 * t, c = k => .5 * (2 * a[k] + (b[k] - p0[k]) * t + (2 * p0[k] - 5 * a[k] + 4 * b[k] - p3[k]) * t2 + (3 * a[k] - p0[k] - 3 * b[k] + p3[k]) * t3); q.push([px(c(0)), py(c(1))]); } }
      const X0 = px(cx), Y0 = py(cy), put = (i, x, y, z) => { pos[i * 3] = x; pos[i * 3 + 1] = y; pos[i * 3 + 2] = z; }; put(0, X0, Y0, T); put(B0, X0, Y0, -T);
      for (let k = 1; k <= K; k++) for (let i = 0; i < N; i++) { const x = X0 + (q[i][0] - X0) * us[k], y = Y0 + (q[i][1] - Y0) * us[k], z = T * zs[k]; put(front(k, i), x, y, z); if (k < K) put(back(k, i), x, y, -z); }
      g.attributes.position.needsUpdate = true; g.computeVertexNormals(); };
    return me;
  },
  // ---------- okamžitý režim: formát každú snímku povie, čo kde je; veci sa postavia raz a potom len presúvajú ----------
  // begin() vyčistí plátno, texty sa kreslia do X ako doteraz a end() podloží celú 3D scénu POD ne
  begin() { X.clearRect(0, 0, W, H); this.I = this.I || {}; if (this.IS !== this.S) { this.I = {}; this.IS = this.S; } for (const k in this.I) this.I[k].visible = false; },
  use(key, build) { let o = this.I[key]; if (!o) { const n = this.S.children.length, r = build(), g = new T3.Group(); for (const c of this.S.children.slice(n)) g.add(c); if (r && r.isObject3D && !r.parent) g.add(r); g.data = r; this.S.add(g); o = this.I[key] = g; } o.visible = true; return o; },
  at(o, x, y, z = 0, rot = 0, sx = 1, sy = 1, sz = 1) { o.position.set(px(x), py(y), z); o.rotation.z = -rot; o.scale.set(sx, sy, sz); return o; },
  end(sx = 0, sy = 0) { this.view(0, sx, sy); this.R.render(this.S, this.C); X.save(); X.globalCompositeOperation = 'destination-over'; X.globalAlpha = 1; X.setTransform(1, 0, 0, 1, 0, 0); X.drawImage(this.R.domElement, 0, 0); X.restore(); },
  ball(r, m, seg = 40) { return this.add(new T3.Mesh(new T3.SphereGeometry(r, seg, seg * .7 | 0), m)); },
  tube(r1, r2, h, m, seg = 48) { return this.add(new T3.Mesh(new T3.CylinderGeometry(r1, r2, h, seg), m)); },
  // rotačné teleso z obrysu [[polomer, výška], …] zdola nahor
  lathe(p, m, seg = 56) { return this.add(new T3.Mesh(new T3.LatheGeometry(p.map(q => new T3.Vector2(q[0], q[1])), seg), m)); },
  plate(p, d, bv, m) { const s = new T3.Shape(p.map(q => new T3.Vector2(q[0], q[1]))), g = new T3.ExtrudeGeometry(s, { depth: d - 2 * bv, bevelThickness: bv, bevelSize: bv, bevelSegments: 3 }); g.translate(0, 0, -d / 2 + bv); return this.add(new T3.Mesh(g, m)); },
  pic(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new T3.CanvasTexture(c); t.colorSpace = T3.SRGBColorSpace; t.anisotropy = 4; return t; },
  inst(geo, m, n) { const q = new T3.InstancedMesh(geo, m, n); q.frustumCulled = false; for (let i = 0; i < n; i++) q.setColorAt(i, new T3.Color('#fff')); return this.add(q); },
  put(q, i, x, y, z, s, rx = 0, ry = 0, rz = 0, sy = s, sz = s) { const D = this.D = this.D || new T3.Object3D(); D.position.set(px(x), py(y), z); D.rotation.set(rx, ry, rz); D.scale.set(s, sy, sz); D.updateMatrix(); q.setMatrixAt(i, D.matrix); q.instanceMatrix.needsUpdate = true; },
  tint(q, i, c) { this.K = this.K || {}; q.setColorAt(i, this.K[c] = this.K[c] || new T3.Color(c)); q.instanceColor.needsUpdate = true; },
  // guľatá postavička s očami; mood < 0 smutná
  buddy(key, x, y, r, col, mood = 0, z = 0) {
    const g = this.use('b' + key, () => { const m = this.mat('candy', col), wh = this.mat('candy', '#fff'), bl = this.mat('candy', '#0c0d12'), o = { m, wh }; this.ball(1, m, 48);
      for (const s of [-1, 1]) { const e = this.ball(.25, wh, 24); e.position.set(s * .34, .16, .84); e.scale.z = .55; const q = this.ball(.125, bl, 18); q.position.set(s * .34, .15, .96); q.scale.z = .55; }
      const arc = (a, b, y) => { const t = this.add(new T3.Mesh(new T3.TubeGeometry(new T3.CatmullRomCurve3(Array.from({ length: 9 }, (_, i) => { const w = a + (b - a) * i / 8; const X1 = Math.cos(w) * .26, Y1 = y + Math.sin(w) * .22; return new T3.Vector3(X1, Y1, Math.sqrt(Math.max(.1, 1 - X1 * X1 - Y1 * Y1)) + .01); })), 16, .042, 8), bl)); return t; };
      o.h = arc(Math.PI * 1.1, Math.PI * 1.9, -.2); o.s = arc(Math.PI * .1, Math.PI * .9, -.42); return o; });
    g.data.h.visible = mood >= 0; g.data.s.visible = mood < 0; g.data.m.color.set(col); const k = r / U; this.at(g, x, y, z, 0, k, k, k); return g;
  },
};
