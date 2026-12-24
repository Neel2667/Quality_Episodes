#!/usr/bin/env node
/** Hard-fail structural and geometry QC for the Lessplained scene graph.
 * This is metadata/geometry QC, not a claim of human real-time playback.
 */
import fs from 'node:fs';
import path from 'node:path';

function arg(name, def) { const i = process.argv.indexOf(`--${name}`); return i >= 0 ? process.argv[i + 1] : def; }
const shotsPath = arg('shots', 'visuals/visual_shots.json');
const proofRoot = arg('proof-root', 'visuals/proofs');
const outPath = arg('out', 'qc/layout_qc.json');
const data = JSON.parse(fs.readFileSync(shotsPath, 'utf8'));
const failures = [];
const checks = {};
function fail(code, message) { failures.push({ code, message }); }
function near(a, b, tolerance = 0.02) { return Math.abs(a - b) <= tolerance; }
function overlap(a, b) {
  const x = Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x));
  const y = Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
  return x * y;
}
function checkBox(box, W, H, label, safe = null) {
  if (!box) return;
  for (const k of ['x', 'y', 'w', 'h']) if (!Number.isFinite(box[k])) fail('invalid_box', `${label}: non-finite ${k}`);
  if (box.x < -1 || box.y < -1 || box.x + box.w > W + 1 || box.y + box.h > H + 1)
    fail('clipped_box', `${label}: ${JSON.stringify(box)} outside ${W}x${H}`);
  if (safe) {
    if (box.x < safe.x0 * W - 1 || box.y < safe.y0 * H - 1 ||
        box.x + box.w > safe.x1 * W + 1 || box.y + box.h > safe.y1 * H + 1)
      fail('unsafe_box', `${label}: ${JSON.stringify(box)} outside normalized safe zone`);
  }
}

