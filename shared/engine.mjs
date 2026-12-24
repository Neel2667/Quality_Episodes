/**
 * Lessplained Ep01 — deterministic, resolution-independent vector renderer.
 *
 * The scene graph is in normalized design coordinates.  The same module renders
 * 960x540 / 540x960 previews and 1920x1080 / 1080x1920 cloud masters.  It uses
 * @napi-rs/canvas only; there is no browser, wall-clock animation, or network I/O.
 */
import { createCanvas, GlobalFonts, loadImage } from '@napi-rs/canvas';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const TAU = Math.PI * 2;
const PAL = {
  sky: '#78EBF9', water: '#56FFE8', foam: '#F2FFFA', deep: '#153E32',
  violet: '#3D1662', magenta: '#ED278F', coral: '#FF5770', gold: '#FFD349',
  indigo: '#364085', lavender: '#C692C6', peach: '#FFBC84', hull: '#12547A',
  slate: '#0F172A', light: '#F8FAFC', cyan: '#38BDF8', amber: '#F59E0B',
  crimson: '#EF4444', emerald: '#10B981',
};
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const ease = t => t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const smooth = t => t * t * (3 - 2 * t);

function rng(seed) {
  let s = (seed >>> 0) || 1;
  return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
}
function hash(text) {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++) { h ^= text.charCodeAt(i); h = Math.imul(h, 16777619); }
  return h >>> 0;
}
function arg(name, def) {
  const i = process.argv.indexOf(`--${name}`);
  return i >= 0 ? process.argv[i + 1] : def;
}
function baseWorld(world) {
  if (world.includes('glacier')) return 'glacier_cavern';
  if (world.includes('alps')) return 'alps_surface';
  if (world.includes('texas')) return 'texas_cave';
  if (world.includes('cave')) return 'cave_interior';
  if (world.includes('eye') || world.includes('retina')) return 'macro_eye';
  if (world.includes('neural') || world.includes('scn')) return 'neural_path';
  if (world.includes('blind') || world.includes('non24')) return 'blind_darkness';
  if (world.includes('room') || world.includes('living')) return 'living_room_night';
  if (world.includes('city') || world.includes('alarm')) return 'city_commute';
  if (world.includes('lab') || world.includes('who')) return 'who_lab';
  if (world.includes('molecular') || world.includes('nobel')) return 'molecular_gears';
  if (world.includes('field') || world.includes('sunrise')) return 'sunrise_field';
  if (world.includes('cosmos') || world.includes('dial') || world.includes('drift')) return 'cosmos_dial';
  if (world.includes('hourglass')) return 'cosmic_hourglass';
  return 'cosmos_dial';
}
function sceneAt(scenes, t) {
  for (const s of scenes) if (t >= s.t0 && t < s.t0 + s.duration) return s;
  return scenes[scenes.length - 1];
}
function subAt(scene, t) {
  for (const s of scene.shots) if (t >= s.t0 && t < s.t0 + s.duration) return s;
  return scene.shots[scene.shots.length - 1];
}
function motionPhase(t, duration, cycles = 1) {
  // Shorts use an integer number of cycles over the exact loop duration.
  return TAU * cycles * t / (duration || 1);
}

