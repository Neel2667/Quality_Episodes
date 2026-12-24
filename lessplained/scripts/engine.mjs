/**
 * Phase F — resolution-independent `kurzgesagt-cosmos` engine for @Lessplained Ep01.
 *
 * Draws flat-vector science-cosmos scenes with @napi-rs/canvas.
 * All coordinates are normalized 0..1 in the 1920x1080 (Long) / 1080x1920 (Short)
 * design space and scaled to the requested W,H at render time — zero hardcoded pixels.
 *
 * Usage:
 *   node engine.mjs --shots <visual_shots.json> --video <long|short_1|short_2|short_3>
 *                   --w <W> --h <H> --fps <fps> --out <frames_dir>
 *                   --logo <logo.png> --font <Outfit-Black.ttf> [--captions <srt>]
 *                   [--contact-sheet <out.jpg>] [--style-proof <out.jpg>]
 */
import { createCanvas, GlobalFonts, loadImage } from '@napi-rs/canvas';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

// ---- palette (kurzgesagt-cosmos) -------------------------------------------
const PAL = {
  sky: '#78EBF9', water: '#56FFE8', foam: '#F2FFFA',
  deep: '#153E32', violet: '#3D1662', magenta: '#ED278F',
  coral: '#FF5770', gold: '#FFD349', indigo: '#364085',
  lavender: '#C692C6', peach: '#FFBC84', hull: '#12547A',
  slate: '#0F172A', light: '#F8FAFC', cyan: '#38BDF8',
  amber: '#F59E0B', crimson: '#EF4444', emerald: '#10B981',
};

function arg(name, def) {
  const i = process.argv.indexOf(`--${name}`);
  return i >= 0 ? process.argv[i + 1] : def;
}

const shotsPath = arg('shots');
const videoId = arg('video', 'long');
const W = parseInt(arg('w', '960'), 10);
const H = parseInt(arg('h', '540'), 10);
const FPS = parseFloat(arg('fps', '24'));
const outDir = arg('out', './frames');
const logoPath = arg('logo', null);
const fontPath = arg('font', null);
const srtPath = arg('captions', null);
const contactOut = arg('contact-sheet', null);
const proofOut = arg('style-proof', null);
const startT = parseFloat(arg('start', '0'));
const endT = parseFloat(arg('end', String(1e9)));

fs.mkdirSync(outDir, { recursive: true });
if (fontPath) GlobalFonts.registerFromPath(fontPath, 'Display');
const FONT = 'Display, DejaVu Sans, sans-serif';

const data = JSON.parse(fs.readFileSync(shotsPath, 'utf8'));
const video = videoId === 'long' ? data.long : data.shorts.find(s => s.id === videoId);
if (!video) throw new Error(`Unknown video ${videoId}`);
const scenes = video.scenes;
const dur = video.duration_s;

let logoImg = null;
if (logoPath && fs.existsSync(logoPath)) { try { logoImg = await loadImage(logoPath); } catch {} }

// ---- helpers ---------------------------------------------------------------
const TAU = Math.PI * 2;
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const ease = t => t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const smooth = t => t * t * (3 - 2 * t);

// deterministic pseudo-random from seed
function rng(seed) {
  let s = seed >>> 0;
  return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
}

function sceneAt(t) {
  for (const s of scenes) if (t >= s.t0 && t < s.t0 + s.duration) return s;
  return scenes[scenes.length - 1];
}
function subAt(sc, t) {
  for (const sh of sc.shots) if (t >= sh.t0 && t < sh.t0 + sh.duration) return sh;
  return sc.shots[sc.shots.length - 1];
}

