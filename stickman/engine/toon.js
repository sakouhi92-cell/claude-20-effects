'use strict';
// "toon" style: big-head cartoon characters with outfits, drawn sets, camera shots and
// centred word-chunk subtitles. Enabled with "style": "toon" in the story.
// Uses the helpers from stickman.js (same global scope).

const TN = { head: 92, torsoH: 150, wT: 80, wB: 100, au: 70, al: 64, lu: 78, ll: 76, lw: 12, ol: 7, shoe: 10 };
const SKIN = '#FFFFFF';

function shade(hex, k) {
  const n = parseInt(hex.slice(1), 16);
  const f = v => Math.round(clamp(k < 0 ? v * (1 + k) : v + (255 - v) * k, 0, 255));
  return `rgb(${f(n >> 16)},${f((n >> 8) & 255)},${f(n & 255)})`;
}
function limb2(ox, oy, a, dir, l1, l2) {
  const e = [ox + Math.sin(rad(a[0])) * l1 * dir, oy + Math.cos(rad(a[0])) * l1];
  const h = [e[0] + Math.sin(rad(a[0] + a[1])) * l2 * dir, e[1] + Math.cos(rad(a[0] + a[1])) * l2];
  return [e, h];
}
const TFIX = {
  wave: t => ({ aF: [96, 72 + 28 * Math.sin(t * 10)] }),
  happy: t => ({ aF: [122 + 10 * Math.sin(t * 13), 28], aB: [-122 - 10 * Math.sin(t * 13), -28] }),
  cheer: t => ({ aF: [118, 40 + 8 * Math.sin(t * 11)] }),
  pointUp: t => ({ aF: [118 + 3 * Math.sin(t * 3), 18] }),
  shock: t => ({ aF: [108, 48], aB: [-108, -48] }),
  dance: t => { const p = Math.sin(t * 8); return { aF: [105 + 25 * p, 45], aB: [-105 + 25 * p, -45] }; },
};
function toonGetPose(name, t) { const p = getPose(name, t), f = TFIX[name]; return f ? Object.assign({}, p, f(t)) : p; }
function toonScale(c, st) { return (st.scale || 1) * (c.scale || 1) * (S.charScale || 1.15); }
function toonHeadY(c, st) {
  const s = toonScale(c, st);
  return FLOOR - s * (TN.lu + TN.ll + TN.shoe * 0.6 + TN.torsoH + TN.head * 0.78);
}

// ---------- subtitles (centre, word chunks) ----------
function lineChunks(ln) {
  if (ln.text.includes('|')) return ln.text.split('|').map(x => x.trim()).filter(Boolean);
  const w = ln.text.split(/\s+/), n = ln.chunk || 3, out = [];
  for (let i = 0; i < w.length; i += n) out.push(w.slice(i, i + n).join(' '));
  // avoid a lonely last word
  if (out.length > 1 && out[out.length - 1].split(' ').length === 1) { const last = out.pop(); out[out.length - 1] += ' ' + last; }
  return out;
}
function lineSpan(sc) {
  const ln = sc.line, t0 = ln.t ?? 0.12, t1 = ln.end ?? Math.max(t0 + 0.4, sc.dur - 0.15);
  const ch = lineChunks(ln);
  return { t0, t1, ch, per: (t1 - t0) / ch.length };
}
function lineTimes(sc) { const { t0, ch, per } = lineSpan(sc); return ch.map((_, i) => t0 + i * per); }
function isTalking(sc, id, tt) {
  if (!sc.line || sc.line.by !== id) return 0;
  const { t0, t1, per } = lineSpan(sc);
  if (tt < t0 || tt > t1) return 0;
  const inChunk = ((tt - t0) % per) / per;
  if (inChunk > 0.85) return 0.1;                       // tiny pause between chunks
  return 0.35 + 0.65 * Math.abs(Math.sin((tt - t0) * 15 + strSeed(id)));
}
function lineDraw(sc, tt) {
  if (!sc.line) return;
  const ln = sc.line, { t0, t1, ch, per } = lineSpan(sc);
  if (tt < t0) return;
  const idx = Math.min(ch.length - 1, Math.floor((tt - t0) / per));
  if (tt > t1 + 0.35 && !ln.hold) return;
  const li = tt - t0 - idx * per;
  const k = spring(li, 2.4, 9);
  const hl = new Set(ln.hl || []);
  const { lines, size } = fitLines(ch[idx], 940, ln.size || 100, 900, 2);
  const y0 = (ln.y ?? S.lineY ?? 0.62) * H;
  lines.forEach((l, i) => {
    const y = y0 + (i - (lines.length - 1) / 2) * size * 1.22;
    setFont(size, 900);
    const words = l.split(' '), sp = size * 0.28;
    const ws = words.map(w => g.measureText(w).width);
    const total = ws.reduce((a, b) => a + b, 0) + sp * (words.length - 1);
    g.save(); g.translate(W / 2, y); g.scale(k, k); g.translate(-W / 2, -y);
    let x = W / 2 + total / 2;                            // right edge: Arabic reads right -> left
    g.direction = 'rtl'; g.textAlign = 'right'; g.textBaseline = 'middle'; g.lineJoin = 'round';
    words.forEach((w, j) => {
      g.lineWidth = size * 0.2; g.strokeStyle = PAL.ink; g.strokeText(w, x, y);
      g.fillStyle = hl.has(w) ? (ln.hlColor || PAL.accent) : '#FFFFFF'; g.fillText(w, x, y);
      x -= ws[j] + sp;
    });
    g.restore();
  });
}