function drawBackground(ctx, scene, t, W, H, portrait, duration) {
  const world = scene.world;
  const base = baseWorld(world);
  const gradients = {
    glacier_cavern: ['#071B35', '#123A63', '#1E6E8C'],
    bedroom_dawn: ['#1A2340', '#3A4A78', '#C98A5A'],
    cosmos_dial: ['#080D22', '#1B2450', '#364085'],
    alps_surface: ['#6FAAD0', '#A8D4E8', '#E8F4FA'],
    cave_interior: ['#100D1C', '#241A38', '#3A2A52'],
    texas_cave: ['#171226', '#2E2440', '#5A3A52'],
    macro_eye: ['#081429', '#1E3A6E', '#38BDF8'],
    neural_path: ['#0B1834', '#1E3A6E', '#56FFE8'],
    blind_darkness: ['#03050C', '#0E1424', '#1A2440'],
    living_room_night: ['#171727', '#3A2A50', '#6E4A78'],
    city_commute: ['#21183B', '#4A3A70', '#FFBC84'],
    who_lab: ['#0B202B', '#1E4A52', '#56FFE8'],
    molecular_gears: ['#100C26', '#2A1E50', '#ED278F'],
    sunrise_field: ['#FFD349', '#FFBC84', '#FF5770'],
    endcard_cosmos: ['#070B1C', '#141E40', '#364085'],
    cosmic_hourglass: ['#090D25', '#2A1E50', '#ED278F'],
  };
  const g = gradients[base] || gradients.cosmos_dial;
  const lg = ctx.createLinearGradient(0, 0, 0, H);
  lg.addColorStop(0, g[0]); lg.addColorStop(0.56, g[1]); lg.addColorStop(1, g[2]);
  ctx.fillStyle = lg; ctx.fillRect(0, 0, W, H);

  const r = rng(hash(base + (scene.loop_source || scene.id)));
  if (['glacier_cavern', 'cave_interior', 'texas_cave'].includes(base)) {
    // Full-bleed cavern walls and a layered floor, never a floating card.
    ctx.fillStyle = '#080B18';
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(W * 0.22, 0);
    for (let i = 0; i < 8; i++) ctx.lineTo(W * (0.22 - i * 0.018), H * (0.12 + i * 0.09));
    ctx.lineTo(0, H); ctx.closePath(); ctx.fill();
    ctx.beginPath(); ctx.moveTo(W, 0); ctx.lineTo(W * 0.78, 0);
    for (let i = 0; i < 8; i++) ctx.lineTo(W * (0.78 + i * 0.018), H * (0.12 + i * 0.09));
    ctx.lineTo(W, H); ctx.closePath(); ctx.fill();
    for (let i = 0; i < 4; i++) {
      const y = H * (0.64 + i * 0.1);
      ctx.fillStyle = [PAL.hull, PAL.indigo, PAL.violet, PAL.slate][i];
      ctx.globalAlpha = 0.5 + i * 0.1;
      ctx.beginPath(); ctx.moveTo(0, H); ctx.lineTo(0, y);
      for (let j = 0; j <= 12; j++) ctx.lineTo(W * j / 12, y - r() * H * 0.08);
      ctx.lineTo(W, H); ctx.closePath(); ctx.fill();
    }
    ctx.globalAlpha = 1;
    // Ice crystals / stalactites.
    for (let i = 0; i < 9; i++) {
      const x = W * (0.08 + r() * 0.84), len = H * (0.06 + r() * 0.13);
      ctx.fillStyle = i % 2 ? PAL.sky : PAL.water; ctx.globalAlpha = 0.35 + r() * 0.35;
      ctx.beginPath(); ctx.moveTo(x - W * 0.012, 0); ctx.lineTo(x + W * 0.012, 0);
      ctx.lineTo(x, len); ctx.closePath(); ctx.fill();
    }
    ctx.globalAlpha = 1;
  } else if (['alps_surface', 'sunrise_field'].includes(base)) {
    // Distant mountain planes and a sun with a soft rim.
    for (let L = 0; L < 3; L++) {
      const y = H * (0.42 + L * 0.14);
      ctx.fillStyle = [PAL.indigo, PAL.hull, PAL.violet][L]; ctx.globalAlpha = 0.35 + L * 0.18;
      ctx.beginPath(); ctx.moveTo(0, H); ctx.lineTo(0, y);
      for (let i = 0; i <= 10; i++) ctx.lineTo(W * i / 10, y - r() * H * 0.18);
      ctx.lineTo(W, H); ctx.closePath(); ctx.fill();
    }
    ctx.globalAlpha = 1;
    const sunX = W * 0.76, sunY = H * 0.25, sunR = Math.min(W, H) * 0.11;
    const sg = ctx.createRadialGradient(sunX, sunY, 0, sunX, sunY, sunR * 2.4);
    sg.addColorStop(0, 'rgba(255,244,180,0.95)'); sg.addColorStop(0.35, 'rgba(255,211,73,0.5)'); sg.addColorStop(1, 'rgba(255,211,73,0)');
    ctx.fillStyle = sg; ctx.beginPath(); ctx.arc(sunX, sunY, sunR * 2.4, 0, TAU); ctx.fill();
    ctx.fillStyle = PAL.gold; ctx.beginPath(); ctx.arc(sunX, sunY, sunR, 0, TAU); ctx.fill();
  } else if (['living_room_night', 'who_lab'].includes(base)) {
    // Wall/floor planes, window and furniture silhouettes.
    ctx.fillStyle = base === 'who_lab' ? '#12343B' : '#242441'; ctx.fillRect(0, H * 0.68, W, H * 0.32);
    ctx.fillStyle = base === 'who_lab' ? PAL.water : PAL.sky; ctx.globalAlpha = 0.35;
    ctx.fillRect(W * 0.07, H * 0.16, W * 0.25, H * 0.28); ctx.globalAlpha = 1;
    ctx.strokeStyle = PAL.light; ctx.lineWidth = Math.max(2, W * 0.004);
    ctx.strokeRect(W * 0.07, H * 0.16, W * 0.25, H * 0.28);
    ctx.fillStyle = PAL.slate; ctx.fillRect(W * 0.62, H * 0.58, W * 0.3, H * 0.1);
    ctx.fillRect(W * 0.67, H * 0.68, W * 0.025, H * 0.2); ctx.fillRect(W * 0.86, H * 0.68, W * 0.025, H * 0.2);
  } else if (base === 'city_commute') {
    for (let i = 0; i < 12; i++) {
      const bw = W * (0.055 + r() * 0.06), bh = H * (0.18 + r() * 0.35), x = i * W / 12;
      ctx.fillStyle = i % 2 ? PAL.indigo : PAL.violet; ctx.globalAlpha = 0.55 + r() * 0.25;
      ctx.fillRect(x, H - bh, bw, bh);
      ctx.fillStyle = PAL.gold; ctx.globalAlpha = 0.65;
      for (let j = 0; j < 3; j++) ctx.fillRect(x + bw * 0.2, H - bh + H * (0.05 + j * 0.07), bw * 0.18, H * 0.018);
    }
    ctx.globalAlpha = 1;
  } else if (['macro_eye', 'neural_path', 'blind_darkness', 'molecular_gears', 'cosmos_dial', 'endcard_cosmos', 'cosmic_hourglass'].includes(base)) {
    // Nebula / retinal depth planes and deterministic stars.
    for (let i = 0; i < 5; i++) {
      const x = W * r(), y = H * r() * 0.7, rad = Math.min(W, H) * (0.12 + r() * 0.2);
      const ng = ctx.createRadialGradient(x, y, 0, x, y, rad);
      ng.addColorStop(0, i % 2 ? 'rgba(237,39,143,0.16)' : 'rgba(56,189,248,0.14)'); ng.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = ng; ctx.beginPath(); ctx.arc(x, y, rad, 0, TAU); ctx.fill();
    }
  }
  // Ambient particles use global time, with integer cycles on Shorts.
  const rr = rng(4242);
  for (let i = 0; i < 54; i++) {
    const baseX = rr() * W, baseY = rr() * H * 0.72;
    const sz = rr() * Math.max(1, W * 0.002) + 0.5;
    const phase = (portrait ? motionPhase(t, duration, 12) : t * 1.2) + i * 0.37;
    // Closed periodic orbits avoid the teleport caused by `% L` wrapping.
    const px = baseX + W * 0.025 * Math.cos(phase);
    const py = baseY + H * 0.025 * Math.sin(phase);
    ctx.globalAlpha = 0.2 + 0.45 * (0.5 + 0.5 * Math.sin(phase));
    ctx.fillStyle = PAL.light; ctx.beginPath(); ctx.arc(px, py, sz, 0, TAU); ctx.fill();
  }
  ctx.globalAlpha = 1;
  // Broad ambient light drift: a soft, low-opacity foreground plane keeps the
  // scene from becoming a frozen slide while remaining visually calm.
  const lightPhase = portrait ? motionPhase(t, duration, 12) : t * 1.2;
  const lightX = W * (0.5 + 0.32 * Math.cos(lightPhase));
  const lightY = H * (0.35 + 0.22 * Math.sin(lightPhase));
  const lightR = Math.max(W, H) * 0.65;
  const ambient = ctx.createRadialGradient(lightX, lightY, 0, lightX, lightY, lightR);
  ambient.addColorStop(0, 'rgba(120,235,249,0.28)');
  ambient.addColorStop(0.55, 'rgba(198,146,198,0.12)');
  ambient.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = ambient; ctx.fillRect(0, 0, W, H);
  const moteR = Math.min(W, H) * 0.055;
  const mote = ctx.createRadialGradient(lightX, lightY, 0, lightX, lightY, moteR);
  mote.addColorStop(0, 'rgba(242,255,250,0.30)');
  mote.addColorStop(0.35, 'rgba(120,235,249,0.18)');
  mote.addColorStop(1, 'rgba(120,235,249,0)');
  ctx.fillStyle = mote; ctx.beginPath(); ctx.arc(lightX, lightY, moteR, 0, TAU); ctx.fill();
  const hz = ctx.createLinearGradient(0, H * 0.82, 0, H);
  hz.addColorStop(0, 'rgba(0,0,0,0)'); hz.addColorStop(1, 'rgba(0,0,0,0.38)');
  ctx.fillStyle = hz; ctx.fillRect(0, H * 0.82, W, H * 0.18);
}