// full-bleed environment backdrop, 3 depth planes
function drawWorld(ctx, sc, t, W, H, portrait) {
  const u = t / Math.max(1e-6, sc.duration);
  const world = sc.world;
  // base gradient per world
  const grads = {
    glacier_cavern: ['#0B1E3A', '#123A63', '#1E6E8C'],
    bedroom_dawn: ['#1A2340', '#3A4A78', '#C98A5A'],
    cosmos_dial: ['#0A0F24', '#1B2450', '#364085'],
    alps_surface: ['#7FB6D8', '#A8D4E8', '#E8F4FA'],
    cave_interior: ['#120E1E', '#241A38', '#3A2A52'],
    texas_cave: ['#1A1428', '#2E2440', '#5A3A52'],
    macro_eye: ['#0A1430', '#1E3A6E', '#38BDF8'],
    neural_path: ['#0E1B3A', '#1E3A6E', '#56FFE8'],
    blind_darkness: ['#05070F', '#0E1424', '#1A2440'],
    living_room_night: ['#1A1A30', '#3A2A50', '#6E4A78'],
    city_commute: ['#241A40', '#4A3A70', '#FFBC84'],
    who_lab: ['#0E2430', '#1E4A52', '#56FFE8'],
    molecular_gears: ['#120E2A', '#2A1E50', '#ED278F'],
    cave_resolution: ['#0E1A30', '#1E3A5E', '#78EBF9'],
    sunrise_field: ['#FFD349', '#FFBC84', '#FF5770'],
    endcard_cosmos: ['#080C1E', '#141E40', '#364085'],
  };
  const g = grads[world] || grads.cosmos_dial;
  const lg = ctx.createLinearGradient(0, 0, 0, H);
  lg.addColorStop(0, g[0]); lg.addColorStop(0.55, g[1]); lg.addColorStop(1, g[2]);
  ctx.fillStyle = lg; ctx.fillRect(0, 0, W, H);

  // scenic silhouettes (layered, deterministic)
  const r = rng(world.length * 977 + 13);
  const layers = 4;
  for (let L = 0; L < layers; L++) {
    const depth = L / (layers - 1);
    const baseY = H * (0.55 + depth * 0.4);
    ctx.beginPath();
    ctx.moveTo(0, H);
    const steps = 24;
    for (let i = 0; i <= steps; i++) {
      const x = (i / steps) * W;
      const y = baseY - (r() - 0.5) * H * 0.18 * (1 - depth * 0.5)
        - Math.sin(i * 0.7 + L) * H * 0.03;
      ctx.lineTo(x, y);
    }
    ctx.lineTo(W, H); ctx.closePath();
    const c = [PAL.slate, PAL.indigo, PAL.violet, PAL.hull][L] || PAL.slate;
    ctx.fillStyle = c; ctx.globalAlpha = 0.28 + depth * 0.5; ctx.fill(); ctx.globalAlpha = 1;
  }
  // stars / particles (ambient drift from global T)
  const rr = rng(4242);
  for (let i = 0; i < 60; i++) {
    const px = rr() * W, py = rr() * H * 0.6, sz = rr() * 2 + 0.5;
    const tw = 0.5 + 0.5 * Math.sin(TAU * (t * 0.3 + i));
    ctx.globalAlpha = 0.25 + tw * 0.5;
    ctx.fillStyle = PAL.light;
    ctx.beginPath(); ctx.arc(px, py, sz, 0, TAU); ctx.fill();
  }
  ctx.globalAlpha = 1;
  // foreground haze
  const hz = ctx.createLinearGradient(0, H * 0.8, 0, H);
  hz.addColorStop(0, 'rgba(0,0,0,0)'); hz.addColorStop(1, 'rgba(0,0,0,0.45)');
  ctx.fillStyle = hz; ctx.fillRect(0, H * 0.8, W, H * 0.2);
}