// ---------- face ----------
const FACES = {
  neutral: ['open', 'flat', 'line'], smile: ['open', 'up', 'smile'], grin: ['happy', 'up', 'grin'],
  laugh: ['happy', 'up', 'laugh'], sad: ['down', 'sad', 'frown'], cry: ['closed', 'sad', 'wail'],
  shock: ['wide', 'high', 'O'], think: ['side', 'one', 'side'], focus: ['half', 'flat', 'line'],
  angry: ['open', 'angry', 'shout'], dizzy: ['x', 'flat', 'wavy'], smug: ['half', 'one', 'smirk'],
  worried: ['open', 'sad', 'wobble'],
};
function toonFace(hc, r, dir, face, talk, tAbs, seed, tilt) {
  const [eyes, brows, mouth0] = FACES[face] || FACES.neutral;
  const mouth = talk > 0 && !['O', 'shout', 'laugh', 'wail'].includes(mouth0) ? 'talk' : mouth0;
  g.save(); g.translate(hc[0], hc[1]); g.rotate(rad(tilt) * dir * 0.35);
  const cx = dir * r * 0.13, ey = -r * 0.04, ex = r * 0.29, ol = r * 0.06;
  const blink = ((tAbs + hash(seed) * 3) % 3.6) < 0.12 && !['wide', 'x', 'closed', 'happy'].includes(eyes);
  g.lineCap = 'round'; g.lineJoin = 'round'; g.strokeStyle = PAL.ink; g.fillStyle = PAL.ink;
  for (const k of [-1, 1]) {
    const x = cx + k * ex, y = ey;
    g.lineWidth = ol;
    if (blink || eyes === 'closed') { g.beginPath(); g.moveTo(x - r * .15, y + r * .02); g.quadraticCurveTo(x, y + r * .1, x + r * .15, y + r * .02); g.stroke(); continue; }
    if (eyes === 'happy') { g.beginPath(); g.moveTo(x - r * .15, y + r * .06); g.quadraticCurveTo(x, y - r * .14, x + r * .15, y + r * .06); g.stroke(); continue; }
    if (eyes === 'x') { g.beginPath(); g.moveTo(x - r * .11, y - r * .11); g.lineTo(x + r * .11, y + r * .11); g.moveTo(x + r * .11, y - r * .11); g.lineTo(x - r * .11, y + r * .11); g.stroke(); continue; }
    const ry = eyes === 'wide' ? r * .27 : eyes === 'half' ? r * .13 : r * .23, rx = eyes === 'wide' ? r * .21 : r * .19;
    g.fillStyle = '#fff'; g.beginPath(); g.ellipse(x, y, rx, ry, 0, 0, 7); g.fill(); g.stroke();
    let px = dir * r * .06, py = r * .02, pr = eyes === 'wide' ? r * .065 : r * .09;
    if (eyes === 'down') py = r * .08; if (eyes === 'side') { px = dir * r * .08; py = -r * .07; }
    g.fillStyle = PAL.ink; g.beginPath(); g.arc(x + px, y + py, pr, 0, 7); g.fill();
    g.fillStyle = '#fff'; g.beginPath(); g.arc(x + px - pr * .35, y + py - pr * .4, pr * .32, 0, 7); g.fill();
    if (eyes === 'half') { g.fillStyle = SKIN; g.fillRect(x - rx - 2, y - ry - 6, rx * 2 + 4, ry * .9); g.beginPath(); g.moveTo(x - rx, y - ry * .1); g.lineTo(x + rx, y - ry * .1); g.stroke(); }
  }
  // brows
  g.lineWidth = r * .075;
  for (const k of [-1, 1]) {
    const x = cx + k * ex, y = ey - r * .34 - (eyes === 'wide' ? r * .06 : 0);
    let a = 0, dy = 0;
    if (brows === 'up') dy = -r * .04;
    if (brows === 'high') dy = -r * .09;
    if (brows === 'sad') a = k * 0.35;
    if (brows === 'angry') a = -k * 0.4;
    if (brows === 'one' && k === dir) dy = -r * .1;
    g.save(); g.translate(x, y + dy); g.rotate(a);
    g.beginPath(); g.moveTo(-r * .14, 0); g.lineTo(r * .14, 0); g.stroke(); g.restore();
  }
  // mouth
  const mx = cx * 0.7, my = r * 0.43;
  const openMouth = (w, h, tongue = true) => {
    g.beginPath(); g.ellipse(mx, my, w, h, 0, 0, 7);
    g.fillStyle = '#4A1414'; g.fill();
    if (tongue && h > r * .06) { g.save(); g.clip(); g.fillStyle = '#F2777A'; g.beginPath(); g.ellipse(mx, my + h * .75, w * .7, h * .55, 0, 0, 7); g.fill(); g.restore(); }
    g.lineWidth = r * .055; g.strokeStyle = PAL.ink; g.beginPath(); g.ellipse(mx, my, w, h, 0, 0, 7); g.stroke();
  };
  g.lineWidth = r * .06;
  switch (mouth) {
    case 'line': g.beginPath(); g.moveTo(mx - r * .14, my); g.lineTo(mx + r * .14, my); g.stroke(); break;
    case 'smile': g.beginPath(); g.arc(mx, my - r * .12, r * .2, .2 * Math.PI, .8 * Math.PI); g.stroke(); break;
    case 'smirk': g.beginPath(); g.moveTo(mx - r * .14, my + r * .02); g.quadraticCurveTo(mx + r * .05, my + r * .06, mx + dir * r * .18, my - r * .06); g.stroke(); break;
    case 'frown': g.beginPath(); g.arc(mx, my + r * .16, r * .17, 1.2 * Math.PI, 1.8 * Math.PI); g.stroke(); break;
    case 'side': g.beginPath(); g.moveTo(mx - r * .08, my + r * .02); g.lineTo(mx + dir * r * .14, my - r * .03); g.stroke(); break;
    case 'wobble': g.beginPath(); g.moveTo(mx - r * .16, my); for (let i = 1; i <= 4; i++) g.lineTo(mx - r * .16 + i * r * .08, my + (i % 2 ? -1 : 1) * r * .03); g.stroke(); break;
    case 'wavy': g.beginPath(); g.moveTo(mx - r * .16, my); g.bezierCurveTo(mx - r * .05, my - r * .08, mx + r * .05, my + r * .08, mx + r * .16, my); g.stroke(); break;
    case 'grin': g.beginPath(); g.moveTo(mx - r * .22, my - r * .06); g.quadraticCurveTo(mx, my + r * .28, mx + r * .22, my - r * .06); g.closePath();
      g.fillStyle = '#4A1414'; g.fill(); g.save(); g.clip(); g.fillStyle = '#fff'; g.fillRect(mx - r * .25, my - r * .1, r * .5, r * .09); g.restore(); g.stroke(); break;
    case 'laugh': openMouth(r * .2, r * (.15 + .03 * Math.sin(tAbs * 30))); break;
    case 'O': openMouth(r * .1, r * .15, false); break;
    case 'shout': openMouth(r * .2, r * .17); break;
    case 'wail': openMouth(r * .17, r * (.11 + .02 * Math.sin(tAbs * 25))); break;
    case 'talk': openMouth(r * (.1 + .06 * talk), r * (.03 + .12 * talk)); break;
  }
  if (face === 'smile' || face === 'grin' || face === 'laugh') {
    g.fillStyle = 'rgba(255,120,130,.28)';
    for (const k of [-1, 1]) { g.beginPath(); g.ellipse(cx + k * r * .42, r * .22, r * .11, r * .06, 0, 0, 7); g.fill(); }
  }
  if (face === 'cry') { g.fillStyle = '#4AA3F0'; for (const k of [-1, 1]) { const y = ey + r * .15 + ((tAbs * 90 + k * 30) % (r * .5)); g.beginPath(); g.arc(cx + k * ex, y, r * .05, 0, 7); g.fill(); } }
  g.restore();
}