function drawClock(ctx, R, t, duration, portrait, variant = 'wide') {
  const phase = portrait ? motionPhase(t, duration, 1) : t * 0.5;
  const minutePhase = portrait ? motionPhase(t, duration, 12) : t * 6;
  ctx.lineWidth = R * 0.11; ctx.strokeStyle = PAL.gold;
  ctx.beginPath(); ctx.arc(0, 0, R, 0, TAU); ctx.stroke();
  const fg = ctx.createRadialGradient(-R * 0.2, -R * 0.2, R * 0.05, 0, 0, R * 0.92);
  fg.addColorStop(0, PAL.foam); fg.addColorStop(1, PAL.sky);
  ctx.fillStyle = fg; ctx.beginPath(); ctx.arc(0, 0, R * 0.9, 0, TAU); ctx.fill();
  for (let i = 0; i < 12; i++) {
    const a = TAU * i / 12;
    ctx.strokeStyle = PAL.slate; ctx.lineWidth = R * 0.025;
    ctx.beginPath(); ctx.moveTo(Math.cos(a) * R * 0.77, Math.sin(a) * R * 0.77);
    ctx.lineTo(Math.cos(a) * R * 0.89, Math.sin(a) * R * 0.89); ctx.stroke();
  }
  const ha = -Math.PI / 2 + phase, ma = -Math.PI / 2 + minutePhase;
  ctx.strokeStyle = PAL.crimson; ctx.lineWidth = R * 0.045;
  ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(ha) * R * 0.5, Math.sin(ha) * R * 0.5); ctx.stroke();
  ctx.strokeStyle = PAL.slate; ctx.lineWidth = R * 0.035;
  ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(ma) * R * 0.72, Math.sin(ma) * R * 0.72); ctx.stroke();
  ctx.fillStyle = PAL.gold; ctx.beginPath(); ctx.arc(0, 0, R * 0.065, 0, TAU); ctx.fill();
  if (variant === 'detail' || variant === 'macro') {
    ctx.fillStyle = PAL.crimson; ctx.font = `800 ${R * 0.22}px Display, sans-serif`;
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('24.18', 0, R * 0.42);
  }
}

function drawEye(ctx, R, t, duration, portrait, variant = 'wide') {
  const eg = ctx.createRadialGradient(-R * 0.2, -R * 0.15, R * 0.05, 0, 0, R);
  eg.addColorStop(0, PAL.sky); eg.addColorStop(0.6, '#1E5E8C'); eg.addColorStop(1, PAL.hull);
  ctx.fillStyle = eg; ctx.beginPath(); ctx.ellipse(0, 0, R, R * 0.62, 0, 0, TAU); ctx.fill();
  ctx.fillStyle = PAL.cyan; ctx.beginPath(); ctx.arc(0, 0, R * 0.34, 0, TAU); ctx.fill();
  ctx.fillStyle = PAL.slate; ctx.beginPath(); ctx.arc(0, 0, R * 0.16, 0, TAU); ctx.fill();
  ctx.lineWidth = R * 0.045; ctx.strokeStyle = PAL.foam; ctx.globalAlpha = 0.75;
  ctx.beginPath(); ctx.ellipse(0, 0, R, R * 0.62, 0, Math.PI * 1.1, Math.PI * 1.6); ctx.stroke(); ctx.globalAlpha = 1;
  if (variant === 'macro' || variant === 'detail') {
    for (let i = 0; i < 7; i++) {
      const a = TAU * i / 7 + (portrait ? motionPhase(t, duration, 2) : t * 0.2);
      ctx.fillStyle = i % 2 ? PAL.cyan : PAL.lavender;
      ctx.beginPath(); ctx.arc(Math.cos(a) * R * 0.58, Math.sin(a) * R * 0.38, R * 0.07, 0, TAU); ctx.fill();
    }
    ctx.strokeStyle = PAL.cyan; ctx.lineWidth = R * 0.035;
    for (let i = -2; i <= 2; i++) { ctx.beginPath(); ctx.moveTo(-R * 1.25, i * R * 0.12); ctx.lineTo(-R * 0.45, i * R * 0.06); ctx.stroke(); }
  }
}