// midground hero: big rounded vector subject filling 65-85% of frame
function drawHero(ctx, sc, sh, t, W, H) {
  const hero = sc.hero;
  const cx = W * 0.5, cy = H * (H > W ? 0.5 : 0.52);
  const R = Math.min(W, H) * 0.32; // hero radius -> spans ~64% of min dim
  const u = clamp((t - sh.t0) / Math.max(1e-6, sh.duration), 0, 1);
  const breathe = 1 + 0.02 * Math.sin(TAU * t * 0.8);
  const rr = rng(hero.length * 131 + 7);

  const group = (fn) => {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(breathe, breathe);
    fn();
    ctx.restore();
  };

  // generic hero shapes keyed by hero id
  if (hero.includes('watch') || hero.includes('dial') || hero.includes('clock')) {
    group(() => {
      // outer ring
      ctx.lineWidth = R * 0.12; ctx.strokeStyle = PAL.gold;
      ctx.beginPath(); ctx.arc(0, 0, R, 0, TAU); ctx.stroke();
      // face
      const fg = ctx.createRadialGradient(0, 0, R * 0.1, 0, 0, R * 0.92);
      fg.addColorStop(0, PAL.foam); fg.addColorStop(1, PAL.sky);
      ctx.fillStyle = fg; ctx.beginPath(); ctx.arc(0, 0, R * 0.9, 0, TAU); ctx.fill();
      // ticks
      for (let i = 0; i < 12; i++) {
        const a = TAU * i / 12;
        ctx.strokeStyle = PAL.slate; ctx.lineWidth = R * 0.03;
        ctx.beginPath();
        ctx.moveTo(Math.cos(a) * R * 0.78, Math.sin(a) * R * 0.78);
        ctx.lineTo(Math.cos(a) * R * 0.9, Math.sin(a) * R * 0.9);
        ctx.stroke();
      }
      // hands (drift with global T -> deterministic, no teleport)
      const ha = -Math.PI / 2 + TAU * (t * 0.05);
      const ma = -Math.PI / 2 + TAU * (t * 0.6);
      ctx.strokeStyle = PAL.crimson; ctx.lineWidth = R * 0.05;
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(ha) * R * 0.5, Math.sin(ha) * R * 0.5); ctx.stroke();
      ctx.strokeStyle = PAL.slate; ctx.lineWidth = R * 0.04;
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(ma) * R * 0.72, Math.sin(ma) * R * 0.72); ctx.stroke();
      ctx.fillStyle = PAL.gold; ctx.beginPath(); ctx.arc(0, 0, R * 0.07, 0, TAU); ctx.fill();
    });
  } else if (hero.includes('eye')) {
    group(() => {
      // eyeball
      const eg = ctx.createRadialGradient(0, 0, R * 0.1, 0, 0, R);
      eg.addColorStop(0, PAL.sky); eg.addColorStop(0.6, '#1E5E8C'); eg.addColorStop(1, PAL.hull);
      ctx.fillStyle = eg; ctx.beginPath(); ctx.ellipse(0, 0, R, R * 0.62, 0, 0, TAU); ctx.fill();
      // iris
      ctx.fillStyle = PAL.cyan; ctx.beginPath(); ctx.arc(0, 0, R * 0.34, 0, TAU); ctx.fill();
      ctx.fillStyle = PAL.slate; ctx.beginPath(); ctx.arc(0, 0, R * 0.16, 0, TAU); ctx.fill();
      // rim light
      ctx.lineWidth = R * 0.05; ctx.strokeStyle = PAL.foam; ctx.globalAlpha = 0.7;
      ctx.beginPath(); ctx.ellipse(0, 0, R, R * 0.62, 0, Math.PI * 1.1, Math.PI * 1.6); ctx.stroke();
      ctx.globalAlpha = 1;
    });
  } else if (hero.includes('lantern') || hero.includes('explorer') || hero.includes('person')) {
    group(() => {
      // body
      ctx.fillStyle = PAL.coral;
      ctx.beginPath(); ctx.ellipse(0, R * 0.2, R * 0.34, R * 0.5, 0, 0, TAU); ctx.fill();
      // head
      ctx.fillStyle = PAL.peach; ctx.beginPath(); ctx.arc(0, -R * 0.42, R * 0.26, 0, TAU); ctx.fill();
      // lantern glow
      const pulse = 0.6 + 0.4 * Math.sin(TAU * t * 1.3);
      const lg = ctx.createRadialGradient(R * 0.5, R * 0.1, 0, R * 0.5, R * 0.1, R * 0.7);
      lg.addColorStop(0, `rgba(255,211,73,${0.9 * pulse})`); lg.addColorStop(1, 'rgba(255,211,73,0)');
      ctx.fillStyle = lg; ctx.beginPath(); ctx.arc(R * 0.5, R * 0.1, R * 0.7, 0, TAU); ctx.fill();
      ctx.fillStyle = PAL.gold; ctx.fillRect(R * 0.42, R * 0.02, R * 0.16, R * 0.2);
    });
  } else if (hero.includes('gears') || hero.includes('protein') || hero.includes('molecular')) {
    group(() => {
      for (let i = 0; i < 6; i++) {
        const a = TAU * i / 6 + t * 0.15;
        const gr = R * (0.35 + 0.25 * Math.sin(TAU * t * 0.4 + i));
        ctx.fillStyle = [PAL.magenta, PAL.gold, PAL.cyan][i % 3];
        ctx.beginPath(); ctx.arc(Math.cos(a) * R * 0.5, Math.sin(a) * R * 0.5, gr * 0.4, 0, TAU); ctx.fill();
      }
      ctx.fillStyle = PAL.foam; ctx.beginPath(); ctx.arc(0, 0, R * 0.22, 0, TAU); ctx.fill();
    });
  } else {
    // default: layered planet/orb hero
    group(() => {
      const pg = ctx.createRadialGradient(-R * 0.3, -R * 0.3, R * 0.1, 0, 0, R);
      pg.addColorStop(0, PAL.lavender); pg.addColorStop(1, PAL.indigo);
      ctx.fillStyle = pg; ctx.beginPath(); ctx.arc(0, 0, R, 0, TAU); ctx.fill();
      ctx.strokeStyle = PAL.gold; ctx.lineWidth = R * 0.08;
      ctx.beginPath(); ctx.ellipse(0, 0, R * 1.25, R * 0.4, -0.3, 0, TAU); ctx.stroke();
    });
  }
}

