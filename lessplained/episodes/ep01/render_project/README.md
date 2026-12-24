# Lessplained Ep01 — Offline 1080p Render Project

This directory is the cloud-render entrypoint for the episode package. It uses the same `visuals/visual_shots.json` timeline as the 540p previews.

## Requirements

- Node.js 22 or compatible Node 22.x
- Python 3.11+
- FFmpeg with `libx264` and AAC on `PATH` (or set `FFMPEG` to its absolute path)
- The bundled project assets; no TTS or network asset download is needed

## Install and render

From the extracted package's top folder:

```bash
npm ci
python3 cloud_render.py --mode both --workers 4 --out-dir ./out --fps 30
```

`--mode` accepts `long`, `short`, `all`, or `both`. `--fps` accepts `30` or `60` and is forwarded to `render.mjs`. The renderer writes:

- `out/long.mp4` — 1920×1080, no burned-in subtitles
- `out/short_1.mp4`, `out/short_2.mp4`, `out/short_3.mp4` — 1080×1920 with burned-in word-highlight captions
- copied thumbnails, SRTs, and `upload-pack.md`

For a bounded local smoke test:

```bash
python3 cloud_render.py --mode both --workers 1 --out-dir ./smoke_out --fps 30 --smoke-seconds 2
```

The smoke option is only for testing; a normal run without it renders the full timelines. The delivered smoke outputs are 2.000s, 30fps, H.264 `yuv420p`, 48kHz AAC. They are not full 1080p masters.

## Offline asset contract

The entrypoint reads only project-relative paths. `node_modules` is intentionally excluded from the ZIP; `npm ci` is the only optional network step. The mastered audio and separate voice/music/SFX stems are included as lossless FLAC files. The original WAV masters remain in the repository's episode folder.

## Current delivery status

See `../AUDIT.md` and `../RUN_CHECKPOINT.md`. The package is a draft for cloud rendering, **not an approval to publish**. The audit records the current verification state and any remaining human-review, provenance, or full-master blockers. A bounded smoke render is not proof of full-length playback or verbal loop seamlessness.