// ---------- head accessories ----------
function toonHead(c, hc, r, dir, lw) {
  const col = c.color;
  for (const a of c.acc || []) {
    if (a === 'hair') {
      g.fillStyle = PAL.ink; g.beginPath();
      const pts = [[-.55, -.8], [-.35, -1.18], [-.15, -.92], [.05, -1.25], [.22, -.93], [.45, -1.12], [.58, -.78]];
      g.moveTo(hc[0] - r * .7, hc[1] - r * .62);
      for (const [x, y] of pts) g.lineTo(hc[0] + x * r, hc[1] + y * r);
      g.lineTo(hc[0] + r * .7, hc[1] - r * .62); g.quadraticCurveTo(hc[0], hc[1] - r * 1.05, hc[0] - r * .7, hc[1] - r * .62); g.fill();
    } else if (a === 'bun') {
      g.fillStyle = PAL.ink; g.beginPath(); g.arc(hc[0] - dir * r * .15, hc[1] - r * 1.05, r * .3, 0, 7); g.fill();
      g.beginPath(); g.arc(hc[0], hc[1], r * 1.04, Math.PI * 1.02, Math.PI * 1.98); g.quadraticCurveTo(hc[0] + r * .3, hc[1] - r * .45, hc[0] - r * .1, hc[1] - r * .62); g.quadraticCurveTo(hc[0] - r * .6, hc[1] - r * .5, hc[0] - r * 1.04, hc[1] - r * .02); g.fill();
    } else if (a === 'curly') {
      g.fillStyle = PAL.ink;
      for (let i = 0; i < 9; i++) { const an = Math.PI * (1.05 + i * 0.112); g.beginPath(); g.arc(hc[0] + Math.cos(an) * r * .95, hc[1] + Math.sin(an) * r * .95, r * .2, 0, 7); g.fill(); }
    } else if (a === 'cap') {
      g.fillStyle = col; g.strokeStyle = PAL.ink; g.lineWidth = lw;
      g.beginPath(); g.arc(hc[0], hc[1] + r * .02, r * 1.03, Math.PI * 1.06, Math.PI * 1.94); g.closePath(); g.fill(); g.stroke();
      g.beginPath(); roundRect(dir > 0 ? hc[0] + r * .1 : hc[0] - r * 1.28, hc[1] - r * .4, r * 1.18, r * .2, r * .1); g.fill(); g.stroke();
      g.fillStyle = shade(col, -0.25); g.beginPath(); g.arc(hc[0], hc[1] - r * 1.02, r * .1, 0, 7); g.fill();
    } else if (a === 'beanie') {
      g.fillStyle = col; g.strokeStyle = PAL.ink; g.lineWidth = lw;
      g.beginPath(); g.arc(hc[0], hc[1] - r * .05, r * 1.04, Math.PI * 1.08, Math.PI * 1.92); g.closePath(); g.fill(); g.stroke();
      g.beginPath(); roundRect(hc[0] - r * 1.02, hc[1] - r * .5, r * 2.04, r * .24, r * .1); g.fill(); g.stroke();
      g.beginPath(); g.arc(hc[0], hc[1] - r * 1.12, r * .14, 0, 7); g.fill(); g.stroke();
    } else if (a === 'glasses') {
      const cx = dir * r * .13, ex = r * .29, ey = -r * .04;
      g.strokeStyle = shade(col, -0.2); g.lineWidth = r * .07;
      for (const k of [-1, 1]) { g.beginPath(); g.arc(hc[0] + cx + k * ex, hc[1] + ey, r * .27, 0, 7); g.stroke(); }
      g.beginPath(); g.moveTo(hc[0] + cx - ex + r * .27, hc[1] + ey); g.lineTo(hc[0] + cx + ex - r * .27, hc[1] + ey); g.stroke();
    } else if (a === 'mustache') {
      g.fillStyle = PAL.ink; const mx = hc[0] + dir * r * .09, my = hc[1] + r * .3;
      g.beginPath(); g.ellipse(mx - r * .1, my, r * .12, r * .05, -.2, 0, 7); g.ellipse(mx + r * .1, my, r * .12, r * .05, .2, 0, 7); g.fill();
    }
  }
}

