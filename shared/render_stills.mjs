import { createCanvas } from '@napi-rs/canvas';
import fs from 'node:fs';
import path from 'node:path';
import { loadRenderContext, renderFrame } from './engine.mjs';

function arg(name, def) { const i = process.argv.indexOf(`--${name}`); return i >= 0 ? process.argv[i + 1] : def; }
const shotsPath = arg('shots');
const videoId = arg('video', 'long');
const W = parseInt(arg('w', '1920'), 10), H = parseInt(arg('h', '1080'), 10);
const outDir = arg('out', './stills');
const contactOut = arg('contact-sheet');
const allShots = process.argv.includes('--all-shots');
fs.mkdirSync(outDir, { recursive: true });
const { video, logoImg, cues } = await loadRenderContext(shotsPath, videoId, arg('logo'), arg('font'), arg('captions'));
const portrait = H > W;
const samples = [];
for (const scene of video.scenes) {
  for (const shot of scene.shots) {
    if (!allShots && shot !== scene.shots[0]) continue;
    samples.push({ scene, shot, t: shot.t0 + shot.duration * 0.5 });
  }
}
const selected = new Set(Array.from({ length: Math.min(20, samples.length) }, (_, i) => Math.floor(i * (samples.length - 1) / Math.max(1, Math.min(20, samples.length) - 1))));
const sheetCols = 5, sheetRows = 4;
const sheet = contactOut ? createCanvas(sheetCols * W, sheetRows * H) : null;
const sheetCtx = sheet?.getContext('2d');
if (sheetCtx) { sheetCtx.fillStyle = '#0B1020'; sheetCtx.fillRect(0, 0, sheet.width, sheet.height); }
const metadata = [];
let sheetIndex = 0;
for (let i = 0; i < samples.length; i++) {
  const { scene, shot, t } = samples[i];
  const canvas = createCanvas(W, H), ctx = canvas.getContext('2d');
  const meta = renderFrame(ctx, { video, t, W, H, logoImg, cues, duration: video.duration_s });
  const name = `${scene.id}_${shot.id}_${t.toFixed(2)}.jpg`;
  fs.writeFileSync(path.join(outDir, name), canvas.toBuffer('image/jpeg', { quality: 94 }));
  metadata.push({ file: name, ...meta });
  if (sheet && selected.has(i)) {
    sheetCtx.drawImage(canvas, (sheetIndex % sheetCols) * W, Math.floor(sheetIndex / sheetCols) * H);
    sheetIndex++;
  }
  console.error(`${videoId} ${scene.id}/${shot.id} t=${t.toFixed(2)} heroSpan=${meta.heroSpan.toFixed(3)}`);
}
if (sheet && contactOut) fs.writeFileSync(contactOut, sheet.toBuffer('image/jpeg', { quality: 92 }));
fs.writeFileSync(path.join(outDir, 'metadata.json'), JSON.stringify(metadata, null, 2));
console.error(`wrote ${samples.length} stills; contact sheet ${sheetIndex} frames`);
