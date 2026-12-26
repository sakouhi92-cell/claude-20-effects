'use strict';
// Stickman story engine. Every frame depends only on t (seconds): drawFrame(t).
// Story format: see ../references/story-format.md

const W = 1080, H = 1920, FLOOR = 1420;
const cv = document.getElementById('c');
const g = cv.getContext('2d');
const PAL = {
  bg: '#F7F5EF', ink: '#16181D', soft: '#E6E1D5', paper: '#FFFFFF',
  accent: '#FFD23F', red: '#E5484D', green: '#25A244', muted: '#8A8F98',
};
const FONT = '"Cairo", "Noto Sans Arabic", sans-serif';
const EMOJI = '"Noto Color Emoji", "Apple Color Emoji", "Segoe UI Emoji", sans-serif';

// ---------- math ----------
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, k) => a + (b - a) * k;
const eo = x => { x = clamp(x); return 1 - Math.pow(1 - x, 3); };
const eio = x => { x = clamp(x); return x * x * (3 - 2 * x); };
const spring = (x, f = 2.0, d = 6.5) => (x <= 0 ? 0 : 1 - Math.exp(-d * x) * Math.cos(2 * Math.PI * f * x));
const rad = d => d * Math.PI / 180;
function hash(n) { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); }
function strSeed(s) { let h = 7; for (const c of String(s)) h = (h * 31 + c.charCodeAt(0)) % 100000; return h; }

let S = null;          // prepared story
let EVENTS = [];       // audio events (absolute seconds)

// ---------- poses ----------
// Angles in degrees. Limb [upper, lower]: 0 = straight down, 90 = forward (facing side), 180 = up.
// lower is relative to upper. lean = spine tilt forward. lift = jump height (px).
const POSES = {
  idle: t => ({ lean: 0, head: 0, aF: [12 + 3 * Math.sin(t * 2), 14], aB: [-12 - 3 * Math.sin(t * 2), -14], lF: [7, 0], lB: [-7, 0], lift: 0, face: 'neutral', breathe: 1 }),
  happy: t => { const b = Math.abs(Math.sin(t * 6.5)); return { lean: 0, head: -6, aF: [150 + 12 * Math.sin(t * 13), 12], aB: [-150 - 12 * Math.sin(t * 13), -12], lF: [10, -25 * b], lB: [-10, -25 * b], lift: 55 * b, face: 'smile' }; },
  cheer: t => ({ lean: -4, head: -6, aF: [165, 8 * Math.sin(t * 11)], aB: [-25, -40], lF: [8, 0], lB: [-8, 0], lift: 14 * Math.abs(Math.sin(t * 5.5)), face: 'smile' }),
  wave: t => ({ lean: 0, head: -4, aF: [145, 35 + 25 * Math.sin(t * 10)], aB: [-12, -12], lF: [7, 0], lB: [-7, 0], face: 'smile' }),
  sad: t => ({ lean: 16, head: 30, aF: [3, 3], aB: [-3, -3], lF: [3, -8], lB: [-3, -8], lift: 0, face: 'sad', breathe: 0.5 }),
  shock: t => ({ lean: -14, head: -12, aF: [118, 38], aB: [-118, -38], lF: [22, 0], lB: [-22, 0], face: 'shock', jitter: 3 }),
  think: t => ({ lean: 3, head: 12 + 4 * Math.sin(t * 1.6), aF: [32, 138], aB: [-30, -100], lF: [6, 0], lB: [-6, 0], face: 'think' }),
  point: t => ({ lean: 6, head: 0, aF: [92 + 3 * Math.sin(t * 3), 0], aB: [-10, -10], lF: [10, 0], lB: [-8, 0], face: 'neutral' }),
  pointUp: t => ({ lean: -2, head: -14, aF: [138 + 3 * Math.sin(t * 3), -4], aB: [-12, -14], lF: [9, 0], lB: [-9, 0], face: 'smile' }),
  proud: t => ({ lean: -6, head: -10, aF: [-35, -95], aB: [35, 95], lF: [12, 0], lB: [-12, 0], face: 'smile', breathe: 1 }),
  walk: t => { const p = Math.sin(t * 7.5); return { lean: 7, head: 0, aF: [-28 * p, 18], aB: [28 * p, 18], lF: [30 * p, -22 * Math.max(0, -p)], lB: [-30 * p, -22 * Math.max(0, p)], lift: 7 * Math.abs(Math.sin(t * 7.5)), face: 'neutral' }; },
  run: t => { const p = Math.sin(t * 12); return { lean: 16, head: -4, aF: [-50 * p, 75], aB: [50 * p, 75], lF: [45 * p, -55 * Math.max(0, -p)], lB: [-45 * p, -55 * Math.max(0, p)], lift: 16 * Math.abs(Math.sin(t * 12)), face: 'focus' }; },
  work: t => ({ lean: 12, head: 18, aF: [62 + 20 * Math.sin(t * 11), 55], aB: [40, 75], lF: [7, 0], lB: [-7, 0], face: 'focus' }),
  phone: t => ({ lean: 4, head: 16, aF: [28, 128], aB: [-8, -8], lF: [6, 0], lB: [-6, 0], face: 'neutral' }),
  type: t => ({ lean: 10, head: 20, aF: [55, 70 + 12 * Math.sin(t * 22)], aB: [50, 72 + 12 * Math.sin(t * 22 + 2)], lF: [7, 0], lB: [-7, 0], face: 'focus' }),
  facepalm: t => ({ lean: 12, head: 22, aF: [22, 152], aB: [-5, -5], lF: [6, -6], lB: [-6, -6], face: 'sad' }),
  angry: t => ({ lean: 8, head: -4, aF: [70 + 25 * Math.sin(t * 14), 90], aB: [-30, -100], lF: [14, 0], lB: [-14, 0], face: 'angry', jitter: 2 }),
  cry: t => ({ lean: 14, head: 26, aF: [18, 150], aB: [-18, -150], lF: [4, -6], lB: [-4, -6], face: 'cry', jitter: 1.2 }),
  sit: t => ({ lean: 4, head: 8, aF: [28, 40], aB: [-8, 45], lF: [86, -86], lB: [78, -82], face: 'sad', breathe: 0.6 }),
  dance: t => { const p = Math.sin(t * 8); return { lean: 6 * p, head: 8 * p, aF: [120 + 40 * p, 40], aB: [-120 + 40 * p, -40], lF: [18 * p, -10], lB: [-18 * p, -10], lift: 10 * Math.abs(p), face: 'smile' }; },
  lie: t => ({ lean: 0, head: 0, aF: [8, 6], aB: [-8, -6], lF: [4, 0], lB: [-4, 0], rot: 90, face: 'dizzy' }),
  count: t => ({ lean: 10, head: 20, aF: [58, 60 + 18 * Math.abs(Math.sin(t * 9))], aB: [45, 70], lF: [7, 0], lB: [-7, 0], face: 'smile' }),
  shrug: t => ({ lean: 0, head: 8, aF: [70, -100], aB: [-70, 100], lF: [7, 0], lB: [-7, 0], face: 'think' }),
};
const POSE_KEYS = ['lean', 'head', 'lift', 'rot', 'jitter', 'breathe'];
function getPose(name, t) { return (POSES[name] || POSES.idle)(t); }
function blendPose(a, b, k) {
  const o = { face: k < 0.5 ? a.face : b.face };
  for (const key of POSE_KEYS) o[key] = lerp(a[key] || 0, b[key] || 0, k);
  for (const limb of ['aF', 'aB', 'lF', 'lB']) o[limb] = [lerp(a[limb][0], b[limb][0], k), lerp(a[limb][1], b[limb][1], k)];
  return o;
}