// ---------- torso + outfit ----------
function toonTorso(c, hip, up, side, s) {
  const h = TN.torsoH * s, wt = TN.wT * s, wb = TN.wB * s, r = 28 * s, col = c.color;
  g.save(); g.translate(hip[0], hip[1]); g.rotate(Math.atan2(side[1], side[0]));
  const path = () => {
    g.beginPath(); g.moveTo(-wb / 2, 4 * s); g.lineTo(-wt / 2, -h + r); g.quadraticCurveTo(-wt / 2, -h, -wt / 2 + r, -h);
    g.lineTo(wt / 2 - r, -h); g.quadraticCurveTo(wt / 2, -h, wt / 2, -h + r); g.lineTo(wb / 2, 4 * s);
    g.quadraticCurveTo(wb / 2, 14 * s, wb / 2 - 12 * s, 14 * s); g.lineTo(-wb / 2 + 12 * s, 14 * s); g.quadraticCurveTo(-wb / 2, 14 * s, -wb / 2, 4 * s); g.closePath();
  };
  path(); g.fillStyle = col; g.fill();
  g.save(); path(); g.clip();
  const dark = shade(col, -0.22);
  switch (c.outfit) {
    case 'hoodie':
      g.fillStyle = dark; g.beginPath(); g.ellipse(0, -h, wt * .55, h * .17, 0, 0, 7); g.fill();
      g.beginPath(); roundRect(-wb * .3, -h * .38, wb * .6, h * .3, 12 * s); g.fill();
      g.strokeStyle = '#fff'; g.lineWidth = 4 * s; g.lineCap = 'round';
      for (const k of [-1, 1]) { g.beginPath(); g.moveTo(k * 10 * s, -h * .88); g.lineTo(k * 12 * s, -h * .6); g.stroke(); }
      break;
    case 'shirt':
      g.fillStyle = '#fff'; g.strokeStyle = PAL.ink; g.lineWidth = 4 * s;
      for (const k of [-1, 1]) { g.beginPath(); g.moveTo(0, -h * .72); g.lineTo(k * wt * .42, -h - 2); g.lineTo(k * wt * .1, -h - 2); g.closePath(); g.fill(); g.stroke(); }
      g.fillStyle = dark; for (let i = 0; i < 3; i++) { g.beginPath(); g.arc(0, -h * .58 + i * h * .2, 4 * s, 0, 7); g.fill(); }
      break;
    case 'tee':
      g.fillStyle = dark; g.beginPath(); g.ellipse(0, -h, wt * .3, h * .1, 0, 0, 7); g.fill();
      break;
    case 'suit':
      g.fillStyle = '#fff'; g.beginPath(); g.moveTo(-wt * .22, -h - 2); g.lineTo(wt * .22, -h - 2); g.lineTo(0, -h * .45); g.closePath(); g.fill();
      g.fillStyle = c.tie || PAL.red; g.beginPath(); g.moveTo(-6 * s, -h * .92); g.lineTo(6 * s, -h * .92); g.lineTo(9 * s, -h * .55); g.lineTo(0, -h * .46); g.lineTo(-9 * s, -h * .55); g.closePath(); g.fill();
      break;
    case 'apron':
      g.fillStyle = '#fff'; g.beginPath(); roundRect(-wb * .32, -h * .7, wb * .64, h * .8, 10 * s); g.fill();
      g.strokeStyle = PAL.ink; g.lineWidth = 4 * s; g.stroke();
      break;
  }
  g.restore();
  path(); g.lineWidth = TN.ol * s; g.strokeStyle = PAL.ink; g.lineJoin = 'round'; g.stroke();
  g.restore();
}