for (const video of [data.long, ...data.shorts]) {
  const id = video.id, portrait = video.aspect === '9:16';
  const W = portrait ? 1080 : 1920, H = portrait ? 1920 : 1080;
  const vFailStart = failures.length;
  if (!(video.duration_s > 0)) fail('duration', `${id}: invalid duration`);
  if (id === 'long' && (video.scenes.length < 25 || video.scenes.length > 40)) fail('scene_count', `${id}: ${video.scenes.length}`);
  if (id !== 'long' && (video.scenes.length < 6 || video.scenes.length > 10)) fail('scene_count', `${id}: ${video.scenes.length}`);
  let previous = 0;
  const painters = new Map();
  for (const scene of video.scenes) {
    painters.set(scene.painter, (painters.get(scene.painter) || 0) + 1);
    if (!near(scene.t0, previous)) fail('timeline_gap', `${id}/${scene.id}: t0 ${scene.t0}, expected ${previous}`);
    previous = scene.t0 + scene.duration;
    if (!(scene.duration > 0)) fail('scene_duration', `${id}/${scene.id}`);
    if (!scene.shots?.length) fail('missing_subshots', `${id}/${scene.id}`);
    let shotPrevious = scene.t0;
    for (const shot of scene.shots) {
      if (!near(shot.t0, shotPrevious)) fail('subshot_gap', `${id}/${shot.id}: ${shot.t0} != ${shotPrevious}`);
      shotPrevious = shot.t0 + shot.duration;
      if (shot.duration > 8.01) fail('subshot_too_long', `${id}/${shot.id}: ${shot.duration}`);
      if (shot.duration < 2.9) fail('subshot_too_short', `${id}/${shot.id}: ${shot.duration}`);
    }
    if (!near(shotPrevious, scene.t0 + scene.duration)) fail('subshot_timeline', `${id}/${scene.id}: shots do not fill scene`);
    if (scene.duration >= 12 && new Set(scene.shots.map(s => s.composition)).size < 2)
      fail('fake_subshots', `${id}/${scene.id}: compositions do not change`);
    for (const label of scene.labels || []) {
      if (label.text.trim().split(/\s+/).length > 4) fail('label_too_long', `${id}/${scene.id}: ${label.text}`);
    }
  }
  if (!near(previous, video.duration_s)) fail('timeline_end', `${id}: ends ${previous}, expected ${video.duration_s}`);
  for (const [painter, count] of painters) if (count > 2) fail('painter_reuse', `${id}: ${painter} used ${count}`);
  checks[id] = { scenes: video.scenes.length, duration_s: video.duration_s,
    max_subshot_s: Math.max(...video.scenes.flatMap(s => s.shots.map(x => x.duration))),
    painters: painters.size, timeline_end_s: previous };

  const metadataPath = path.join(proofRoot, `${id}_1080p`, 'metadata.json');
  if (!fs.existsSync(metadataPath)) { fail('missing_proof_metadata', metadataPath); continue; }
  const metadata = JSON.parse(fs.readFileSync(metadataPath, 'utf8'));
  let minHeroSpan = Infinity, logoFrames = 0, captionFrames = 0;
  for (const m of metadata) {
    minHeroSpan = Math.min(minHeroSpan, m.heroSpan);
    if (m.heroSpan < 0.55) fail('hero_span', `${id}/${m.scene}/${m.shot}: ${m.heroSpan}`);
    if (!m.logoBox) fail('missing_logo', `${id}/${m.scene}/${m.shot}`); else logoFrames++;
    checkBox(m.heroBox, W, H, `${id}/${m.scene}/${m.shot}/hero`);
    checkBox(m.logoBox, W, H, `${id}/${m.scene}/${m.shot}/logo`);
    const labels = m.labelBoxes || [];
    for (const box of labels) {
      checkBox(box, W, H, `${id}/${m.scene}/${m.shot}/label`, portrait ?
        { x0: 0.08, y0: 0.10, x1: 0.88, y1: 0.66 } : { x0: 0.05, y0: 0.05, x1: 0.95, y1: 0.94 });
      if (box.text.trim().split(/\s+/).length > 4) fail('label_words', `${id}: ${box.text}`);
    }
    for (let i = 0; i < labels.length; i++) {
      if (m.logoBox && overlap(labels[i], m.logoBox) > 1) fail('logo_label_collision', `${id}/${m.scene}/${m.shot}`);
      for (let j = i + 1; j < labels.length; j++) if (overlap(labels[i], labels[j]) > 1)
        fail('label_collision', `${id}/${m.scene}/${m.shot}`);
    }
    if (m.captionBox) {
      captionFrames++;
      const b = m.captionBox;
      checkBox(b, W, H, `${id}/${m.scene}/${m.shot}/caption`, { x0: 0.04, y0: 0.74, x1: 0.82, y1: 0.82 });
      if (b.text.trim().split(/\s+/).length > 3) fail('caption_group_words', `${id}: ${b.text}`);
    }
    if (m.endBadgeBox) checkBox(m.endBadgeBox, W, H, `${id}/${m.scene}/${m.shot}/end_badge`, { x0: 0.08, y0: 0.10, x1: 0.88, y1: 0.66 });
    if (m.subscribeBox) {
      if (portrait || m.t < 250 || m.t >= 295) fail('subscribe_window', `${id}/${m.scene}: ${m.t}`);
      checkBox(m.subscribeBox, W, H, `${id}/${m.scene}/${m.shot}/subscribe`);
    }
  }
  checks[id].proof_frames = metadata.length;
  checks[id].min_hero_span = minHeroSpan;
  checks[id].logo_frames = logoFrames;
  checks[id].caption_frames = captionFrames;
  if (logoFrames !== metadata.length) fail('logo_coverage', `${id}: ${logoFrames}/${metadata.length}`);
  checks[id].new_failures = failures.length - vFailStart;
}

const coverage = JSON.parse(fs.readFileSync(path.join(path.dirname(shotsPath), 'visual_coverage.json'), 'utf8'));
for (const [id, values] of Object.entries(coverage)) {
  const illustrated = values.illustrated_scene || 0, text = values.text_dominant || 0;
  if (illustrated < 0.70) fail('image_coverage', `${id}: illustrated_scene=${illustrated}`);
  if (text > 0.05) fail('text_coverage', `${id}: text_dominant=${text}`);
}
checks.coverage = coverage;
const report = {
  status: failures.length ? 'FAIL' : 'PASS',
  failures,
  checks,
  scope: 'Programmatic scene-graph and rendered-still geometry metadata only; not human real-time playback.',
  human_watch: false,
};
fs.mkdirSync(path.dirname(outPath), { recursive: true });
fs.writeFileSync(outPath, JSON.stringify(report, null, 2));
console.log(JSON.stringify(report, null, 2));
process.exit(failures.length ? 1 : 0);