function drawPerson(ctx, R, t, duration, portrait, withWatch = false) {
  const pulse = portrait ? 0.5 + 0.5 * Math.sin(motionPhase(t, duration, 4)) : 0.5 + 0.5 * Math.sin(t * 2);
  ctx.fillStyle = PAL.coral; ctx.beginPath(); ctx.ellipse(0, R * 0.22, R * 0.32, R * 0.48, 0, 0, TAU); ctx.fill();
  ctx.fillStyle = PAL.peach; ctx.beginPath(); ctx.arc(0, -R * 0.4, R * 0.25, 0, TAU); ctx.fill();
  ctx.fillStyle = PAL.slate; ctx.beginPath(); ctx.arc(-R * 0.08, -R * 0.43, R * 0.025, 0, TAU); ctx.fill();
  const lg = ctx.createRadialGradient(R * 0.48, R * 0.08, 0, R * 0.48, R * 0.08, R * 0.72);
  lg.addColorStop(0, `rgba(255,211,73,${0.45 + pulse * 0.45})`); lg.addColorStop(1, 'rgba(255,211,73,0)');
  ctx.fillStyle = lg; ctx.beginPath(); ctx.arc(R * 0.48, R * 0.08, R * 0.72, 0, TAU); ctx.fill();
  ctx.fillStyle = PAL.gold; ctx.fillRect(R * 0.4, 0, R * 0.16, R * 0.2);
  if (withWatch) { ctx.save(); ctx.translate(-R * 0.55, R * 0.05); ctx.scale(0.42, 0.42); drawClock(ctx, R, t, duration, portrait, 'wide'); ctx.restore(); }
}

function drawCalendar(ctx, R, t, duration, portrait, aligned = false) {
  const w = R * 0.72, h = R * 0.82, gap = R * 0.12;
  for (let i = 0; i < 2; i++) {
    const x = (i ? 1 : -1) * (w / 2 + gap / 2);
    ctx.fillStyle = i ? PAL.foam : PAL.sky; ctx.fillRect(x - w / 2, -h / 2, w, h);
    ctx.strokeStyle = PAL.slate; ctx.lineWidth = R * 0.025; ctx.strokeRect(x - w / 2, -h / 2, w, h);
    ctx.fillStyle = i ? PAL.crimson : PAL.indigo; ctx.font = `800 ${R * 0.2}px Display, sans-serif`;
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(i ? 'SEP 14' : 'AUG 20', x, 0);
  }
  ctx.strokeStyle = aligned ? PAL.emerald : PAL.crimson; ctx.lineWidth = R * 0.06;
  ctx.beginPath(); ctx.moveTo(0, -h * 0.65); ctx.lineTo(R * 0.05, -h * 0.2); ctx.lineTo(-R * 0.04, h * 0.2); ctx.lineTo(0, h * 0.65); ctx.stroke();
}

function drawBrain(ctx, R, t, duration, portrait) {
  ctx.fillStyle = PAL.lavender; ctx.beginPath(); ctx.ellipse(0, 0, R * 0.82, R * 0.62, 0, 0, TAU); ctx.fill();
  ctx.strokeStyle = PAL.violet; ctx.lineWidth = R * 0.04;
  for (let i = 0; i < 5; i++) { ctx.beginPath(); ctx.arc((i - 2) * R * 0.25, 0, R * 0.22, 0, TAU); ctx.stroke(); }
  const phase = portrait ? motionPhase(t, duration, 4) : t * 2;
  for (let i = 0; i < 8; i++) {
    const a = TAU * i / 8 + phase * 0.15;
    ctx.fillStyle = i % 2 ? PAL.cyan : PAL.gold;
    ctx.beginPath(); ctx.arc(Math.cos(a) * R * 0.55, Math.sin(a) * R * 0.38, R * 0.055, 0, TAU); ctx.fill();
  }
}

