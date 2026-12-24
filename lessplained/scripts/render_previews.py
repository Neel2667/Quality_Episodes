#!/usr/bin/env python3
"""Render and encode the four Ep01 540p review previews from final assets.

This is a local review-render helper, not the cloud renderer.  It uses the same
scene graph, renderer, captions, logo, fonts, and mastered WAVs as the delivery
project.  Frames are temporary and are removed after a successful encode.
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[2]
EP = ROOT / "lessplained/episodes/ep01"
RENDER = EP / "render_project"
PREVIEWS = EP / "previews"
QC = EP / "qc"
FFPROBE = ROOT / "shared/node_modules/@ffprobe-installer/linux-x64/ffprobe"
FPS = 24


def run(cmd, cwd=None):
    return subprocess.run([str(x) for x in cmd], cwd=cwd, capture_output=True, text=True)


def probe(path: Path):
    result = run([FFPROBE, "-v", "error", "-show_streams", "-show_format", "-of", "json", path])
    if result.returncode:
        raise RuntimeError(f"ffprobe failed for {path}: {result.stderr[-1500:]}")
    return json.loads(result.stdout)


def rate(value: str) -> float:
    a, b = value.split("/")
    return float(a) / float(b) if float(b) else 0.0


def render_one(key: str, info: dict, keep_frames: bool = False):
    portrait = info["aspect"] == "9:16"
    width, height = (540, 960) if portrait else (960, 540)
    duration = float(info["duration_s"])
    total_frames = max(1, math.ceil(duration * FPS - 1e-9))
    frames = QC / "preview_frames" / key
    if frames.exists():
        shutil.rmtree(frames)
    frames.mkdir(parents=True)
    cmd = [
        "node", "render.mjs", "--shots", "visuals/visual_shots.json",
        "--video", key, "--w", width, "--h", height, "--fps", FPS,
        "--out", frames, "--logo", "brand/logo.png",
        "--font", "brand/fonts/Outfit-Black.ttf",
        "--start-frame", 0, "--end-frame", total_frames,
    ]
    if portrait:
        cmd += ["--captions", f"audio/{key}.srt"]
    rendered = run(cmd, cwd=RENDER)
    render_log = QC / f"preview_{key}_render.log"
    render_log.write_text(rendered.stdout + rendered.stderr)
    if rendered.returncode:
        raise RuntimeError(f"Renderer failed for {key}; see {render_log}")
    output = PREVIEWS / (f"{key}_preview_540x960.mp4" if portrait else "long_preview_960x540.mp4")
    temporary = output.with_suffix(".tmp.mp4")
    audio = RENDER / "audio/master" / f"{key}_master_48k.wav"
    if not audio.exists():
        raise FileNotFoundError(audio)
    encode = [
        imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-framerate", FPS,
        "-start_number", 0, "-i", frames / "f_%06d.jpg", "-i", audio,
        "-vf", "scale=in_range=full:out_range=tv,format=yuv420p",
        "-c:v", "libx264", "-preset", "medium", "-crf", 19,
        "-pix_fmt", "yuv420p", "-color_range", "tv",
        "-c:a", "aac", "-b:a", "192k", "-ar", 48000, "-ac", 2,
        "-af", f"apad=whole_dur={duration:.6f}", "-t", f"{duration:.6f}",
        "-movflags", "+faststart", temporary,
    ]
    encoded = run(encode)
    encode_log = QC / f"preview_{key}_encode.log"
    encode_log.write_text(encoded.stdout + encoded.stderr)
    if encoded.returncode:
        raise RuntimeError(f"FFmpeg failed for {key}; see {encode_log}")
    metadata = probe(temporary)
    video_stream = next((s for s in metadata["streams"] if s.get("codec_type") == "video"), None)
    audio_stream = next((s for s in metadata["streams"] if s.get("codec_type") == "audio"), None)
    actual_duration = float(metadata["format"].get("duration", 0))
    problems = []
    if not video_stream or (video_stream.get("width"), video_stream.get("height")) != (width, height):
        problems.append("dimensions")
    if not video_stream or video_stream.get("codec_name") != "h264" or video_stream.get("pix_fmt") != "yuv420p":
        problems.append("video codec/pixel format")
    if not video_stream or abs(rate(video_stream.get("avg_frame_rate", "0/0")) - FPS) > 0.01:
        problems.append("frame rate")
    if not audio_stream or audio_stream.get("codec_name") != "aac" or int(audio_stream.get("sample_rate", 0)) != 48000:
        problems.append("audio stream")
    if abs(actual_duration - duration) > 0.20:
        problems.append(f"duration {actual_duration} != {duration}")
    if problems:
        raise RuntimeError(f"Invalid {key} preview: {', '.join(problems)}")
    temporary.replace(output)
    if not keep_frames:
        shutil.rmtree(frames, ignore_errors=True)
    return {
        "path": str(output.relative_to(ROOT)),
        "width": width,
        "height": height,
        "fps": FPS,
        "duration_s": actual_duration,
        "scene_duration_s": duration,
        "frames_rendered": total_frames,
        "bytes": output.stat().st_size,
        "captions": portrait,
        "render_log": str(render_log.relative_to(ROOT)),
        "encode_log": str(encode_log.relative_to(ROOT)),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="*", choices=["long", "short_1", "short_2", "short_3"])
    parser.add_argument("--keep-frames", action="store_true")
    args = parser.parse_args()
    data = json.loads((EP / "visuals/visual_shots.json").read_text())
    selected = args.only or ["long", "short_1", "short_2", "short_3"]
    infos = {data["long"]["id"]: data["long"]}
    infos.update({item["id"]: item for item in data["shorts"]})
    PREVIEWS.mkdir(parents=True, exist_ok=True)
    QC.mkdir(parents=True, exist_ok=True)
    report_path = QC / "preview_render.json"
    report_path.write_text(json.dumps({"status": "RUNNING", "videos": {}}, indent=2))
    report = {"status": "PASS", "videos": {}, "failures": [],
              "scope": "Programmatic preview render/probe checks; not human real-time playback."}
    try:
        for key in selected:
            print(f"Rendering {key}...", flush=True)
            report["videos"][key] = render_one(key, infos[key], args.keep_frames)
            print(json.dumps(report["videos"][key]), flush=True)
    except Exception as exc:
        report["status"] = "FAIL"
        report["failures"].append(str(exc))
        report_path.write_text(json.dumps(report, indent=2))
        print(str(exc), file=sys.stderr)
        return 1
    report_path.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