// ---------- story prep ----------
window.loadStory = function (story) {
  const st = JSON.parse(JSON.stringify(story));
  st.cast = st.cast || {};
  let t = 0;
  const prevState = {};
  for (const [id, c] of Object.entries(st.cast)) {
    c.id = id; c.color = c.color || PAL.red; c.acc = c.acc || [];
    prevState[id] = { x: c.x ?? 0.5, pose: 'idle', show: c.show !== false, dir: c.dir || ((c.x ?? 0.5) > 0.5 ? -1 : 1), scale: c.scale || 1 };
  }
  let kept = [];
  st.scenes.forEach((sc, i) => {
    sc.i = i; sc.t0 = t; t += sc.dur; sc.t1 = t;
    sc.state = {};
    for (const id of Object.keys(st.cast)) {
      const own = (sc.actors || {})[id] || {};
      const prev = prevState[id];
      const s = Object.assign({}, prev, { say: null, hold: null, face: null, move: null, label: false }, own);
      if (own.x === undefined && prev.move) s.x = prev.move[1];
      if (own.move) s.x = own.move[0];
      s.prevPose = prev.pose; s.prevX = prev.move ? prev.move[1] : prev.x; s.prevShow = prev.show;
      sc.state[id] = s;
      prevState[id] = s;
    }
    if (sc.clear) kept = [];
    sc.keptProps = kept.slice();
    const own = (sc.props || []).map((p, k) => Object.assign({ seed: i * 100 + k }, p));
    sc.ownProps = own;
    kept = kept.concat(own.filter(p => p.keep));
  });
  st.total = t;
  S = st;
  EVENTS = buildEvents(st);
  return { total: t, events: EVENTS };
};
window.getEvents = () => EVENTS;

// ---------- helpers ----------
function actorX(sc, id, tt) {
  const s = sc.state[id];
  if (s.move) {
    const d = s.moveDur || sc.dur;
    return lerp(s.move[0], s.move[1], eio((tt - (s.moveAt || 0)) / d)) * W;
  }
  if (s.prevX !== undefined && s.prevX !== s.x && (!sc.shot || SMOOTH())) return lerp(s.prevX, s.x, eio(tt / 0.5)) * W;   // shot cuts jump
  return s.x * W;
}
function sceneAt(t) {
  for (const sc of S.scenes) if (t < sc.t1) return sc;
  return S.scenes[S.scenes.length - 1];
}
function resolveX(p, sc, tt) {
  if (typeof p.at === 'string' && sc.state[p.at]) return actorX(sc, p.at, 99) + (p.dx || 0);
  if (typeof p.at === 'number') return p.at * W + (p.dx || 0);
  if (typeof p.x === 'number') return p.x * W + (p.dx || 0);
  return W / 2 + (p.dx || 0);
}
function resolveY(p) {
  if (typeof p.y === 'number') return p.y * H;
  const place = p.place || 'floor';
  const size = p.size || 120;
  if (place === 'floor') return FLOOR - size * 0.42;
  if (place === 'above') return 820;
  if (place === 'head') return 760;
  if (place === 'mid') return 1100;
  return FLOOR - size * 0.42;
}

// ---------- text ----------
function setFont(size, weight = 800) { g.font = `${weight} ${size}px ${FONT}`; }
function wrap(text, maxW, size, weight) {
  setFont(size, weight);
  const words = String(text).split(/\s+/);
  const lines = []; let cur = '';
  for (const w of words) {
    const test = cur ? cur + ' ' + w : w;
    if (g.measureText(test).width > maxW && cur) { lines.push(cur); cur = w; } else cur = test;
  }
  if (cur) lines.push(cur);
  return lines;
}
function fitLines(text, maxW, size, weight, maxLines) {
  // 1) one line if it fits at >= 80% of the size  2) fewest lines  3) balanced lines (no lonely last word)
  for (let s = size; s >= size * 0.8; s -= 2) { setFont(s, weight); if (g.measureText(text).width <= maxW) return { lines: [text], size: s }; }
  let s = size, lines = wrap(text, maxW, s, weight);
  while (lines.length > maxLines && s > 34) { s -= 4; lines = wrap(text, maxW, s, weight); }
  const k = lines.length;
  if (k > 1) {
    let lo = maxW * 0.35, hi = maxW;
    for (let it = 0; it < 12; it++) { const mid = (lo + hi) / 2; if (wrap(text, mid, s, weight).length <= k) hi = mid; else lo = mid; }
    lines = wrap(text, hi, s, weight);
  }
  return { lines, size: s };
}
function rtlText(str, x, y, size, color, weight = 800, align = 'center') {
  setFont(size, weight);
  g.direction = 'rtl'; g.textAlign = align; g.textBaseline = 'middle';
  g.fillStyle = color; g.fillText(str, x, y);
}
function roundRect(x, y, w, h, r) {
  g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}