// logo bug (circular, top-left)
function drawLogo(ctx, t, W, H) {
  if (!logoImg) return;
  const d = Math.min(W, H) * 0.09;
  const x = W * 0.045, y = H * 0.05;
  ctx.save();
  ctx.beginPath(); ctx.arc(x + d / 2, y + d / 2, d / 2, 0, TAU); ctx.clip();
  ctx.drawImage(logoImg, x, y, d, d);
  ctx.restore();
  ctx.lineWidth = Math.max(1, d * 0.02); ctx.strokeStyle = PAL.light;
  ctx.beginPath(); ctx.arc(x + d / 2, y + d / 2, d / 2, 0, TAU); ctx.stroke();
}

// captions (Shorts only): bold word-highlighted pop groups in y 74-82%
function drawCaptions(ctx, t, W, H, cues, portrait) {
  if (!cues || !cues.length) return;
  const cue = cues.find(c => t >= c.start && t < c.end);
  if (!cue) return;
  const yTop = H * 0.74, yBot = H * 0.82;
  const fs = Math.min(W, H) * (portrait ? 0.075 : 0.05);
  ctx.font = `800 ${fs}px ${FONT}`;
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  const words = cue.text.split(' ');
  // measure
  const widths = words.map(w => ctx.measureText(w + ' ').width);
  const total = widths.reduce((a, b) => a + b, 0);
  let x = W * 0.5 - total / 2;
  const y = (yTop + yBot) / 2;
  // dark scrim band
  ctx.fillStyle = 'rgba(8,12,28,0.55)';
  ctx.fillRect(W * 0.02, yTop, W * 0.96, yBot - yTop);
  for (let i = 0; i < words.length; i++) {
    ctx.fillStyle = i === cue.highlight ? PAL.gold : PAL.light;
    ctx.fillText(words[i], x + widths[i] / 2, y);
    x += widths[i];
  }
}

function parseSrt(text) {
  const cues = [];
  const blocks = text.trim().split(/\n\n+/);
  for (const b of blocks) {
    const lines = b.trim().split('\n');
    if (lines.length < 3) continue;
    const m = lines[1].match(/(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)/);
    if (!m) continue;
    const s = +m[1] * 3600 + +m[2] * 60 + +m[3] + +m[4] / 1000;
    const e = +m[5] * 3600 + +m[6] * 60 + +m[7] + +m[8] / 1000;
    const txt = lines.slice(2).join(' ');
    // highlight the middle word
    const words = txt.split(' ');
    const hi = Math.floor(words.length / 2);
    cues.push({ start: s, end: e, text: txt, highlight: hi });
  }
  return cues;
}

