#!/usr/bin/env python3
"""Offline 1080p renderer for the Lessplained Ep01 delivery project.

Run from the extracted project root (or invoke this file by path):
  python3 cloud_render.py --mode both --workers 4 --out-dir ./out --fps 30

The project must contain render.mjs, package.json, visuals/visual_shots.json,
brand assets, mastered audio, SRTs, thumbnails and upload-pack.md.  node_modules
may be installed with `npm ci`; no TTS, network asset download, or /tmp state is
used by this entrypoint.  FFmpeg and Node are expected on the render machine.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def run(cmd, **kwargs):
    return subprocess.run(cmd, cwd=ROOT, text=True, **kwargs)


def audio_for(video: str) -> Path:
    folder = ROOT / "audio" / "master"
    candidates = [folder / f"{video}_master_48k.flac", folder / f"{video}_master_48k.wav",
                  folder / f"{video}.flac", folder / f"{video}.wav"]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(f"No mastered audio for {video}; looked in {folder}")


def ffmpeg_exe() -> str:
    return os.environ.get("FFMPEG") or shutil.which("ffmpeg") or "ffmpeg"


def node_exe() -> str:
    return os.environ.get("NODE") or shutil.which("node") or "node"


def render_one(video: dict, fps: int, workers: int, out_dir: Path, node: str, max_seconds: float = 0):
    video_id = video["id"]
    portrait = video["aspect"] == "9:16"
    W, H = (1080, 1920) if portrait else (1920, 1080)
    source_duration = float(video["duration_s"])
    duration = min(source_duration, max_seconds) if max_seconds > 0 else source_duration
    total_frames = math.ceil(duration * fps - 1e-9)
    frames = out_dir / ".frames" / video_id
    if frames.exists():
        shutil.rmtree(frames)
    frames.mkdir(parents=True)
    log_dir = out_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    worker_count = max(1, min(workers, total_frames))
    bounds = []
    for i in range(worker_count):
        a = total_frames * i // worker_count
        b = total_frames * (i + 1) // worker_count
        if b > a:
            bounds.append((a, b))
    processes = []
    logs = []
    for i, (a, b) in enumerate(bounds):
        cmd = [node, "render.mjs", "--shots", "visuals/visual_shots.json",
               "--video", video_id, "--w", str(W), "--h", str(H), "--fps", str(fps),
               "--out", str(frames), "--logo", "brand/logo.png",
               "--font", "brand/fonts/Outfit-Black.ttf",
               "--start-frame", str(a), "--end-frame", str(b)]
        if portrait:
            cmd += ["--captions", f"audio/{video_id}.srt"]
        log_path = log_dir / f"{video_id}_worker_{i}.log"
        log = log_path.open("w")
        logs.append(log)
        processes.append((subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT), cmd, log_path))
    failed = []
    for process, cmd, log_path in processes:
        code = process.wait()
        if code:
            failed.append((cmd, log_path))
    for log in logs:
        log.close()
    if failed:
        raise RuntimeError(f"Renderer failed for {video_id}: {failed}")
    expected = [frames / f"f_{i:06d}.jpg" for i in range(total_frames)]
    missing = [str(p) for p in expected if not p.exists() or p.stat().st_size == 0]
    if missing:
        raise RuntimeError(f"Missing/empty frames for {video_id}: {missing[:5]} ({len(missing)} total)")
    output = out_dir / f"{video_id}.mp4"
    audio = audio_for(video_id)
    cmd = [ffmpeg_exe(), "-y", "-framerate", str(fps), "-start_number", "0",
           "-i", str(frames / "f_%06d.jpg"), "-i", str(audio),
           "-vf", "scale=in_range=full:out_range=tv,format=yuv420p",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-color_range", "tv",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
           "-af", f"apad=whole_dur={duration:.6f}", "-t", f"{duration:.6f}",
           "-movflags", "+faststart", str(output)]
    result = run(cmd, capture_output=True)
    if result.returncode:
        raise RuntimeError(f"FFmpeg failed for {video_id}: {result.stderr[-4000:]}")
    # Keep the frames only while debugging; the delivery ZIP never includes them.
    shutil.rmtree(frames)
    print(f"{video_id}: {output} ({W}x{H}, {fps}fps, {duration:.3f}s)", flush=True)


def copy_delivery(out_dir: Path):
    (out_dir / "thumbs").mkdir(parents=True, exist_ok=True)
    for source in sorted((ROOT / "thumbs").glob("*.jpg")):
        shutil.copy2(source, out_dir / "thumbs" / source.name)
    for source in sorted((ROOT / "audio").glob("*.srt")):
        shutil.copy2(source, out_dir / source.name)
    upload = ROOT / "upload-pack.md"
    if upload.exists():
        shutil.copy2(upload, out_dir / "upload-pack.md")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["long", "short", "all", "both"], default="both")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out-dir", default="./out")
    parser.add_argument("--fps", type=int, choices=[30, 60], default=30)
    parser.add_argument("--smoke-seconds", type=float, default=0,
                        help="Optional bounded dry run; 0 means full-length render")
    args = parser.parse_args()
    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    data = json.loads((ROOT / "visuals" / "visual_shots.json").read_text())
    if args.mode == "long":
        videos = [data["long"]]
    elif args.mode == "short":
        videos = data["shorts"]
    else:
        videos = [data["long"], *data["shorts"]]
    node = node_exe()
    for video in videos:
        render_one(video, args.fps, args.workers, out_dir, node, args.smoke_seconds)
    copy_delivery(out_dir)
    print(f"Cloud render complete: {out_dir}", flush=True)


if __name__ == "__main__":
    main()