// ---------- character ----------
function drawToon(c, st, sc, tt, tAbs, alpha) {
  const s = toonScale(c, st), dir = st.dir || 1;
  let pose = toonGetPose(st.pose, tt + strSeed(c.id) * 0.01);
  if (sc.i > 0 && st.prevPose && st.prevPose !== st.pose && tt < 0.22) pose = blendPose(toonGetPose(st.prevPose, sc.dur), pose, eio(tt / 0.22));
  const talk = isTalking(sc, c.id, tt);
  {
    const sw = Math.sin((tAbs + strSeed(c.id) * 0.13) * 1.4);
    pose = Object.assign({}, pose, { lean: (pose.lean || 0) + sw * 1.6, head: (pose.head || 0) + Math.sin(tAbs * 1.1 + strSeed(c.id)) * 2 });
    if (talk > 0) {
      const gs = Math.sin(tt * 6.5 + strSeed(c.id));
      pose.head += Math.sin(tt * 9) * 4;
      if (!st.hold && !['phone', 'facepalm', 'think'].includes(st.pose)) pose.aF = [pose.aF[0] + 14 * gs, pose.aF[1] + 10 * gs];
    }
  }
  const x = actorX(sc, c.id, tt);
  const L = k => TN[k] * s;
  const fF = limb2(0, 0, pose.lF, dir, L('lu'), L('ll'))[1], fB = limb2(0, 0, pose.lB, dir, L('lu'), L('ll'))[1];
  const footLow = Math.max(fF[1], fB[1]) + L('shoe') * 0.6;
  const breathe = (pose.breathe || 0) * Math.sin(tAbs * 2.4 + strSeed(c.id)) * 2.5 * s;
  let jx = 0, jy = 0;
  if (pose.jitter) { jx = (hash(Math.floor(tAbs * 30) + strSeed(c.id)) - 0.5) * 2 * pose.jitter; jy = (hash(Math.floor(tAbs * 30) * 1.7) - 0.5) * 2 * pose.jitter; }
  const lift = (pose.lift || 0) * 0.8 * s;
  const hip = [x + jx, FLOOR - footLow - lift + jy];
  const la = rad(pose.lean) * dir, up = [Math.sin(la), -Math.cos(la)], side = [-up[1], up[0]];
  const P = (b, u, v) => [b[0] + up[0] * u + side[0] * v, b[1] + up[1] * u + side[1] * v];
  const sh = P(hip, L('torsoH') + breathe, 0);
  const shF = P(sh, -20 * s, dir * L('wT') * .46), shB = P(sh, -20 * s, -dir * L('wT') * .46);
  const hipF = P(hip, 6 * s, dir * L('wB') * .2), hipB = P(hip, 6 * s, -dir * L('wB') * .2);
  const hr = L('head'), ha = la + rad(pose.head) * dir * 0.25;
  const hc = [sh[0] + Math.sin(ha) * hr * .78, sh[1] - Math.cos(ha) * hr * .78];
  const lw = L('lw'), ink = PAL.ink;

  g.save(); g.globalAlpha = alpha;
  g.fillStyle = 'rgba(22,24,29,.12)'; g.beginPath(); g.ellipse(hip[0], FLOOR + 4, 78 * s * (1 - clamp(lift / 150) * .5), 13 * s, 0, 0, 7); g.fill();
  if (pose.rot) { g.translate(hip[0], FLOOR - 4); g.rotate(-dir * rad(pose.rot)); g.translate(-hip[0], -(FLOOR - 4)); }
  if (st.pose === 'sit') {
    const bw = 130 * s, top = hip[1] + 10 * s, bx = hip[0] - dir * 6 * s;
    g.fillStyle = '#D9B27C'; g.strokeStyle = ink; g.lineWidth = TN.ol * s;
    roundRect(bx - bw / 2, top, bw, FLOOR + 8 - top, 10 * s); g.fill(); g.stroke();
    g.fillStyle = 'rgba(150,105,50,.35)'; g.fillRect(bx - 12 * s, top + 4, 24 * s, FLOOR + 4 - top - 4);
  }
  const hand = p => { g.fillStyle = SKIN; g.strokeStyle = ink; g.lineWidth = 5 * s; g.beginPath(); g.arc(p[0], p[1], 12 * s, 0, 7); g.fill(); g.stroke(); };
  const shoe = p => { g.fillStyle = c.shoes || ink; g.beginPath(); g.ellipse(p[0] + dir * 8 * s, p[1] + 2 * s, 22 * s, 11 * s, 0, 0, 7); g.fill(); };
  const legCol = c.pants || ink;
  const [eB, hB] = limb2(shB[0], shB[1], pose.aB, dir, L('au'), L('al'));
  stroke([shB, eB, hB], lw, ink); hand(hB);
  const [kB, ftB] = limb2(hipB[0], hipB[1], pose.lB, dir, L('lu'), L('ll'));
  const [kF, ftF] = limb2(hipF[0], hipF[1], pose.lF, dir, L('lu'), L('ll'));
  stroke([hipB, kB, ftB], lw * 1.1, legCol); shoe(ftB);
  stroke([hipF, kF, ftF], lw * 1.1, legCol); shoe(ftF);
  toonTorso(c, hip, up, side, s);
  g.fillStyle = SKIN; g.strokeStyle = ink; g.lineWidth = TN.ol * s;
  g.beginPath(); g.arc(hc[0], hc[1], hr, 0, 7); g.fill(); g.stroke();
  toonFace(hc, hr, dir, st.face || (talk && st.talkFace) || pose.face, talk, tAbs, strSeed(c.id), pose.head);
  toonHead(c, hc, hr, dir, TN.ol * s);
  const [eF, hF] = limb2(shF[0], shF[1], pose.aF, dir, L('au'), L('al'));
  stroke([shF, eF, hF], lw, ink); hand(hF);
  if (st.hold) emoji(st.hold, hF[0] + dir * 14 * s, hF[1] - 18 * s, 96 * s, 0);
  if (st.mark) markDraw(st.mark, hc, hr, dir, tt - (st.markAt ?? 0.1));
  g.restore();
  return { hip, head: hc, headStill: [hc[0], hc[1] + lift], hr, hand: hF, x, s };
}

// emotion marks next to the head
function markDraw(m, hc, r, dir, li) {
  if (li < 0) return;
  const k = spring(li, 2.6, 8), bx = hc[0] + dir * r * 0.95, by = hc[1] - r * 0.95;
  g.save(); g.translate(bx, by); g.scale(k, k);
  if (m === 'anger') {
    g.strokeStyle = PAL.red; g.lineWidth = r * .09; g.lineCap = 'round';
    const p = 1 + .08 * Math.sin(li * 14);
    for (const [ax, ay] of [[1, 1], [-1, 1], [1, -1], [-1, -1]]) { g.beginPath(); g.moveTo(ax * r * .08 * p, ay * r * .3 * p); g.quadraticCurveTo(ax * r * .1, ay * r * .1, ax * r * .3 * p, ay * r * .08 * p); g.stroke(); }
  } else if (m === 'sweat') {
    g.fillStyle = '#7CC4F5'; g.strokeStyle = PAL.ink; g.lineWidth = r * .04;
    const y = (li * 40) % (r * .4);
    g.beginPath(); g.moveTo(0, -r * .2 + y); g.quadraticCurveTo(r * .16, r * .08 + y, 0, r * .14 + y); g.quadraticCurveTo(-r * .16, r * .08 + y, 0, -r * .2 + y); g.fill(); g.stroke();
  } else if (m === '!' || m === '?' || m === '!?') {
    setFont(r * 1.1, 900); g.direction = 'ltr'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.lineWidth = r * .14; g.strokeStyle = '#fff'; g.strokeText(m, 0, 0); g.fillStyle = m === '?' ? PAL.ink : PAL.red; g.fillText(m, 0, 0);
  } else if (m === 'sparkle') {
    g.fillStyle = PAL.accent; g.strokeStyle = PAL.ink; g.lineWidth = r * .03;
    for (const [sx2, sy2, sz] of [[0, 0, 1], [-r * .45, r * .35, .6], [r * .35, r * .5, .5]]) {
      const z = r * .22 * sz * (1 + .15 * Math.sin(li * 9 + sx2));
      g.beginPath(); for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4, rr = i % 2 ? z * .35 : z; g.lineTo(sx2 + Math.cos(a) * rr, sy2 + Math.sin(a) * rr); } g.closePath(); g.fill(); g.stroke();
    }
  } else if (m === 'love') {
    emoji('❤️', 0, -li * 30 % 40, r * .55);
  } else if (m === 'idea') {
    emoji('💡', 0, 0, r * .8);
  }
  g.restore();
}