function drawMolecular(ctx, R, t, duration, portrait, medal = false) {
  if (medal) {
    ctx.fillStyle = PAL.gold; ctx.beginPath(); ctx.arc(0, 0, R * 0.72, 0, TAU); ctx.fill();
    ctx.fillStyle = PAL.amber; ctx.beginPath(); ctx.arc(0, 0, R * 0.52, 0, TAU); ctx.fill();
    ctx.fillStyle = PAL.slate; ctx.font = `800 ${R * 0.22}px Display, sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('2017', 0, 0);
    ctx.fillStyle = PAL.coral; ctx.beginPath(); ctx.moveTo(-R * 0.35, -R * 0.65); ctx.lineTo(-R * 0.1, -R * 1.15); ctx.lineTo(R * 0.1, -R * 0.65); ctx.fill();
    return;
  }
  const phase = portrait ? motionPhase(t, duration, 3) : t * 0.5;
  for (let i = 0; i < 6; i++) {
    const a = TAU * i / 6 + phase;
    ctx.fillStyle = [PAL.magenta, PAL.gold, PAL.cyan][i % 3];
    ctx.beginPath(); ctx.arc(Math.cos(a) * R * 0.5, Math.sin(a) * R * 0.5, R * 0.22, 0, TAU); ctx.fill();
  }
  ctx.fillStyle = PAL.foam; ctx.beginPath(); ctx.arc(0, 0, R * 0.2, 0, TAU); ctx.fill();
  ctx.strokeStyle = PAL.light; ctx.lineWidth = R * 0.035; ctx.beginPath(); ctx.arc(0, 0, R * 0.82, 0, TAU); ctx.stroke();
}

function drawScreen(ctx, R, t, duration, portrait) {
  ctx.fillStyle = PAL.slate; ctx.fillRect(-R * 0.72, -R * 0.52, R * 1.44, R * 0.94);
  ctx.fillStyle = PAL.cyan; ctx.globalAlpha = 0.75; ctx.fillRect(-R * 0.62, -R * 0.42, R * 1.24, R * 0.72); ctx.globalAlpha = 1;
  ctx.fillStyle = PAL.indigo; for (let i = 0; i < 4; i++) ctx.fillRect(-R * 0.48, -R * 0.28 + i * R * 0.14, R * (0.5 + i * 0.1), R * 0.05);
  ctx.fillStyle = PAL.gold; ctx.beginPath(); ctx.arc(R * 0.72, R * 0.35, R * 0.18, 0, TAU); ctx.fill();
}

function drawSunPerson(ctx, R, t, duration, portrait) {
  ctx.fillStyle = PAL.coral; ctx.beginPath(); ctx.ellipse(0, R * 0.25, R * 0.3, R * 0.45, 0, 0, TAU); ctx.fill();
  ctx.fillStyle = PAL.peach; ctx.beginPath(); ctx.arc(0, -R * 0.35, R * 0.24, 0, TAU); ctx.fill();
  ctx.strokeStyle = PAL.gold; ctx.lineWidth = R * 0.04;
  for (let i = 0; i < 8; i++) { const a = TAU * i / 8; ctx.beginPath(); ctx.moveTo(Math.cos(a) * R * 0.85, Math.sin(a) * R * 0.85); ctx.lineTo(Math.cos(a) * R * 1.08, Math.sin(a) * R * 1.08); ctx.stroke(); }
}

function drawHeroShape(ctx, hero, variant, R, t, duration, portrait) {
  if (hero.includes('calendar')) return drawCalendar(ctx, R, t, duration, portrait, hero.includes('align'));
  if (hero.includes('eye') || hero.includes('melanopsin')) return drawEye(ctx, R, t, duration, portrait, variant);
  if (hero.includes('scn') || hero.includes('brain')) return drawBrain(ctx, R, t, duration, portrait);
  if (hero.includes('per_tim') || hero.includes('molecular') || hero.includes('nobel')) return drawMolecular(ctx, R, t, duration, portrait, hero.includes('nobel'));
  if (hero.includes('screen') || hero.includes('melatonin') || hero.includes('daylight')) return drawScreen(ctx, R, t, duration, portrait);
  if (hero.includes('sunrise') || hero.includes('morning') || hero.includes('person_outside') || hero.includes('truth')) return drawSunPerson(ctx, R, t, duration, portrait);
  if (hero.includes('counting')) {
    ctx.fillStyle = PAL.peach; ctx.beginPath(); ctx.ellipse(0, 0, R * 0.65, R * 0.42, -0.2, 0, TAU); ctx.fill();
    ctx.strokeStyle = PAL.slate; ctx.lineWidth = R * 0.04;
    for (let i = 0; i < 5; i++) { ctx.beginPath(); ctx.moveTo(-R * 0.45 + i * R * 0.2, -R * 0.25); ctx.lineTo(-R * 0.35 + i * R * 0.2, R * 0.28); ctx.stroke(); }
    return;
  }
  if (hero.includes('sleep') || hero.includes('cycle') || hero.includes('non24') || hero.includes('drift')) {
    drawClock(ctx, R * 0.8, t, duration, portrait, variant);
    ctx.strokeStyle = PAL.cyan; ctx.lineWidth = R * 0.05; ctx.beginPath();
    for (let i = 0; i <= 40; i++) { const x = -R + i * R * 2 / 40, y = Math.sin(i * 0.35 + (portrait ? motionPhase(t, duration, 2) : t)) * R * 0.18; i ? ctx.lineTo(x, y) : ctx.moveTo(x, y); } ctx.stroke();
    return;
  }
  if (hero.includes('nasa') || hero.includes('36_hour') || hero.includes('hourglass')) {
    ctx.fillStyle = PAL.slate; ctx.fillRect(-R * 0.8, -R * 0.55, R * 1.6, R * 1.1);
    ctx.strokeStyle = PAL.cyan; ctx.lineWidth = R * 0.04; ctx.strokeRect(-R * 0.8, -R * 0.55, R * 1.6, R * 1.1);
    ctx.fillStyle = PAL.gold; ctx.font = `800 ${R * 0.28}px Display, sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(hero.includes('36') ? '36 H' : 'NASA', 0, 0);
    return;
  }
  if (hero.includes('alarm') || hero.includes('social') || hero.includes('warning') || hero.includes('evidence')) {
    drawClock(ctx, R * 0.75, t, duration, portrait, variant);
    ctx.fillStyle = PAL.crimson; ctx.beginPath(); ctx.moveTo(R * 0.65, -R * 0.65); ctx.lineTo(R * 1.0, R * 0.1); ctx.lineTo(R * 0.3, R * 0.1); ctx.closePath(); ctx.fill();
    return;
  }
  if (hero.includes('explorer') || hero.includes('descent') || hero.includes('isolation') || hero.includes('healthy') || hero.includes('lantern')) return drawPerson(ctx, R, t, duration, portrait, hero.includes('watch') || hero.includes('frozen') || hero.includes('clock'));
  if (hero.includes('watch') || hero.includes('dial') || hero.includes('clock') || hero.includes('study')) return drawClock(ctx, R, t, duration, portrait, variant);
  if (hero.includes('channel') || hero.includes('reset')) {
    ctx.save(); ctx.translate(-R * 0.48, 0); drawEye(ctx, R * 0.55, t, duration, portrait, 'wide'); ctx.restore();
    ctx.strokeStyle = PAL.cyan; ctx.lineWidth = R * 0.06; ctx.beginPath();
    ctx.moveTo(-R * 0.05, 0); ctx.bezierCurveTo(R * 0.25, -R * 0.42, R * 0.42, R * 0.42, R * 0.72, 0); ctx.stroke();
    ctx.save(); ctx.translate(R * 0.72, 0); drawBrain(ctx, R * 0.38, t, duration, portrait); ctx.restore();
    return;
  }
  if (hero.includes('endcard') || hero.includes('question') || hero.includes('badge')) {
    // A quiet cosmic orbit sits behind the endcard lettering; it must not
    // cover the genuine channel mark or the question.
    ctx.strokeStyle = PAL.indigo; ctx.lineWidth = R * 0.06;
    ctx.beginPath(); ctx.ellipse(0, 0, R * 1.1, R * 0.42, -0.25, 0, TAU); ctx.stroke();
    ctx.strokeStyle = PAL.lavender; ctx.lineWidth = R * 0.025;
    ctx.beginPath(); ctx.ellipse(0, 0, R * 0.9, R * 0.32, 0.35, 0, TAU); ctx.stroke();
    return;
  }
  // Default large planet/orb, with a ring and a second depth plane.
  const pg = ctx.createRadialGradient(-R * 0.3, -R * 0.3, R * 0.1, 0, 0, R);
  pg.addColorStop(0, PAL.lavender); pg.addColorStop(1, PAL.indigo);
  ctx.fillStyle = pg; ctx.beginPath(); ctx.arc(0, 0, R, 0, TAU); ctx.fill();
  ctx.strokeStyle = PAL.gold; ctx.lineWidth = R * 0.07; ctx.beginPath(); ctx.ellipse(0, 0, R * 1.2, R * 0.38, -0.3, 0, TAU); ctx.stroke();
}

