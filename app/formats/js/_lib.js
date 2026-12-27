// Spoločná knižnica formátov bez AI: kreslenie (canvas 2D) a zvuk (OfflineAudioContext). 21.12.2026
const CV = document.getElementById('cv'), X = CV.getContext('2d');
const W = 1080, H = 1920, FPS = 30;
const FONT = '-apple-system, "SF Pro Display", "Inter Display", Inter, "Helvetica Neue", Arial, sans-serif';
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const ease = t => { t = clamp(t); return t * t * (3 - 2 * t); };
const back = t => { t = clamp(t) - 1; const s = 1.7; return t * t * ((s + 1) * t + s) + 1; };
// deterministický náhodný generátor (rovnaké semienko = rovnaké video)
function RNG(seed) { let s = (Math.imul((seed >>> 0) ^ 0x9E3779B9, 2654435761) >>> 0) || 1; const f = () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; for (let i = 0; i < 8; i++) f();
  f.range = (a, b) => a + (b - a) * f(); f.int = (a, b) => Math.floor(a + (b - a + 1) * f()); f.pick = a => a[Math.floor(f() * a.length)];
  f.normal = () => { let u = 0, v = 0; while (!u) u = f(); v = f(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }; return f; }
function rgba(c, a = 1) { return `rgba(${Math.round(c[0] * 255)},${Math.round(c[1] * 255)},${Math.round(c[2] * 255)},${a})`; }
function hex(h) { h = h.replace('#', ''); return [parseInt(h.slice(0, 2), 16) / 255, parseInt(h.slice(2, 4), 16) / 255, parseInt(h.slice(4, 6), 16) / 255]; }
function rrect(x, y, w, h, r) { r = Math.max(0, Math.min(r, Math.abs(w) / 2, Math.abs(h) / 2)); X.beginPath(); X.moveTo(x + r, y); X.arcTo(x + w, y, x + w, y + h, r); X.arcTo(x + w, y + h, x, y + h, r); X.arcTo(x, y + h, x, y, r); X.arcTo(x, y, x + w, y, r); X.closePath(); }
function circle(x, y, r) { X.beginPath(); X.arc(x, y, Math.max(0, r), 0, Math.PI * 2); }
// text so stredom v (x,y); stroke = hrúbka obrysu
function text(s, x, y, size, col = '#fff', o = {}) {
  const w8 = o.weight || 900; X.save(); X.font = `${w8} ${size}px ${FONT}`; X.textAlign = o.align || 'center'; X.textBaseline = 'middle';
  if (o.maxw) { const m = X.measureText(s).width; if (m > o.maxw) { size *= o.maxw / m; X.font = `${w8} ${size}px ${FONT}`; } }
  if (o.alpha !== undefined) X.globalAlpha = o.alpha;
  if (o.stroke) { X.lineJoin = 'round'; X.lineWidth = o.stroke; X.strokeStyle = o.scol || '#000'; X.strokeText(s, x, y); }
  X.fillStyle = col; X.fillText(s, x, y); X.restore();
}

// ---------------- zvuk ----------------
// SFX: zoznam udalostí, ktoré sa naplánujú do OfflineAudioContext. Hudba: vlastná syntéza (bez autorských práv).
const SFX = [];
function sfx(t, kind, o = {}) { SFX.push([t, kind, o]); }
let _noise = null;
function noiseBuf(ac) { if (_noise) return _noise; const b = ac.createBuffer(1, ac.sampleRate * 2, ac.sampleRate), d = b.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; return (_noise = b); }
function env(ac, g, t, a, peak, dec) { g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(peak, t + a); g.gain.exponentialRampToValueAtTime(0.0001, t + a + dec); }
function osc(ac, dst, t, f, type, peak, dec, a = .004, pan = 0, f2 = null) {
  const o = ac.createOscillator(), g = ac.createGain(), p = ac.createStereoPanner(); o.type = type; o.frequency.setValueAtTime(f, t);
  if (f2) o.frequency.exponentialRampToValueAtTime(f2, t + a + dec); p.pan.value = pan;
  env(ac, g, t, a, peak, dec); o.connect(g); g.connect(p); p.connect(dst); o.start(t); o.stop(t + a + dec + .05);
}
function nz(ac, dst, t, dur, peak, ftype, freq, q = .7, a = .003, pan = 0, f2 = null) {
  const s = ac.createBufferSource(); s.buffer = noiseBuf(ac); s.loop = true; const f = ac.createBiquadFilter(); f.type = ftype; f.frequency.setValueAtTime(freq, t); f.Q.value = q;
  if (f2) f.frequency.exponentialRampToValueAtTime(f2, t + dur); const g = ac.createGain(), p = ac.createStereoPanner(); p.pan.value = pan;
  env(ac, g, t, a, peak, dur); s.connect(f); f.connect(g); g.connect(p); p.connect(dst); s.start(t, Math.random()); s.stop(t + a + dur + .05);
}
const NOTE = m => 440 * Math.pow(2, (m - 69) / 12);
// hudba: akordy (pad), basa, arpeggio, jemné bicie
function music(ac, dst, T, o = {}) {
  const bpm = o.bpm || 110, key = o.key || 57, prog = o.prog || [[0, 4, 7], [-3, 0, 4], [5, 9, 12], [7, 11, 14]], beat = 60 / bpm, bar = beat * 4, vol = o.vol || 1;
  let b = 0;
  for (let t = 0; t < T - .2; t += bar, b++) {
    const ch = prog[b % prog.length];
    for (const c of ch) { const fo = ac.createOscillator(), g = ac.createGain(); fo.type = 'triangle'; fo.frequency.value = NOTE(key + 12 + c);
      g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(.035 * vol, t + .25); g.gain.setValueAtTime(.035 * vol, t + bar - .2); g.gain.linearRampToValueAtTime(0.0001, t + bar);
      fo.connect(g); g.connect(dst); fo.start(t); fo.stop(t + bar + .05); }
    for (let k = 0; k < 4; k++) osc(ac, dst, t + k * beat, NOTE(key - 12 + ch[0]), 'triangle', .22 * vol, beat * .9, .01);
    const nt = [ch[0], ch[1], ch[2], ch[1] + 12, ch[2], ch[1], ch[0] + 12, ch[2]];
    for (let k = 0; k < 8; k++) osc(ac, dst, t + k * beat / 2, NOTE(key + 24 + nt[k]), 'square', .025 * vol, beat * .5, .002, Math.sin(k) * .5);
    if (o.drums !== false) for (let k = 0; k < 4; k++) {
      osc(ac, dst, t + k * beat, 150, 'sine', .7 * vol, .3, .002, 0, 45);
      if (k % 2) nz(ac, dst, t + k * beat, .15, .18 * vol, 'highpass', 1500);
      nz(ac, dst, t + k * beat + beat / 2, .04, .05 * vol, 'highpass', 7000);
    }
  }
}
function wavB64(buf) {
  const n = buf.length, ch = buf.numberOfChannels, sr = buf.sampleRate, L = buf.getChannelData(0), R = ch > 1 ? buf.getChannelData(1) : L;
  let mx = 1e-6; for (let i = 0; i < n; i++) mx = Math.max(mx, Math.abs(L[i]), Math.abs(R[i]));
  const ab = new ArrayBuffer(44 + n * 4), v = new DataView(ab); const ws = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
  ws(0, 'RIFF'); v.setUint32(4, 36 + n * 4, true); ws(8, 'WAVE'); ws(12, 'fmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 2, true);
  v.setUint32(24, sr, true); v.setUint32(28, sr * 4, true); v.setUint16(32, 4, true); v.setUint16(34, 16, true); ws(36, 'data'); v.setUint32(40, n * 4, true);
  const k = .95 / mx;
  for (let i = 0, o = 44; i < n; i++, o += 4) { v.setInt16(o, clamp(L[i] * k, -1, 1) * 32767, true); v.setInt16(o + 2, clamp(R[i] * k, -1, 1) * 32767, true); }
  const u8 = new Uint8Array(ab); let s = ''; for (let i = 0; i < u8.length; i += 32768) s += String.fromCharCode.apply(null, u8.subarray(i, i + 32768)); return btoa(s);
}
// spoločná funkcia sound(): hudba + efekty z formátu (play(ac, sfxBus, t, kind, o))
async function renderSound(T, musicOpt, play, mvol = .45) {
  const ac = new OfflineAudioContext(2, Math.ceil(T * 44100), 44100);
  const comp = ac.createDynamicsCompressor(); comp.threshold.value = -18; comp.ratio.value = 4; comp.connect(ac.destination);
  const mb = ac.createGain(); mb.gain.value = mvol; mb.connect(comp);
  const fb = ac.createGain(); fb.gain.value = 1; fb.connect(comp);
  if (musicOpt) music(ac, mb, T, musicOpt);
  for (const [t, kind, o] of SFX) if (t < T) play(ac, fb, t, kind, o);
  const fo = ac.createGain(); // koniec plynulo
  return wavB64(await ac.startRendering());
}