function emoji(e, x, y, size, rot = 0, alpha = 1, sc = 1) {
  if (sc <= 0.001 || alpha <= 0.001) return;
  g.save(); g.globalAlpha *= alpha; g.translate(x, y); g.rotate(rot); g.scale(sc, sc);
  g.font = `${size}px ${EMOJI}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.direction = 'ltr';
  g.fillText(e, 0, size * 0.06);
  g.restore();
}

// ---------- stickman ----------
const R = { head: 44, neck: 10, spine: 190, au: 96, al: 90, lu: 112, ll: 112, lw: 13 };
function limb(ox, oy, a, dir, s) {
  const e = [ox + Math.sin(rad(a[0])) * R.au * s * dir, oy + Math.cos(rad(a[0])) * R.au * s];
  const h = [e[0] + Math.sin(rad(a[0] + a[1])) * R.al * s * dir, e[1] + Math.cos(rad(a[0] + a[1])) * R.al * s];
  return [e, h];
}
function leg(ox, oy, a, dir, s) {
  const k = [ox + Math.sin(rad(a[0])) * R.lu * s * dir, oy + Math.cos(rad(a[0])) * R.lu * s];
  const f = [k[0] + Math.sin(rad(a[0] + a[1])) * R.ll * s * dir, k[1] + Math.cos(rad(a[0] + a[1])) * R.ll * s];
  return [k, f];
}
function stroke(pts, w, color) {
  g.beginPath(); g.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) g.lineTo(pts[i][0], pts[i][1]);
  g.lineWidth = w; g.strokeStyle = color; g.lineCap = 'round'; g.lineJoin = 'round'; g.stroke();
}
function drawFace(hx, hy, r, dir, face, tAbs, seed, tilt) {
  g.save(); g.translate(hx, hy); g.rotate(rad(tilt) * dir * 0.5);
  const ex = dir * r * 0.28, ey = -r * 0.12, sp = r * 0.36;
  const blink = ((tAbs + hash(seed) * 3) % 3.4) < 0.11;
  g.fillStyle = PAL.ink; g.strokeStyle = PAL.ink; g.lineCap = 'round'; g.lineWidth = 6;
  const eyes = (style) => {
    for (const k of [-1, 1]) {
      const x = ex + k * sp * 0.5, y = ey;
      if (blink && style !== 'shock') { g.beginPath(); g.moveTo(x - 6, y); g.lineTo(x + 6, y); g.stroke(); continue; }
      if (style === 'shock') { g.beginPath(); g.arc(x, y, 9, 0, 7); g.lineWidth = 4.5; g.stroke(); g.beginPath(); g.arc(x, y, 3.5, 0, 7); g.fill(); g.lineWidth = 6; }
      else if (style === 'focus') { g.beginPath(); g.moveTo(x - 7, y); g.lineTo(x + 7, y); g.stroke(); }
      else if (style === 'dizzy') { g.beginPath(); g.moveTo(x - 6, y - 6); g.lineTo(x + 6, y + 6); g.moveTo(x + 6, y - 6); g.lineTo(x - 6, y + 6); g.lineWidth = 4.5; g.stroke(); g.lineWidth = 6; }
      else if (style === 'happy') { g.beginPath(); g.arc(x, y + 3, 7, Math.PI * 1.1, Math.PI * 1.9); g.lineWidth = 5; g.stroke(); g.lineWidth = 6; }
      else { g.beginPath(); g.arc(x, y, 5.5, 0, 7); g.fill(); }
    }
  };
  const brows = (kind) => {
    g.lineWidth = 5;
    for (const k of [-1, 1]) {
      const x = ex + k * sp * 0.5, y = ey - 15;
      g.beginPath();
      if (kind === 'sad') { g.moveTo(x - 8, y + (k * dir > 0 ? 4 : -4)); g.lineTo(x + 8, y + (k * dir > 0 ? -4 : 4)); }
      else if (kind === 'angry') { g.moveTo(x - 8, y + (k * dir > 0 ? -4 : 5)); g.lineTo(x + 8, y + (k * dir > 0 ? 5 : -4)); }
      else if (kind === 'up' && k === 1) { g.moveTo(x - 8, y - 6); g.lineTo(x + 8, y - 10); }
      else continue;
      g.stroke();
    }
    g.lineWidth = 6;
  };
  const mx = ex, my = r * 0.36;
  switch (face) {
    case 'smile': eyes('dot'); g.beginPath(); g.arc(mx, my - 10, 13, 0.15 * Math.PI, 0.85 * Math.PI); g.stroke(); break;
    case 'grin': eyes('happy'); g.beginPath(); g.moveTo(mx - 15, my - 4); g.quadraticCurveTo(mx, my + 14, mx + 15, my - 4); g.closePath(); g.fill(); break;
    case 'sad': eyes('dot'); brows('sad'); g.beginPath(); g.arc(mx, my + 8, 11, 1.15 * Math.PI, 1.85 * Math.PI); g.stroke(); break;
    case 'cry': eyes('focus'); brows('sad'); g.beginPath(); g.arc(mx, my + 8, 11, 1.15 * Math.PI, 1.85 * Math.PI); g.stroke();
      g.fillStyle = '#4AA3F0'; for (const k of [-1, 1]) { const y = ey + 12 + ((tAbs * 60 + k * 20) % 30); g.beginPath(); g.arc(ex + k * sp * 0.5, y, 4.5, 0, 7); g.fill(); } break;
    case 'shock': eyes('shock'); g.beginPath(); g.ellipse(mx, my, 8, 11, 0, 0, 7); g.lineWidth = 5; g.stroke(); break;
    case 'think': eyes('dot'); brows('up'); g.beginPath(); g.moveTo(mx - 6, my); g.lineTo(mx + 8, my - 3); g.stroke(); break;
    case 'focus': eyes('focus'); g.beginPath(); g.moveTo(mx - 8, my); g.lineTo(mx + 8, my); g.stroke(); break;
    case 'angry': eyes('dot'); brows('angry'); g.beginPath(); g.arc(mx, my + 8, 10, 1.2 * Math.PI, 1.8 * Math.PI); g.stroke(); break;
    case 'dizzy': eyes('dizzy'); g.beginPath(); g.arc(mx, my + 2, 7, 0, 7); g.lineWidth = 4; g.stroke(); break;
    default: eyes('dot'); g.beginPath(); g.moveTo(mx - 8, my); g.lineTo(mx + 8, my); g.stroke();
  }
  g.restore();
}
function drawAccessories(c, hx, hy, r, dir, sh, hip, s) {
  const col = c.color;
  for (const a of c.acc) {
    if (a === 'cap') {
      g.fillStyle = col; g.beginPath(); g.arc(hx, hy - 2, r + 3, Math.PI, 2 * Math.PI); g.closePath(); g.fill();
      g.beginPath(); roundRect(dir > 0 ? hx : hx - r * 1.55, hy - 10, r * 1.55, 14, 7); g.fill();
      g.fillStyle = 'rgba(255,255,255,.35)'; g.beginPath(); g.arc(hx, hy - r - 2, 6, 0, 7); g.fill();
    } else if (a === 'glasses') {
      g.strokeStyle = col; g.lineWidth = 5;
      const ex = dir * r * 0.28, ey = -r * 0.12, sp = r * 0.36;
      for (const k of [-1, 1]) { g.beginPath(); g.arc(hx + ex + k * sp * 0.5, hy + ey, 12, 0, 7); g.stroke(); }
      g.beginPath(); g.moveTo(hx + ex - sp * 0.5 + 12, hy + ey); g.lineTo(hx + ex + sp * 0.5 - 12, hy + ey); g.stroke();
    } else if (a === 'band') {
      g.save(); g.beginPath(); g.arc(hx, hy, r - 2, 0, 7); g.clip();
      g.fillStyle = col; g.fillRect(hx - r, hy - r * 0.72, r * 2, 15); g.restore();
    } else if (a === 'hair') {
      g.fillStyle = PAL.ink; g.beginPath();
      for (let i = 0; i < 5; i++) { const an = Math.PI * (1.15 + i * 0.17); g.moveTo(hx + Math.cos(an) * r, hy + Math.sin(an) * r); g.lineTo(hx + Math.cos(an + 0.08) * (r + 18), hy + Math.sin(an + 0.08) * (r + 18)); g.lineTo(hx + Math.cos(an + 0.17) * r, hy + Math.sin(an + 0.17) * r); }
      g.fill();
    } else if (a === 'bow') {
      g.fillStyle = col; const bx = hx - dir * r * 0.6, by = hy - r * 0.8;
      g.beginPath(); g.moveTo(bx, by); g.lineTo(bx - 20, by - 14); g.lineTo(bx - 20, by + 14); g.closePath(); g.fill();
      g.beginPath(); g.moveTo(bx, by); g.lineTo(bx + 20, by - 14); g.lineTo(bx + 20, by + 14); g.closePath(); g.fill();
    } else if (a === 'tie') {
      const vx = hip[0] - sh[0], vy = hip[1] - sh[1], L = Math.hypot(vx, vy), ux = vx / L, uy = vy / L;
      const p0 = [sh[0] + ux * 6, sh[1] + uy * 6], p1 = [sh[0] + ux * 95 * s, sh[1] + uy * 95 * s];
      g.fillStyle = col; g.beginPath(); g.moveTo(p0[0] - 9, p0[1]); g.lineTo(p0[0] + 9, p0[1]); g.lineTo(p1[0] + 13, p1[1] - 8); g.lineTo(p1[0], p1[1] + 12); g.lineTo(p1[0] - 13, p1[1] - 8); g.closePath(); g.fill();
    } else if (a === 'scarf') {
      g.strokeStyle = col; g.lineWidth = 14; g.lineCap = 'round';
      g.beginPath(); g.moveTo(sh[0] - 16, sh[1] + 4); g.lineTo(sh[0] + 16, sh[1] + 4); g.stroke();
      g.beginPath(); g.moveTo(sh[0] - dir * 10, sh[1] + 6); g.lineTo(sh[0] - dir * 26, sh[1] + 50); g.stroke();
    }
  }
}
function drawStickman(c, st, sc, tt, tAbs, alpha) {
  const s = (st.scale || 1) * (c.scale || 1) * (S.charScale || 1.2);
  const dir = st.dir || 1;
  // pose with blend from previous scene
  let pose = getPose(st.pose, tt + strSeed(c.id) * 0.01);
  if (sc.i > 0 && st.prevPose && st.prevPose !== st.pose && tt < 0.28) pose = blendPose(getPose(st.prevPose, sc.dur), pose, eio(tt / 0.28));
  const x = actorX(sc, c.id, tt);
  // feet -> hip height
  const fF = leg(0, 0, pose.lF, dir, s)[1], fB = leg(0, 0, pose.lB, dir, s)[1];
  const footLow = Math.max(fF[1], fB[1]);
  const breathe = (pose.breathe || 0) * Math.sin(tAbs * 2.4 + strSeed(c.id)) * 3;
  let jx = 0, jy = 0;
  if (pose.jitter) { jx = (hash(Math.floor(tAbs * 30) + strSeed(c.id)) - 0.5) * 2 * pose.jitter; jy = (hash(Math.floor(tAbs * 30) * 1.7) - 0.5) * 2 * pose.jitter; }
  const hip = [x + jx, FLOOR - footLow - (pose.lift || 0) + jy];
  const sh = [hip[0] + Math.sin(rad(pose.lean)) * R.spine * s * dir, hip[1] - Math.cos(rad(pose.lean)) * R.spine * s + breathe];
  const hr = R.head * s;
  const hc = [sh[0] + Math.sin(rad(pose.lean + pose.head * 0.35)) * (R.neck * s + hr) * dir, sh[1] - Math.cos(rad(pose.lean + pose.head * 0.35)) * (R.neck * s + hr)];
  const lw = R.lw * s;

  g.save(); g.globalAlpha = alpha;
  // shadow
  const shW = 70 * s * (1 - clamp((pose.lift || 0) / 160) * 0.5);
  g.fillStyle = 'rgba(22,24,29,.10)'; g.beginPath(); g.ellipse(hip[0], FLOOR + 6, shW, 12, 0, 0, 7); g.fill();
  if (pose.rot) { g.translate(hip[0], FLOOR - 4); g.rotate(-dir * rad(pose.rot)); g.translate(-hip[0], -(FLOOR - 4)); }

  if (st.pose === 'sit') {
    const bw = 124 * s, top = hip[1] + lw * 0.7, bx = hip[0] - dir * 6 * s;
    g.fillStyle = '#D9B27C'; g.strokeStyle = PAL.ink; g.lineWidth = 5;
    roundRect(bx - bw / 2, top, bw, FLOOR + 10 - top, 10); g.fill(); g.stroke();
    g.fillStyle = 'rgba(150,105,50,.35)'; g.fillRect(bx - 11 * s, top + 3, 22 * s, FLOOR + 7 - top - 3);
  }
  const ink = PAL.ink, back = '#3A3E47';
  const [kB, ftB] = leg(hip[0], hip[1], pose.lB, dir, s);
  const [eB, hB] = limb(sh[0], sh[1], pose.aB, dir, s);
  stroke([hip, kB, ftB], lw, back);
  stroke([sh, eB, hB], lw, back);
  stroke([hip, sh], lw * 1.05, ink);
  const [kF, ftF] = leg(hip[0], hip[1], pose.lF, dir, s);
  stroke([hip, kF, ftF], lw, ink);
  // head
  g.fillStyle = PAL.paper; g.strokeStyle = ink; g.lineWidth = lw * 0.82;
  g.beginPath(); g.arc(hc[0], hc[1], hr, 0, 7); g.fill(); g.stroke();
  drawAccessories(c, hc[0], hc[1], hr, dir, sh, hip, s);
  drawFace(hc[0], hc[1], hr, dir, st.face || pose.face, tAbs, strSeed(c.id), pose.head);
  const [eF, hF] = limb(sh[0], sh[1], pose.aF, dir, s);
  stroke([sh, eF, hF], lw, ink);
  if (st.hold) emoji(st.hold, hF[0] + dir * 8, hF[1] - 10, 92 * s, 0);
  g.restore();
  return { hip, head: hc, headStill: [hc[0], hc[1] + (pose.lift || 0)], hr, hand: hF, x, s };
}

// ---------- props ----------
function propDraw(p, sc, tt, settled) {
  const e = p.e || '⭐', size = p.size || 120, n = p.n || 1, t0 = p.t || 0;
  const X = resolveX(p, sc, tt), Y = resolveY(p);
  const loc = settled ? 99 : tt - t0;
  if (loc < 0) return;
  if (p.until !== undefined && !settled && tt > p.until) return;
  const anim = p.anim || 'pop';
  const spread = p.spread ?? size * 0.9;
  for (let i = 0; i < n; i++) {
    const r1 = hash(p.seed * 13 + i), r2 = hash(p.seed * 7 + i * 3);
    const li = loc - i * (p.gap ?? (anim === 'rain' ? 0.13 : 0.2));
    if (li < 0) continue;
    if (anim === 'pop') {
      const k = settled ? 1 : spring(li, 2.2, 7);
      const cols = Math.ceil(Math.sqrt(n));
      const ox = n > 1 ? ((i % cols) - (cols - 1) / 2) * spread : 0, oy = n > 1 ? -Math.floor(i / cols) * spread * 0.8 : 0;
      emoji(e, X + ox, Y + oy, size, 0, 1, k);
    } else if (anim === 'pulse') {
      emoji(e, X, Y, size, 0, 1, settled ? 1 : spring(li) * (1 + 0.08 * Math.sin(li * 8)));
    } else if (anim === 'drop' || anim === 'rain') {
      // pile: bottom row first
      const perRow = p.perRow || 4;
      const row = Math.floor(i / perRow), col = i % perRow, inRow = Math.min(perRow, n - row * perRow);
      const tx = X + (col - (inRow - 1) / 2) * size * 0.86 + (r1 - 0.5) * 10 + row * size * 0.12;
      const ty = (p.place === 'floor' || !p.place ? FLOOR - size * 0.42 : Y) - row * size * 0.78;
      const k = settled ? 1 : clamp(li / 0.45);
      const y = lerp(-200, ty, k * k);
      const bounce = !settled && k >= 1 ? Math.max(0, Math.sin((li - 0.45) * 18) * Math.exp(-(li - 0.45) * 8)) * 18 : 0;
      emoji(e, tx, y - bounce, size, (r2 - 0.5) * 0.25);
    } else if (anim === 'float') {
      if (settled) continue;
      const k = clamp(li / 1.3);
      emoji(e, X + (r1 - 0.5) * spread + Math.sin(li * 4 + i) * 20, Y - k * (p.rise ?? 300), size, (r2 - 0.5) * 0.6, 1 - k * k, 0.6 + 0.4 * eo(li / 0.2));
    } else if (anim === 'fly') {
      const fx = (p.from ? p.from[0] : 0.5) * W, fy = (p.from ? p.from[1] : 0.3) * H;
      const k = settled ? 1 : eio(li / (p.dur || 0.7));
      emoji(e, lerp(fx, X, k), lerp(fy, Y, k) - Math.sin(k * Math.PI) * 160, size, 0);
    } else if (anim === 'spin') {
      emoji(e, X, Y, size, settled ? 0 : li * 6, 1, settled ? 1 : spring(li));
    }
  }
}

// notification cards (stack)
function cardsDraw(cd, sc, tt, minTop) {
  const n = cd.n || 1, gap = cd.gap ?? 0.45, t0 = cd.t || 0;
  const X = clamp((cd.x ?? 0.62) * W, 260, W - 300), Y0 = Math.max(cd.y ? cd.y * H : 0, minTop);
  const shown = [];
  for (let i = 0; i < n; i++) { const li = tt - t0 - i * gap; if (li >= 0) shown.push({ i, li }); }
  const w = 470, h = 96;
  shown.forEach(({ i, li }, idx) => {
    const pos = shown.length - 1 - idx; // newest on top
    const k = spring(li, 2.0, 7);
    const y = Y0 + pos * (h + 16) * eo(li / 0.3);
    const x = X + (1 - clamp(k)) * 300;
    g.save(); g.globalAlpha = clamp(li / 0.15) * (pos > 3 ? 0 : 1 - pos * 0.12);
    g.shadowColor = 'rgba(0,0,0,.15)'; g.shadowBlur = 20; g.shadowOffsetY = 6;
    g.fillStyle = PAL.paper; roundRect(x - w / 2, y, w, h, 26); g.fill();
    g.shadowColor = 'transparent';
    g.strokeStyle = cd.color || PAL.green; g.lineWidth = 5; roundRect(x - w / 2, y, w, h, 26); g.stroke();
    rtlText(cd.text || cd.card, x, y + h / 2 + 2, 40, PAL.ink, 800);
    g.restore();
  });
}

function stampDraw(sp, sc, tt) {
  const li = tt - (sp.t || 0); if (li < 0) return;
  const X = clamp(resolveX(sp, sc, tt), 280, W - 280), Y = sp.y ? sp.y * H : 1000;
  const k = clamp(li / 0.18);
  const scale = lerp(2.4, 1, eo(k)) * (1 + 0.04 * Math.sin(Math.min(li, 0.6) * 30) * Math.exp(-li * 6));
  const col = sp.color || PAL.red;
  setFont(sp.size || 66, 900);
  const tw = g.measureText(sp.text || sp.stamp).width + 70, th = (sp.size || 66) * 1.55;
  g.save(); g.translate(X, Y); g.rotate(rad(sp.rot ?? -10)); g.scale(scale, scale); g.globalAlpha = clamp(li / 0.08);
  g.fillStyle = 'rgba(255,255,255,.92)'; roundRect(-tw / 2, -th / 2, tw, th, 18); g.fill();
  g.strokeStyle = col; g.lineWidth = 10; roundRect(-tw / 2, -th / 2, tw, th, 18); g.stroke();
  rtlText(sp.text || sp.stamp, 0, 4, sp.size || 66, col, 900);
  g.restore();
}

function bubbleDraw(text, hx, hy, hr, dir, li, color, minTop) {
  if (li < 0) return;
  const k = spring(li, 2.2, 8);
  const { lines, size } = fitLines(text, 440, 46, 800, 3);
  setFont(size, 800);
  const w = Math.max(...lines.map(l => g.measureText(l).width)) + 70, lh = size * 1.3, h = lines.length * lh + 36;
  let bx, by, tip, base;
  const aboveTop = hy - hr - 46 - h;
  if (aboveTop >= minTop) {
    bx = clamp(hx + dir * 50, w / 2 + 30, W - w / 2 - 30); by = aboveTop;
    tip = [hx + dir * 8, hy - hr - 6];
    const bxT = clamp(tip[0], bx - w / 2 + 44, bx + w / 2 - 44);
    base = [[bxT - 20, by + h - 10], [bxT + 20, by + h - 10]];
  } else {
    let side = dir;
    const fits = sd => { const c = hx + sd * (hr + 46 + w / 2); return c - w / 2 >= 24 && c + w / 2 <= W - 24; };
    if (!fits(side) && fits(-side)) side = -side;
    bx = clamp(hx + side * (hr + 46 + w / 2), w / 2 + 24, W - w / 2 - 24);
    by = Math.max(minTop, hy - hr * 0.4 - h / 2);
    const edge = side > 0 ? bx - w / 2 + 10 : bx + w / 2 - 10;
    const cy = clamp(hy - hr * 0.1, by + 28, by + h - 28);
    tip = [hx + side * (hr + 10), hy - hr * 0.05];
    base = [[edge, cy - 17], [edge, cy + 17]];
  }
  g.save(); g.translate(tip[0], tip[1]); g.scale(k, k); g.translate(-tip[0], -tip[1]);
  const body = () => roundRect(bx - w / 2, by, w, h, 34);
  const tail = () => { g.beginPath(); g.moveTo(base[0][0], base[0][1]); g.lineTo(tip[0], tip[1]); g.lineTo(base[1][0], base[1][1]); g.closePath(); };
  g.strokeStyle = PAL.ink; g.lineWidth = 11; g.lineJoin = 'round';
  body(); g.stroke(); tail(); g.stroke();
  g.fillStyle = PAL.paper; body(); g.fill(); tail(); g.fill();
  if (color) { g.fillStyle = color; roundRect(bx + w / 2 - 24, by + 16, 9, h - 32, 4.5); g.fill(); }
  lines.forEach((l, i) => rtlText(l, bx - 4, by + 18 + lh * (i + 0.5), size, PAL.ink, 800));
  g.restore();
}

// ---------- captions ----------
function captionDraw(sc, tt) {
  const top = S.captionY || 330;
  let y = top;
  if (sc.text) {
    const li = tt - textAt(sc);
    if (li >= 0) {
      const { lines, size } = fitLines(sc.text, 920, sc.textSize || 74, 900, 3);
      const k = spring(li, 2.0, 8);
      lines.forEach((l, i) => {
        const yy = y + i * size * 1.28 + size * 0.6;
        g.save(); g.translate(W / 2, yy); g.scale(k, k); g.translate(-W / 2, -yy);
        g.lineWidth = 14; g.strokeStyle = PAL.bg; g.lineJoin = 'round';
        setFont(size, 900); g.direction = 'rtl'; g.textAlign = 'center'; g.textBaseline = 'middle';
        g.strokeText(l, W / 2, yy); g.fillStyle = PAL.ink; g.fillText(l, W / 2, yy);
        g.restore();
      });
      y += lines.length * size * 1.28 + 18;
    }
  }
  if (sc.hl) {
    const li = tt - (sc.hlAt ?? 0.35);
    if (li >= 0) {
      const { lines, size } = fitLines(sc.hl, 900, sc.hlSize || 70, 900, 3);
      const k = spring(li, 2.0, 8);
      const col = sc.hlColor || PAL.accent;
      lines.forEach((l, i) => {
        const yy = y + i * size * 1.34 + size * 0.62;
        setFont(size, 900);
        const tw = g.measureText(l).width + 44;
        g.save(); g.translate(W / 2, yy); g.rotate(rad(-1.2)); g.scale(k, k);
        const grow = eo(li / 0.35);
        g.fillStyle = col; roundRect(-tw / 2, -size * 0.62, tw * grow, size * 1.24, 16); g.fill();
        g.direction = 'rtl'; g.textAlign = 'center'; g.textBaseline = 'middle';
        g.fillStyle = sc.hlInk || PAL.ink; g.fillText(l, 0, 2);
        g.restore();
      });
      y += lines.length * size * 1.34;
    }
  }
  return y;
}
function textAt(sc) { return sc.textAt ?? (sc.i === 0 ? -0.35 : 0.04); }

function badgeDraw() {
  if (S.watermark) { g.save(); g.globalAlpha = 0.55; g.direction = 'ltr'; g.textAlign = 'left'; g.textBaseline = 'middle'; setFont(30, 800); g.fillStyle = PAL.ink; g.fillText(S.watermark, 60, 265); g.restore(); }
  if (!S.badge) return;
  setFont(36, 800);
  const w = g.measureText(S.badge).width + 46;
  g.fillStyle = PAL.ink; roundRect(W - 60 - w, 232, w, 62, 31); g.fill();
  rtlText(S.badge, W - 60 - w / 2, 265, 36, PAL.bg, 800);
}

function endDraw(sc, tt, capBottom) {
  const e = sc.end; if (!e) return;
  const li = tt - (e.t ?? 0.4); if (li < 0) return;
  const k = spring(li, 1.8, 7);
  const y = Math.max(e.y ? e.y * H : 0, capBottom + 110);
  let below = y + 110;
  if (e.sub) {
    const l1 = li - 0.3;
    const { lines, size } = fitLines(e.sub, 860, 50, 800, 3);
    if (l1 >= 0) {
      g.save(); g.globalAlpha = clamp(l1 / 0.3);
      setFont(size, 800);
      const pw = Math.max(...lines.map(l => g.measureText(l).width)) + 70, ph = lines.length * size * 1.3 + 30;
      g.fillStyle = 'rgba(255,255,255,.9)'; roundRect(W / 2 - pw / 2, below - 6, pw, ph, 24); g.fill();
      lines.forEach((l, i) => rtlText(l, W / 2, below + 8 + i * size * 1.3 + size * 0.5 + (1 - eo(l1 / 0.35)) * 20, size, PAL.ink, 800));
      g.restore();
    }
    below += lines.length * size * 1.3 + 30;
  }
  if (e.cta) {
    const label = e.cta;
    setFont(80, 900);
    const w = g.measureText(label).width + 200, h = 150;
    const pulse = 1 + 0.035 * Math.sin(li * 6);
    g.save(); g.translate(W / 2, y); g.scale(k * pulse, k * pulse);
    g.shadowColor = 'rgba(0,0,0,.18)'; g.shadowBlur = 30; g.shadowOffsetY = 10;
    g.fillStyle = PAL.ink; roundRect(-w / 2, -h / 2, w, h, h / 2); g.fill();
    g.shadowColor = 'transparent';
    g.strokeStyle = PAL.accent; g.lineWidth = 8; roundRect(-w / 2, -h / 2, w, h, h / 2); g.stroke();
    emoji('💬', w / 2 - 70, 2, 64);
    g.direction = 'ltr'; g.textAlign = 'center'; g.textBaseline = 'middle'; setFont(80, 900);
    g.fillStyle = PAL.accent; g.fillText(label, -24, 6);
    g.restore();
  }
  if (e.handle) {
    const l2 = tt - (e.t ?? 0.4) - 0.6;
    if (l2 >= 0) {
      g.save(); g.globalAlpha = clamp(l2 / 0.3);
      g.direction = 'ltr'; g.textAlign = 'center'; g.textBaseline = 'middle'; setFont(56, 800);
      g.fillStyle = PAL.muted; g.fillText(e.handle, W / 2, below + 30);
      g.restore();
    }
  }
}

// ---------- camera ----------
function camFor(sc, tt) {
  if (sc.shot) return shotCam(sc, tt);
  if (sc.cam) return { x: (sc.cam.x ?? 0.5) * W, y: sc.cam.y ?? H / 2, z: sc.cam.z ?? 1 };
  if (sc.focus && sc.state[sc.focus]) {
    const st = sc.state[sc.focus], z = sc.zoom || 1.16;
    const ax = (st.move ? st.move[1] : st.x) * W;
    const frac = 0.5 - (st.dir || 1) * 0.14;   // actor sits off-centre, facing into the free side
    return { x: ax - (frac - 0.5) * W / z, y: 1000, z };
  }
  return { x: W / 2, y: H / 2, z: sc.zoom || 1 };
}
const SMOOTH = () => (S.camera ?? (S.style === 'toon' ? 'smooth' : 'cuts')) === 'smooth';   // toon: one continuous camera by default
function camera(sc, tt) {
  const smooth = SMOOTH();
  if ((sc.shot || sc.hardCut) && !smooth) { const c = camFor(sc, tt); return { x: c.x, y: c.y, z: c.z * (1 + 0.018 * eo(tt / sc.dur)) }; }
  const prev = sc.i > 0 ? camFor(S.scenes[sc.i - 1]) : camFor(sc, 0);
  const cur = camFor(sc, tt);
  const md = sc.camMove ?? (smooth ? 0.75 : 0.45);
  const k = eio(tt / md);
  let x = lerp(prev.x, cur.x, k), y = lerp(prev.y, cur.y, k), z = lerp(prev.z, cur.z, k);
  if (smooth) {                                   // one continuous camera: slow breathing drift, no cuts
    const T = sc.t0 + tt;
    x += Math.sin(T * 0.8) * 6 + Math.sin(T * 2.3) * 2; y += Math.sin(T * 0.95 + 1.3) * 5;
    z *= 1 + 0.018 * Math.sin(T * 0.45);
  } else z *= 1 + 0.012 * eo(tt / sc.dur);
  return { x, y, z };
}

// motion blur: average a few sub-frames inside the shutter (looks like a real camera)
let ACC = null;
window.renderFrame = function (t, n = 1, shutter = 0.5, fps = 30) {
  if (n <= 1) { window.drawFrame(t); return cv; }
  if (!ACC) { ACC = document.createElement('canvas'); ACC.width = W; ACC.height = H; }
  const a = ACC.getContext('2d');
  a.globalAlpha = 1; a.clearRect(0, 0, W, H);
  for (let k = 0; k < n; k++) {
    window.drawFrame(t + (k / (n - 1) - 0.5) * shutter / fps);
    a.globalAlpha = 1 / (k + 1); a.drawImage(cv, 0, 0);
  }
  return ACC;
};

// ---------- frame ----------
window.drawFrame = function (t) {
  t = clamp(t, 0, S.total - 1e-4);
  const sc = sceneAt(t), tt = t - sc.t0;
  // background
  g.setTransform(1, 0, 0, 1, 0, 0);
  g.fillStyle = sc.bg || S.bg || PAL.bg; g.fillRect(0, 0, W, H);
  // fx: shake
  let sx = 0, sy = 0;
  for (const f of sc.fx || []) {
    const li = tt - (f.t || 0);
    if (f.k === 'shake' && li >= 0 && li < (f.d || 0.4)) {
      const a = (f.a || 16) * (1 - li / (f.d || 0.4));
      sx += (hash(Math.floor(t * 60)) - 0.5) * 2 * a; sy += (hash(Math.floor(t * 60) + 9) - 0.5) * 2 * a;
    }
  }
  // world (camera)
  const cam = camera(sc, tt);
  g.save();
  g.translate(W / 2 + sx, H / 2 + sy); g.scale(cam.z, cam.z); g.translate(-cam.x, -cam.y);
  // set (toon) or plain floor line
  if (!(typeof drawSet === 'function' && drawSet(sc, tt))) {
    g.strokeStyle = PAL.ink; g.lineWidth = 6; g.lineCap = 'round';
    g.beginPath(); g.moveTo(-400, FLOOR + 14); g.lineTo(W + 400, FLOOR + 14); g.stroke();
  }
  if (sc.split) {
    g.save(); g.setLineDash([22, 22]); g.strokeStyle = PAL.muted; g.lineWidth = 5;
    g.beginPath(); g.moveTo(W / 2, 760); g.lineTo(W / 2, FLOOR - 10); g.stroke(); g.restore();
  }
  // kept props (settled) then actors then own props in front/behind
  for (const p of sc.keptProps) propDraw(p, sc, tt, true);
  for (const p of sc.ownProps) if (p.behind) propDraw(p, sc, tt, false);
  const pos = {};
  // characters marked "back" (behind a counter) first, then the counter, then everyone else
  const order = Object.entries(S.cast).sort((a, b) => (b[1].back ? 1 : 0) - (a[1].back ? 1 : 0));
  let frontDone = false;
  for (const [id, c] of order) {
    if (!c.back && !frontDone) { frontDone = true; if (typeof drawSetFront === 'function') drawSetFront(sc); }
    const st = sc.state[id];
    if (!st.show) continue;
    const alpha = sc.focus && sc.focus !== id && sc.dim !== false ? 0.3 : 1;
    pos[id] = (S.style === 'toon' ? drawToon : drawStickman)(c, st, sc, tt, t, alpha);
    if (st.label || sc.labels) {
      const c2 = S.cast[id];
      setFont(40, 800); const w = g.measureText(c2.name || id).width + 44;
      g.save(); g.globalAlpha = alpha;
      g.fillStyle = c2.color; roundRect(pos[id].x - w / 2, FLOOR + 36, w, 60, 30); g.fill();
      rtlText(c2.name || id, pos[id].x, FLOOR + 67, 40, '#fff', 800);
      g.restore();
    }
  }
  if (!frontDone && typeof drawSetFront === 'function') drawSetFront(sc);
  for (const p of sc.ownProps) if (!p.behind) propDraw(p, sc, tt, false);
  for (const sp of sc.stamps || []) stampDraw(sp, sc, tt);
  g.restore();

  // overlays: flash / tint
  for (const f of sc.fx || []) {
    const li = tt - (f.t || 0);
    if (f.k === 'flash' && li >= 0 && li < (f.d || 0.3)) { g.fillStyle = f.c || '#fff'; g.globalAlpha = 0.55 * (1 - li / (f.d || 0.3)); g.fillRect(0, 0, W, H); g.globalAlpha = 1; }
    if (f.k === 'tint' && li >= 0) { g.fillStyle = f.c || PAL.red; g.globalAlpha = (f.a || 0.08) * clamp(li / 0.3); g.fillRect(0, 0, W, H); g.globalAlpha = 1; }
  }
  // UI layer (no camera)
  badgeDraw();
  const capBottom = captionDraw(sc, tt);
  if (typeof lineDraw === 'function') lineDraw(sc, tt);
  const toS = (x, y) => [W / 2 + sx + (x - cam.x) * cam.z, H / 2 + sy + (y - cam.y) * cam.z];
  for (const [id] of Object.entries(S.cast)) {
    const st = sc.state[id];
    if (!(st.show && st.say && pos[id])) continue;
    const [hx, hy] = toS(pos[id].headStill[0], pos[id].headStill[1]);
    const jumpy = ['happy', 'cheer', 'dance', 'run'].includes(st.pose) ? 70 * cam.z * (pos[id].s || 1) : 0;
    bubbleDraw(st.say, hx, hy - jumpy, pos[id].hr * cam.z, st.dir || 1, tt - (st.sayAt ?? 0.25), S.cast[id].color, capBottom + 18);
  }
  for (const cd of sc.cards || []) cardsDraw(cd, sc, tt, capBottom + 24);
  if (sc.phone && typeof phoneDraw === 'function') phoneDraw(sc, tt);
  endDraw(sc, tt, capBottom);
  // scene transition: quick white wipe flash at cuts
  if (sc.i > 0 && tt < 0.08 && sc.cut !== false && !sc.shot && !SMOOTH()) { g.fillStyle = '#fff'; g.globalAlpha = 0.35 * (1 - tt / 0.08); g.fillRect(0, 0, W, H); g.globalAlpha = 1; }
};

// ---------- audio events (single source of timing truth) ----------
function buildEvents(st) {
  const ev = [];
  const add = (t, s, v = 1) => ev.push({ t: +t.toFixed(3), s, v });
  for (const sc of st.scenes) {
    const T = sc.t0;
    if (sc.i > 0 && sc.cut !== false && !sc.shot && !SMOOTH()) add(T, 'whoosh', 0.55);
    if (sc.i > 0 && SMOOTH()) {                    // fast camera travel gets a swish
      const a = camFor(st.scenes[sc.i - 1]), b = camFor(sc, 0.75);
      if (Math.abs(a.x - b.x) > 0.45 * W) add(T + 0.12, 'swish', 0.6);
    }
    if (sc.line && typeof lineTimes === 'function') lineTimes(sc).forEach(tc => add(T + tc, 'blip', 0.42));
    if (sc.text) add(T + Math.max(0, textAt(sc)), 'pop', 0.5);
    if (sc.phone) {
      const prevPh = sc.i > 0 && st.scenes[sc.i - 1].phone;
      if (!prevPh) add(T + (sc.phone.t ?? 0.2), 'swish', 0.5);
      (sc.phone.items || []).forEach((it, k) => add(T + (it.t ?? (sc.phone.t ?? 0.2) + 0.35 + k * 0.45), it.sfx || 'notif', 0.55));
    }
    if (sc.hl) add(T + (sc.hlAt ?? 0.35), 'pop2', 0.7);
    for (const p of sc.ownProps) {
      const n = p.n || 1, anim = p.anim || 'pop', gap = p.gap ?? (anim === 'rain' ? 0.13 : 0.2);
      for (let i = 0; i < n; i++) {
        const t = T + (p.t || 0) + i * gap;
        if (anim === 'drop' || anim === 'rain') add(t + 0.45, 'thud', i % 2 ? 0.55 : 0.7);
        else if (anim === 'float') { if (i === 0) add(t, 'riser', 0.5); }
        else if (anim === 'fly') add(t, 'swish', 0.6);
        else if (i < 6) add(t, 'pop', 0.45);
      }
      if (p.sfx) add(T + (p.t || 0), p.sfx, 0.9);
    }
    for (const cd of sc.cards || []) for (let i = 0; i < (cd.n || 1); i++) add(T + (cd.t || 0) + i * (cd.gap ?? 0.45), cd.sfx || 'notif', 0.7);
    for (const sp of sc.stamps || []) { add(T + (sp.t || 0), 'stamp', 0.8); }
    for (const [id, s] of Object.entries(sc.state)) if (s.show && s.say) add(T + (s.sayAt ?? 0.25), 'blip', 0.5);
    for (const f of sc.fx || []) if (f.k === 'flash' && f.sfx !== false) add(T + (f.t || 0), f.c === PAL.red || f.c === '#E5484D' ? 'fail' : 'ding', 0.8);
    if (sc.end) add(T + (sc.end.t ?? 0.4), 'ding', 0.8);
    for (const x of sc.sfx || []) add(T + (x.t || 0), x.s, x.v ?? 1);
  }
  ev.sort((a, b) => a.t - b.t);
  return ev;
}
window.getMood = () => (S.scenes.map(sc => ({ t0: sc.t0, t1: sc.t1, mood: sc.mood || null })));