function drawHero(ctx, scene, shot, t, W, H, portrait, duration) {
  const hero = scene.hero;
  const comp = shot.composition || 'wide';
  const baseR = Math.min(W, H) * (portrait ? 0.29 : 0.32);
  const cx = W * 0.5, cy = H * (portrait ? 0.43 : 0.52);
  const breathe = 1 + 0.018 * Math.sin(portrait ? motionPhase(t, duration, 2) : t * 1.2);
  const zoom = Math.min(1.16, shot.camera?.zoom || 1);
  const pan = shot.camera?.pan || 0;
  const boxes = [];
  const drawOne = (x, y, r, variant) => {
    ctx.save(); ctx.translate(x, y); ctx.scale(breathe, breathe);
    drawHeroShape(ctx, hero, variant, r, t, duration, portrait); ctx.restore();
    boxes.push({ x: x - r * 1.25, y: y - r * 1.25, w: r * 2.5, h: r * 2.5 });
  };
  if (comp === 'split') {
    if (portrait) {
      drawOne(cx, cy - H * 0.12, baseR * 0.62, 'wide');
      drawOne(cx, cy + H * 0.12, baseR * 0.62, 'macro');
    } else {
      drawOne(cx - W * 0.17, cy, baseR * 0.68, 'wide');
      drawOne(cx + W * 0.17, cy, baseR * 0.68, 'macro');
    }
  } else {
    const variant = comp === 'macro' ? 'macro' : comp === 'detail' ? 'detail' : 'wide';
    drawOne(cx + pan * W * 0.035, cy, baseR * zoom, variant);
  }
  const box = boxes.reduce((a, b) => ({
    x: Math.min(a.x, b.x), y: Math.min(a.y, b.y),
    w: Math.max(a.x + a.w, b.x + b.w) - Math.min(a.x, b.x),
    h: Math.max(a.y + a.h, b.y + b.h) - Math.min(a.y, b.y),
  }), boxes[0]);
  return box;
}

function drawLogo(ctx, logoImg, W, H, large = false) {
  if (!logoImg) return null;
  const d = large ? Math.min(W, H) * 0.28 : Math.min(W, H) * 0.09;
  const x = large ? (W - d) / 2 : W * 0.045;
  const y = large ? H * 0.22 : H * 0.05;
  ctx.save(); ctx.beginPath(); ctx.arc(x + d / 2, y + d / 2, d / 2, 0, TAU); ctx.clip();
  ctx.drawImage(logoImg, x, y, d, d); ctx.restore();
  ctx.lineWidth = Math.max(1, d * 0.02); ctx.strokeStyle = PAL.light;
  ctx.beginPath(); ctx.arc(x + d / 2, y + d / 2, d / 2, 0, TAU); ctx.stroke();
  return { x, y, w: d, h: d };
}