// ---- main render loop ------------------------------------------------------
const cues = srtPath && fs.existsSync(srtPath) ? parseSrt(fs.readFileSync(srtPath, 'utf8')) : null;
const portrait = H > W;
const frames = Math.max(1, Math.round((Math.min(endT, dur) - startT) * FPS));
const sheetCols = 5, sheetRows = 4;
let sheet = null, sheetCtx = null;
if (contactOut) {
  const cw = W, ch = H;
  sheet = createCanvas(sheetCols * cw, sheetRows * ch);
  sheetCtx = sheet.getContext('2d');
  sheetCtx.fillStyle = '#0B1020'; sheetCtx.fillRect(0, 0, sheet.width, sheet.height);
}

const t0 = Date.now();
for (let f = 0; f < frames; f++) {
  const t = startT + f / FPS;
  const canvas = createCanvas(W, H);
  const ctx = canvas.getContext('2d');
  const sc = sceneAt(t);
  const sh = subAt(sc, t);
  drawWorld(ctx, sc, t, W, H, portrait);
  drawHero(ctx, sc, sh, t, W, H);
  // labels (2-4 words, anchored)
  if (sc.labels) {
    ctx.font = `800 ${Math.min(W, H) * 0.045}px ${FONT}`;
    ctx.textAlign = 'left'; ctx.textBaseline = 'top';
    for (const L of sc.labels) {
      if (t >= sc.t0 + L.t && t < sc.t0 + L.t + 2.2) {
        const a = clamp((t - (sc.t0 + L.t)) / 0.4, 0, 1) * clamp((sc.t0 + L.t + 2.2 - t) / 0.4, 0, 1);
        ctx.globalAlpha = a;
        ctx.fillStyle = PAL.light;
        ctx.strokeStyle = PAL.slate; ctx.lineWidth = 3;
        const lx = W * 0.06, ly = H * 0.12;
        ctx.strokeText(L.text, lx, ly); ctx.fillText(L.text, lx, ly);
        ctx.globalAlpha = 1;
      }
    }
  }
  if (portrait) drawCaptions(ctx, t, W, H, cues, portrait);
  drawLogo(ctx, t, W, H);
  // subscribe pill (Long only, t 250-295s)
  if (!portrait && t >= 250 && t < 295) {
    const a = clamp((t - 250) / 0.6, 0, 1) * clamp((295 - t) / 0.6, 0, 1);
    ctx.globalAlpha = a * 0.9;
    const pw = W * 0.18, ph = H * 0.07, px = W * 0.8, py = H * 0.06;
    ctx.fillStyle = PAL.crimson;
    ctx.beginPath(); ctx.roundRect(px, py, pw, ph, ph / 2); ctx.fill();
    ctx.fillStyle = PAL.light; ctx.font = `800 ${ph * 0.45}px ${FONT}`;
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText('Subscribe', px + pw / 2, py + ph / 2);
    ctx.globalAlpha = 1;
  }
  const buf = canvas.toBuffer('image/jpeg', { quality: 92 });
  fs.writeFileSync(path.join(outDir, `f_${String(f).padStart(6, '0')}.jpg`), buf);
  if (sheet && f % Math.max(1, Math.floor(frames / (sheetCols * sheetRows))) === 0) {
    const idx = Math.min(sheetCols * sheetRows - 1, Math.floor(f / Math.max(1, Math.floor(frames / (sheetCols * sheetRows)))));
    sheetCtx.drawImage(canvas, (idx % sheetCols) * cw, Math.floor(idx / sheetCols) * ch);
  }
  if (f % 120 === 0) console.error(`  frame ${f}/${frames} t=${t.toFixed(2)}`);
}
if (sheet && contactOut) fs.writeFileSync(contactOut, sheet.toBuffer('image/jpeg', { quality: 90 }));
if (proofOut) {
  // style proof = first frame canvas re-saved
  const proof = path.join(outDir, 'f_000000.jpg');
  if (fs.existsSync(proof)) fs.copyFileSync(proof, proofOut);
}
console.error(`rendered ${frames} frames in ${((Date.now() - t0) / 1000).toFixed(1)}s -> ${outDir}`);
