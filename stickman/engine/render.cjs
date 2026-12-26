#!/usr/bin/env node
// Render a stickman story to MP4 (with sound) or to a contact sheet.
//
//   node render.cjs story.json --out video.mp4            full 1080x1920 30fps video + sound
//   node render.cjs story.json --sheet sheet.jpg --fps 3  quick preview: one image with frames
//   options: --from <s> --to <s> --fps <n> --cols <n> --tw <tile px> --at <t1,t2,..> --blur <subframes> --no-audio --quality <0-1>
const { chromium } = require('playwright');
const { spawn, spawnSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf('--' + k); return i >= 0 ? args[i + 1] : d; };
const has = k => args.includes('--' + k);
const storyPath = args.find(a => a.endsWith('.json'));
if (!storyPath) { console.error('usage: node render.cjs story.json --out video.mp4 | --sheet sheet.jpg'); process.exit(1); }
const story = JSON.parse(fs.readFileSync(storyPath, 'utf8'));
const sheet = opt('sheet');
const out = opt('out', sheet ? null : storyPath.replace(/\.json$/, '.mp4'));
const fps = +opt('fps', sheet ? 3 : 30);
const quality = +opt('quality', sheet ? 0.8 : 0.93);
const ENGINE = __dirname;

function run(cmd, a) {
  const r = spawnSync(cmd, a, { stdio: ['ignore', 'inherit', 'inherit'] });
  if (r.status !== 0) { console.error(`${cmd} failed`); process.exit(1); }
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('pageerror', e => { console.error('page error:', e.message); process.exit(1); });
  await page.goto('file://' + path.join(ENGINE, 'player.html'));
  await page.evaluate(async () => {
    await Promise.all([
      document.fonts.load('900 80px Cairo', 'سامي أحمد'),
      document.fonts.load('800 40px Cairo', 'سامي'),
      document.fonts.load('80px "Noto Color Emoji"', '📦'),
    ]);
  });
  const info = await page.evaluate(s => window.loadStory(s), story);
  const from = +opt('from', 0), to = Math.min(+opt('to', info.total), info.total);
  const at = opt('at') ? opt('at').split(',').map(Number) : null;   // explicit times for a sheet
  const n = at ? at.length : Math.max(1, Math.round((to - from) * fps));
  console.log(`story: ${info.total.toFixed(2)} s, ${story.scenes.length} scenes, rendering ${n} frames ${from}→${to}s @${fps}fps`);

  const tmpDir = fs.mkdtempSync(path.join(require('os').tmpdir(), 'stickman-'));
  const silent = path.join(tmpDir, 'video.mp4');
  let ff;
  if (sheet) {
    const cols = +opt('cols', 6), rows = Math.ceil(n / cols);
    ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-',
      '-vf', `scale=${opt('tw', 270)}:-2,tile=${cols}x${rows}:padding=6:margin=6:color=0x303030`, '-frames:v', '1', '-q:v', '3', sheet],
      { stdio: ['pipe', 'inherit', 'inherit'] });
  } else {
    ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-i', '-',
      '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', String(fps), silent],
      { stdio: ['pipe', 'inherit', 'inherit'] });
  }
  const blur = +opt('blur', sheet ? 1 : (story.motionBlur ?? (story.style === 'toon' ? 4 : 1)));
  const t0 = Date.now();
  for (let i = 0; i < n; i++) {
    const t = at ? at[i] : from + i / fps;
    const b64 = await page.evaluate(([t, q, n, f]) => window.renderFrame(t, n, 0.5, f).toDataURL('image/jpeg', q).split(',')[1], [t, quality, blur, fps]);
    if (!ff.stdin.write(Buffer.from(b64, 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 90 === 0) process.stdout.write(`  frame ${i}/${n}\r`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  const events = await page.evaluate(() => ({ events: window.getEvents(), moods: window.getMood() }));
  await browser.close();
  console.log(`frames done in ${((Date.now() - t0) / 1000).toFixed(1)} s`);
  if (sheet) { console.log('sheet:', sheet); return; }

  if (has('no-audio')) { fs.copyFileSync(silent, out); console.log('video:', out); return; }
  const evFile = path.join(tmpDir, 'events.json');
  fs.writeFileSync(evFile, JSON.stringify({ total: info.total, from, to, music: story.music ?? 'playful', ...events }));
  const wav = path.join(tmpDir, 'mix.wav');
  run('python3', [path.join(ENGINE, 'audio.py'), evFile, wav]);
  // two-pass loudness: measure, then normalise to -14 LUFS / -1.5 dBTP
  const LN = 'loudnorm=I=-14:TP=-2:LRA=11';   // -2 leaves room for AAC overshoot
  const meas = spawnSync('ffmpeg', ['-hide_banner', '-i', wav, '-af', LN + ':print_format=json', '-f', 'null', '-'], { encoding: 'utf8' });
  const js = meas.stderr.slice(meas.stderr.lastIndexOf('{'), meas.stderr.lastIndexOf('}') + 1);
  let af = LN;
  try { const m = JSON.parse(js); af = `${LN}:measured_I=${m.input_i}:measured_TP=${m.input_tp}:measured_LRA=${m.input_lra}:measured_thresh=${m.input_thresh}:offset=${m.target_offset}:linear=true`; } catch (e) { console.warn('loudness measure failed, one-pass'); }
  run('ffmpeg', ['-v', 'error', '-y', '-i', silent, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
    '-af', af, '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', out]);
  fs.rmSync(tmpDir, { recursive: true, force: true });
  console.log('video:', out);
})();