function parseSrt(text) {
  const cues = [];
  for (const block of text.trim().split(/\n\n+/)) {
    const lines = block.trim().split('\n'); if (lines.length < 3) continue;
    const m = lines[1].match(/(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)/); if (!m) continue;
    const sec = (h, m, s, ms) => +h * 3600 + +m * 60 + +s + +ms / 1000;
    cues.push({ start: sec(...m.slice(1, 5)), end: sec(...m.slice(5, 9)), text: lines.slice(2).join(' ') });
  }
  return cues;
}
function captionGroups(cues) {
  const groups = [];
  for (const cue of cues) {
    const words = cue.text.split(/\s+/).filter(Boolean);
    for (let i = 0; i < words.length; i += 3) {
      const part = words.slice(i, i + 3);
      groups.push({ start: cue.start + (cue.end - cue.start) * i / words.length,
        end: cue.start + (cue.end - cue.start) * Math.min(words.length, i + 3) / words.length,
        words: part });
    }
  }
  return groups;
}
function drawCaptions(ctx, t, W, H, groups, duration) {
  const group = groups.find(g => t >= g.start && t < g.end); if (!group) return null;
  const yTop = H * 0.74, yBot = H * 0.82, y = (yTop + yBot) / 2;
  const fs = Math.min(W, H) * 0.075;
  // Both ends of a Short approach a caption-free seam.  This avoids a
  // one-frame caption jump when the video loops to Frame 0.
  const edgeAlpha = t < 0.25 || t > duration - 0.50 ? 0 : clamp(t / 0.35, 0, 1) * clamp((duration - t) / 0.35, 0, 1);
  ctx.save(); ctx.globalAlpha = edgeAlpha;
  ctx.font = `800 ${fs}px Display, sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  const text = group.words.join(' ');
  const maxWidth = W * 0.74;
  let useFs = fs; while (ctx.measureText(text).width > maxWidth && useFs > 12) { useFs -= 1; ctx.font = `800 ${useFs}px Display, sans-serif`; }
  ctx.fillStyle = 'rgba(8,12,28,0.58)'; ctx.fillRect(W * 0.04, yTop, W * 0.78, yBot - yTop);
  // Highlight the middle word in each pop group; the group itself is <=3 words.
  const words = group.words, widths = words.map(w => ctx.measureText(w + ' ').width);
  const total = widths.reduce((a, b) => a + b, 0); let x = W * 0.43 - total / 2;
  for (let i = 0; i < words.length; i++) {
    ctx.fillStyle = i === Math.floor(words.length / 2) ? PAL.gold : PAL.light;
    ctx.fillText(words[i], x + widths[i] / 2, y); x += widths[i];
  }
  ctx.restore();
  return { x: W * 0.04, y: yTop, w: W * 0.78, h: yBot - yTop, text, alpha: edgeAlpha };
}
function drawLabels(ctx, scene, t, W, H, portrait) {
  const boxes = [];
  if (scene.hero === 'lessplained_endcard') return boxes;
  const scale = Math.min(W / (portrait ? 1080 : 1920), H / (portrait ? 1920 : 1080));
  const fs = Math.max(12, 42 * scale);
  ctx.font = `800 ${fs}px Display, sans-serif`; ctx.textBaseline = 'top';
  let slotIndex = 0;
  for (const label of scene.labels || []) {
    const start = scene.t0 + label.t, end = start + 2.2;
    if (t < start || t >= end) continue;
    const alpha = clamp((t - start) / 0.35, 0, 1) * clamp((end - t) / 0.35, 0, 1);
    const right = label.slot === 'right' || slotIndex % 2 === 1;
    const x = right ? W * 0.56 : W * 0.08;
    const y = H * (portrait ? 0.16 + (slotIndex % 3) * 0.09 : 0.16 + (slotIndex % 2) * 0.1);
    ctx.globalAlpha = alpha; ctx.textAlign = 'left';
    ctx.strokeStyle = PAL.slate; ctx.lineWidth = Math.max(2, 5 * scale); ctx.strokeText(label.text, x, y);
    ctx.fillStyle = PAL.light; ctx.fillText(label.text, x, y); ctx.globalAlpha = 1;
    const width = ctx.measureText(label.text).width;
    boxes.push({ x, y, w: width, h: fs * 1.2, text: label.text }); slotIndex++;
  }
  return boxes;
}
function drawEndBadge(ctx, scene, t, W, H, portrait, duration) {
  if (!scene.end_badge) return null;
  const start = scene.t0 + scene.duration - 2.0;
  const fadeOutStart = scene.t0 + scene.duration - 0.50;
  if (t < start || t >= fadeOutStart) return null;
  const alpha = clamp((fadeOutStart - t) / 0.50, 0, 1);
  ctx.globalAlpha = alpha; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  const fs = Math.min(W, H) * 0.045; ctx.font = `800 ${fs}px Display, sans-serif`;
  const y = H * 0.56;
  ctx.strokeStyle = PAL.slate; ctx.lineWidth = 4; ctx.strokeText('@Lessplained', W * 0.5, y);
  ctx.fillStyle = PAL.gold; ctx.fillText('@Lessplained', W * 0.5, y);
  ctx.font = `700 ${fs * 0.65}px Display, sans-serif`; ctx.fillStyle = PAL.light;
  ctx.fillText('FULL STORY: 10-MIN VIDEO', W * 0.5, y + fs * 1.3); ctx.globalAlpha = 1;
  return { x: W * 0.2, y: y - fs, w: W * 0.6, h: fs * 3, text: 'end_badge' };
}

/** Render one deterministic frame and return geometry metadata for QC. */
export function renderFrame(ctx, options) {
  const { video, t, W, H, logoImg = null, cues = [], duration = video.duration_s } = options;
  const portrait = H > W;
  const scene = sceneAt(video.scenes, t), shot = subAt(scene, t);
  // A slow, smooth camera drift keeps the artwork alive between discrete
  // reveals.  It is periodic on Shorts and continuous from global time on the
  // Long; text, captions and the logo remain stable in screen space.
  const driftPhase = portrait ? motionPhase(t, duration, 1) : t * 0.35;
  const driftScale = 1.012 + 0.004 * Math.cos(driftPhase);
  const driftX = W * 0.0025 * Math.sin(driftPhase);
  const driftY = H * 0.0020 * Math.sin(driftPhase * 0.7);
  ctx.save();
  ctx.translate(W * 0.5 + driftX, H * 0.5 + driftY);
  ctx.scale(driftScale, driftScale);
  ctx.translate(-W * 0.5, -H * 0.5);
  drawBackground(ctx, scene, t, W, H, portrait, duration);
  const heroBox = drawHero(ctx, scene, shot, t, W, H, portrait, duration);
  ctx.restore();
  const labelBoxes = drawLabels(ctx, scene, t, W, H, portrait);
  const captionBox = portrait ? drawCaptions(ctx, t, W, H, cues, duration) : null;
  const logoBox = drawLogo(ctx, logoImg, W, H);
  const endBadgeBox = portrait ? drawEndBadge(ctx, scene, t, W, H, portrait, duration) : null;
  let subscribeBox = null;
  if (!portrait && t >= 250 && t < 295) {
    const a = clamp((t - 250) / 0.6, 0, 1) * clamp((295 - t) / 0.6, 0, 1);
    ctx.globalAlpha = a * 0.9;
    const pw = W * 0.18, ph = H * 0.07, px = W * 0.8, py = H * 0.06;
    subscribeBox = { x: px, y: py, w: pw, h: ph, text: 'Subscribe' };
    ctx.fillStyle = PAL.crimson; ctx.beginPath(); ctx.roundRect(px, py, pw, ph, ph / 2); ctx.fill();
    ctx.fillStyle = PAL.light; ctx.font = `800 ${ph * 0.45}px Display, sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillText('Subscribe', px + pw / 2, py + ph / 2); ctx.globalAlpha = 1;
  }
  if (!portrait && scene.hero === 'lessplained_endcard') {
    drawLogo(ctx, logoImg, W, H, true);
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = PAL.light;
    const fs = Math.min(W, H) * 0.065; ctx.font = `800 ${fs}px Display, sans-serif`;
    ctx.fillText('@Lessplained', W * 0.5, H * 0.58);
    ctx.fillStyle = PAL.gold; ctx.font = `700 ${fs * 0.7}px Display, sans-serif`;
    ctx.fillText('WHAT IF?', W * 0.5, H * 0.68);
  }
  const safeW = W * 0.9, safeH = H * 0.9;
  const heroSpan = Math.max(heroBox.w / safeW, heroBox.h / safeH);
  return { t, scene: scene.id, shot: shot.id, composition: shot.composition,
    heroBox, heroSpan, logoBox, labelBoxes, captionBox, endBadgeBox, subscribeBox };
}