// ---------- sets ----------
function setOpt(sc) { const s0 = sc.set ?? S.set; return typeof s0 === 'string' ? { name: s0 } : s0; }
function drawLamp(x, len) {
  g.strokeStyle = PAL.ink; g.lineWidth = 5; g.beginPath(); g.moveTo(x, -400); g.lineTo(x, len); g.stroke();
  g.fillStyle = 'rgba(255,226,140,.13)'; g.beginPath(); g.moveTo(x - 60, len + 60); g.lineTo(x + 60, len + 60); g.lineTo(x + 360, FLOOR); g.lineTo(x - 360, FLOOR); g.closePath(); g.fill();
  g.fillStyle = '#2B2F38'; g.beginPath(); g.moveTo(x - 30, len); g.lineTo(x + 30, len); g.lineTo(x + 72, len + 64); g.lineTo(x - 72, len + 64); g.closePath(); g.fill();
  g.fillStyle = '#FFE8A3'; g.beginPath(); g.ellipse(x, len + 66, 34, 13, 0, 0, 7); g.fill();
}
function drawBox(x, y, w, h) {
  g.fillStyle = '#D9B27C'; g.strokeStyle = PAL.ink; g.lineWidth = 5; roundRect(x, y, w, h, 6); g.fill(); g.stroke();
  g.fillStyle = 'rgba(150,105,50,.4)'; g.fillRect(x + w / 2 - 8, y + 3, 16, h - 6);
}
function drawShelf(x, y, w, items) {
  g.fillStyle = '#C9A375'; g.strokeStyle = PAL.ink; g.lineWidth = 5; roundRect(x, y, w, 20, 5); g.fill(); g.stroke();
  let cx = x + 18;
  for (const it of items) {
    if (it === 'box') { drawBox(cx, y - 74, 92, 74); cx += 104; }
    else if (it === 'box2') { drawBox(cx, y - 56, 70, 56); cx += 82; }
    else if (it === 'plant') {
      g.fillStyle = '#E07A4F'; g.strokeStyle = PAL.ink; g.lineWidth = 5; g.beginPath(); g.moveTo(cx, y - 52); g.lineTo(cx + 56, y - 52); g.lineTo(cx + 48, y); g.lineTo(cx + 8, y); g.closePath(); g.fill(); g.stroke();
      g.fillStyle = '#3FAF5A'; for (const [dx, dy, rr] of [[28, -86, 26], [10, -72, 20], [46, -72, 20]]) { g.beginPath(); g.arc(cx + dx, y + dy, rr, 0, 7); g.fill(); g.stroke(); }
      cx += 72;
    } else if (it === 'bag') { emoji('🛍️', cx + 40, y - 42, 80); cx += 90; }
    else if (it === 'shoe') { emoji('👟', cx + 44, y - 34, 80); cx += 96; }
    else if (it === 'gap') cx += 60;
  }
}
function drawSet(sc, tt = 0) {
  const o = setOpt(sc); if (!o) return false;
  const pal = {
    shop: ['#F3EFE7', '#E3DCCD', '#D6CDBB'], room: ['#E8F0F3', '#D7E3E8', '#CBB89D'], office: ['#EEF0F4', '#DDE1E8', '#B9C0CC'],
  }[o.name] || ['#F3EFE7', '#E3DCCD', '#D6CDBB'];
  const XR = W * 4;
  g.fillStyle = pal[0]; g.fillRect(-900, -900, XR + 900, FLOOR + 900);
  if (o.name !== 'room') {                                  // bricks
    g.strokeStyle = 'rgba(22,24,29,.07)'; g.lineWidth = 3;
    for (let row = 0, y = 260; y < FLOOR - 30; row++, y += 66) {
      g.beginPath(); g.moveTo(-900, y); g.lineTo(XR, y); g.stroke();
      for (let x = -900 + (row % 2) * 80; x < XR; x += 160) { g.beginPath(); g.moveTo(x, y); g.lineTo(x, y + 66); g.stroke(); }
    }
  }
  if (o.name === 'room') {
    const wx = (o.window ?? 0.66) * W;                      // window
    g.fillStyle = '#BFE3F7'; g.strokeStyle = PAL.ink; g.lineWidth = 7; roundRect(wx - 150, 560, 300, 330, 14); g.fill(); g.stroke();
    g.fillStyle = '#fff'; for (const [cx2, cy2] of [[wx - 60, 660], [wx + 50, 740]]) { g.beginPath(); g.ellipse(cx2, cy2, 50, 20, 0, 0, 7); g.fill(); }
    g.beginPath(); g.moveTo(wx, 560); g.lineTo(wx, 890); g.moveTo(wx - 150, 725); g.lineTo(wx + 150, 725); g.stroke();
    g.fillStyle = '#CFEAF7'; roundRect(150, 640, 170, 130, 8); g.fill();               // picture: hills + sun
    g.save(); roundRect(150, 640, 170, 130, 8); g.clip();
    g.fillStyle = '#FFD23F'; g.beginPath(); g.arc(285, 672, 16, 0, 7); g.fill();
    g.fillStyle = '#7CC98B'; g.beginPath(); g.moveTo(140, 780); g.quadraticCurveTo(200, 690, 260, 780); g.fill();
    g.fillStyle = '#4FAE67'; g.beginPath(); g.moveTo(210, 780); g.quadraticCurveTo(275, 705, 335, 780); g.fill();
    g.restore(); g.strokeStyle = PAL.ink; g.lineWidth = 7; roundRect(150, 640, 170, 130, 8); g.stroke();
  }
  const shops = o.name === 'shop' ? (o.shops || [{ x0: 0, sign: o.sign }]) : [{ x0: 0 }];
  for (const shp of shops) {
    const ox = (shp.x0 || 0) * W;
    for (const lx of shp.lamps ?? o.lamps ?? [0.36, 0.76]) drawLamp(ox + lx * W, o.name === 'room' ? 420 : 470);
    if (o.name !== 'shop') continue;
    if (shp.x0) {                                   // wall pillar between two shops
      g.fillStyle = '#D9D2C3'; g.strokeStyle = PAL.ink; g.lineWidth = 6;
      g.fillRect(ox - 70, -900, 70, FLOOR + 900); g.beginPath(); g.moveTo(ox - 70, -900); g.lineTo(ox - 70, FLOOR); g.moveTo(ox, -900); g.lineTo(ox, FLOOR); g.stroke();
    }
    drawShelf(ox + 40, 930, 330, shp.left || ['box', 'plant', 'box2']);
    drawShelf(ox + W - 380, 930, 340, shp.right || ['shoe', 'box', 'bag']);
    if (shp.sign && (SMOOTH() || !sc.shot || String(sc.shot).startsWith('wide'))) {
      setFont(46, 900); const tw = g.measureText(shp.sign).width + 70;
      const sx3 = shp.signX !== undefined ? shp.signX * W : ox + W / 2, sy3 = shp.signY ?? 690;
      g.save(); if (sc.end) g.globalAlpha = 1 - clamp(tt / 0.4);       // make room for the end card
      g.fillStyle = PAL.ink; roundRect(sx3 - tw / 2, sy3, tw, 86, 18); g.fill();
      rtlText(shp.sign, sx3, sy3 + 45, 46, PAL.accent, 900);
      g.restore();
    }
  }
  if (o.name === 'office') {
    drawShelf(60, 900, 300, ['box2', 'plant']);
  }
  // baseboard + floor
  g.fillStyle = pal[1]; g.fillRect(-900, FLOOR - 28, XR + 900, 28);
  g.strokeStyle = PAL.ink; g.lineWidth = 5; g.beginPath(); g.moveTo(-900, FLOOR - 28); g.lineTo(XR, FLOOR - 28); g.stroke();
  g.fillStyle = pal[2]; g.fillRect(-900, FLOOR, XR + 900, 1200);
  g.beginPath(); g.moveTo(-900, FLOOR); g.lineTo(XR, FLOOR); g.stroke();
  g.strokeStyle = 'rgba(22,24,29,.08)'; g.lineWidth = 4;
  for (let y = FLOOR + 70; y < FLOOR + 700; y += 90) { g.beginPath(); g.moveTo(-900, y); g.lineTo(XR, y); g.stroke(); }
  return true;
}
// things in front of the characters (counter, desk)
function drawSetFront(sc) {
  const o = setOpt(sc); if (!o) return;
  for (const ct of [].concat(o.counter || [])) {
    const cx = (ct.x ?? 0.7) * W, w = ct.w ?? 380, top = FLOOR - (ct.h ?? 300);
    g.fillStyle = '#B98A5A'; g.strokeStyle = PAL.ink; g.lineWidth = 7;
    roundRect(cx - w / 2, top + 26, w, FLOOR - top - 22, 8); g.fill(); g.stroke();
    g.fillStyle = '#D2A472'; roundRect(cx - w / 2 - 22, top, w + 44, 34, 10); g.fill(); g.stroke();
    g.strokeStyle = 'rgba(22,24,29,.18)'; g.lineWidth = 4;
    for (let x = cx - w / 2 + w / 4; x < cx + w / 2 - 10; x += w / 4) { g.beginPath(); g.moveTo(x, top + 50); g.lineTo(x, FLOOR - 16); g.stroke(); }
    if (ct.tag) {
      setFont(44, 900); const tw = g.measureText(ct.tag).width + 50;
      g.fillStyle = '#fff'; g.strokeStyle = PAL.ink; g.lineWidth = 5; roundRect(cx - tw / 2, top + 80, tw, 74, 14); g.fill(); g.stroke();
      rtlText(ct.tag, cx, top + 118, 44, ct.tagColor || PAL.ink, 900);
    }
  }
}