export async function loadRenderContext(shotsPath, videoId, logoPath, fontPath, srtPath) {
  if (fontPath && fs.existsSync(fontPath)) GlobalFonts.registerFromPath(fontPath, 'Display');
  const data = JSON.parse(fs.readFileSync(shotsPath, 'utf8'));
  const video = videoId === 'long' ? data.long : data.shorts.find(s => s.id === videoId);
  if (!video) throw new Error(`Unknown video ${videoId}`);
  let logoImg = null;
  if (logoPath && fs.existsSync(logoPath)) logoImg = await loadImage(logoPath);
  const cues = srtPath && fs.existsSync(srtPath) ? captionGroups(parseSrt(fs.readFileSync(srtPath, 'utf8'))) : [];
  return { data, video, logoImg, cues };
}

async function main() {
  const shotsPath = arg('shots'); if (!shotsPath) throw new Error('--shots is required');
  const videoId = arg('video', 'long'), W = parseInt(arg('w', '960'), 10), H = parseInt(arg('h', '540'), 10);
  const FPS = parseFloat(arg('fps', '24')), outDir = arg('out', './frames');
  const { video, logoImg, cues } = await loadRenderContext(shotsPath, videoId, arg('logo'), arg('font'), arg('captions'));
  const duration = video.duration_s;
  const defaultEnd = Math.ceil(duration * FPS - 1e-9);
  const firstFrame = parseInt(arg('start-frame', String(Math.round(parseFloat(arg('start', '0')) * FPS))), 10);
  const lastFrame = parseInt(arg('end-frame', String(Math.round(parseFloat(arg('end', String(duration))) * FPS))), 10);
  const endFrame = Math.min(lastFrame, defaultEnd);
  fs.mkdirSync(outDir, { recursive: true });
  const contactOut = arg('contact-sheet'), proofOut = arg('style-proof'), metaOut = arg('meta-out');
  const sheetCols = 5, sheetRows = 4, cw = W, ch = H;
  let sheet = null, sheetCtx = null;
  if (contactOut) { sheet = createCanvas(sheetCols * cw, sheetRows * ch); sheetCtx = sheet.getContext('2d'); sheetCtx.fillStyle = '#0B1020'; sheetCtx.fillRect(0, 0, sheet.width, sheet.height); }
  const sheetFrames = new Set(Array.from({ length: sheetCols * sheetRows }, (_, i) => Math.floor(i * Math.max(1, endFrame - firstFrame - 1) / (sheetCols * sheetRows - 1)) + firstFrame));
  const metaStream = metaOut ? fs.createWriteStream(metaOut) : null;
  const started = Date.now();
  // Reuse one canvas/context.  Creating a new native canvas per frame caused
  // excessive memory retention in the sandbox's long renders.
  const canvas = createCanvas(W, H), ctx = canvas.getContext('2d');
  for (let frame = firstFrame; frame < endFrame; frame++) {
    const t = Math.min(frame / FPS, duration - 1 / FPS);
    ctx.clearRect(0, 0, W, H);
    const meta = renderFrame(ctx, { video, t, W, H, logoImg, cues, duration });
    fs.writeFileSync(path.join(outDir, `f_${String(frame).padStart(6, '0')}.jpg`), canvas.toBuffer('image/jpeg', { quality: 92 }));
    if (metaStream) metaStream.write(JSON.stringify(meta) + '\n');
    if (sheet && sheetFrames.has(frame)) {
      const idx = Math.min(sheetCols * sheetRows - 1, [...sheetFrames].indexOf(frame));
      sheetCtx.drawImage(canvas, (idx % sheetCols) * cw, Math.floor(idx / sheetCols) * ch);
    }
    if (proofOut && frame === firstFrame) fs.writeFileSync(proofOut, canvas.toBuffer('image/jpeg', { quality: 94 }));
    if (frame % 240 === 0) console.error(`  frame ${frame}/${endFrame} t=${t.toFixed(2)}`);
  }
  if (metaStream) metaStream.end();
  if (sheet && contactOut) fs.writeFileSync(contactOut, sheet.toBuffer('image/jpeg', { quality: 90 }));
  console.error(`rendered ${Math.max(0, endFrame - firstFrame)} frames in ${((Date.now() - started) / 1000).toFixed(1)}s -> ${outDir}`);
}

const isMain = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) await main();