// ---------- camera shots ----------
function shotCam(sc, tt) {
  const [kind, id] = String(sc.shot).split(':');
  if (kind === 'wide' || !id || !sc.state[id]) { const z = sc.zoom || 1.3; return { x: (sc.camX ?? 0.5) * W, y: FLOOR - ((sc.floorAt ?? 0.77) - 0.5) * H / z, z }; }
  if (kind === 'track') {                          // follow a walking character
    const z = sc.zoom || 1.3, st = sc.state[id];
    return { x: actorX(sc, id, tt ?? sc.dur) + (sc.trackDx ?? 0.22) * W * (st.dir || 1), y: FLOOR - 0.27 * H / z, z };
  }
  const st = sc.state[id], c = S.cast[id];
  const ax = (st.move ? st.move[1] : st.x) * W, hy = toonHeadY(c, st);
  const ox = -(sc.offX || 0) * W;                 // offX: put the character left (-) or right (+) of centre
  if (kind === 'close') { const z = sc.zoom || 2.15; return { x: ax + (st.dir || 1) * 30 + ox / z, y: hy + (H / 2 - 0.40 * H) / z, z }; }
  if (kind === 'medium') { const z = sc.zoom || 1.5; return { x: ax + ox / z, y: hy + (H / 2 - 0.36 * H) / z, z }; }
  if (kind === 'two') {
    const ids = Object.keys(sc.state).filter(k => sc.state[k].show);
    const xs = ids.map(k => (sc.state[k].move ? sc.state[k].move[1] : sc.state[k].x) * W);
    const mid = (Math.min(...xs) + Math.max(...xs)) / 2, z = sc.zoom || 1.25;
    return { x: mid, y: hy + (H / 2 - 0.40 * H) / z, z };
  }
  return { x: W / 2, y: H / 2, z: 1 };
}


// ---------- phone screen overlay (screen space) ----------
// sc.phone = { title, sub, x, y, w, h, t, items: [{ text, t, tag: "ok"|"no", side: "me"|"them" }] }
function phoneDraw(sc, tt) {
  const ph = sc.phone, prev = sc.i > 0 && S.scenes[sc.i - 1].phone, next = S.scenes[sc.i + 1] && S.scenes[sc.i + 1].phone;
  const t0 = ph.t ?? 0.2, li = tt - (prev ? -1 : t0);
  if (li < 0) return;
  const pw = ph.w || 470, phh = ph.h || 700;
  const cx = (ph.x ?? 0.72) * W, top = (ph.y ?? 0.2) * H;
  const enter = prev ? 1 : spring(li, 2.2, 8);
  const exit = next ? 1 : 1 - eio(clamp((tt - (sc.dur - 0.28)) / 0.28));
  g.save();
  g.globalAlpha = clamp(li / 0.12) * exit;
  g.translate(cx, top + phh / 2 + (1 - clamp(enter)) * 900 + (1 - exit) * 120);
  g.rotate(rad((1 - clamp(enter)) * 8 + (ph.rot ?? 0)));
  const X = -pw / 2, Y = -phh / 2;
  g.shadowColor = 'rgba(0,0,0,.28)'; g.shadowBlur = 40; g.shadowOffsetY = 18;
  g.fillStyle = PAL.ink; roundRect(X, Y, pw, phh, 64); g.fill();
  g.shadowColor = 'transparent';
  const sx = X + 16, sy = Y + 16, sw = pw - 32, sh = phh - 32;
  g.save(); roundRect(sx, sy, sw, sh, 50); g.clip();
  g.fillStyle = '#F4F5F7'; g.fillRect(sx, sy, sw, sh);
  // header
  const hc = ph.color || '#3B82F6', hh = ph.sub ? 150 : 118;
  g.fillStyle = hc; g.fillRect(sx, sy, sw, hh);
  rtlText(ph.title || '', sx + sw / 2, sy + 72, 44, '#fff', 900);
  if (ph.sub) rtlText(ph.sub, sx + sw / 2, sy + 122, 30, 'rgba(255,255,255,.9)', 700);
  // rows
  let y = sy + hh + 26;
  (ph.items || []).forEach((it, k) => {
    const lt = tt - (it.t ?? t0 + 0.35 + k * 0.45); if (lt < 0 && !(prev && it.keep)) return;
    const kk = it.keep && prev ? 1 : spring(lt, 2.4, 8);
    const rowH = it.h || 104, them = it.side === 'them';
    const rw = it.side ? sw * 0.78 : sw - 40;
    const rx = it.side ? (them ? sx + 20 : sx + sw - 20 - rw) : sx + 20;
    g.save(); g.globalAlpha = clamp((it.keep && prev ? 1 : lt) / 0.1);
    g.translate(rx + rw / 2, y + rowH / 2); g.scale(0.85 + 0.15 * clamp(kk), 0.85 + 0.15 * clamp(kk)); g.translate(-(rx + rw / 2), -(y + rowH / 2));
    g.fillStyle = it.bg || (them ? '#FFFFFF' : it.side ? '#DCF3E3' : '#FFFFFF');
    g.strokeStyle = 'rgba(22,24,29,.10)'; g.lineWidth = 3;
    roundRect(rx, y, rw, rowH, 26); g.fill(); g.stroke();
    let tx = rx + rw / 2;
    if (it.tag) {
      const col = it.tag === 'no' ? PAL.red : PAL.green;
      g.fillStyle = col; g.beginPath(); g.arc(rx + 50, y + rowH / 2, 26, 0, Math.PI * 2); g.fill();
      g.strokeStyle = '#fff'; g.lineWidth = 7; g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath();
      if (it.tag === 'no') { g.moveTo(rx + 40, y + rowH / 2 - 10); g.lineTo(rx + 60, y + rowH / 2 + 10); g.moveTo(rx + 60, y + rowH / 2 - 10); g.lineTo(rx + 40, y + rowH / 2 + 10); }
      else { g.moveTo(rx + 38, y + rowH / 2); g.lineTo(rx + 47, y + rowH / 2 + 10); g.lineTo(rx + 63, y + rowH / 2 - 10); }
      g.stroke();
      tx = rx + 40 + (rw - 40) / 2;
    }
    let fs = it.size || ph.size || 38; const avail = rw - (it.tag ? 110 : 44);
    setFont(fs, 800); while (fs > 24 && g.measureText(it.text).width > avail) { fs -= 2; setFont(fs, 800); }
    rtlText(it.text, tx, y + rowH / 2 + 2, fs, PAL.ink, 800);
    g.restore();
    y += rowH + 18;
  });
  g.restore();
  // notch
  g.fillStyle = PAL.ink; roundRect(-60, Y + 22, 120, 30, 15); g.fill();
  g.restore();
}
