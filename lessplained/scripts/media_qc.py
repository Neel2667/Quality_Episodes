#!/usr/bin/env python3
"""Hard-fail media/audio QC for Lessplained Ep01 previews and cloud smoke outputs.

No result is inferred from a file's existence alone: ffprobe, FFmpeg filters,
EBU R128, SRT parsing, stem measurements and extracted-frame comparisons are
run and recorded.  The script exits 1 when a recorded check fails.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageChops, ImageStat

EP = Path(__file__).resolve().parents[1] / "episodes" / "ep01"
ROOT = EP.parents[2]
FFPROBE = ROOT / "shared/node_modules/@ffprobe-installer/linux-x64/ffprobe"


def ffmpeg_exe() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def run(cmd, timeout=300):
    return subprocess.run([str(x) for x in cmd], capture_output=True, text=True, timeout=timeout)


def probe(path: Path):
    result = run([FFPROBE, "-v", "error", "-show_streams", "-show_format", "-of", "json", path])
    if result.returncode:
        raise RuntimeError(f"ffprobe failed for {path}: {result.stderr[-1000:]}")
    return json.loads(result.stdout)


def rate_value(value: str) -> float:
    if not value or value == "0/0":
        return 0.0
    a, b = value.split("/")
    return float(a) / float(b) if float(b) else 0.0


def ebur128(path: Path):
    result = run([ffmpeg_exe(), "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"])
    out = {"integrated": None, "true_peak": None, "lra": None}
    lines = result.stderr.splitlines()
    for i, line in enumerate(lines):
        if "Summary:" not in line:
            continue
        for j in range(i, min(i + 18, len(lines))):
            if "I:" in lines[j] and "LUFS" in lines[j] and out["integrated"] is None:
                out["integrated"] = float(lines[j].split("I:")[1].split("LUFS")[0].strip())
            if "Peak:" in lines[j] and "dBFS" in lines[j] and out["true_peak"] is None:
                out["true_peak"] = float(lines[j].split("Peak:")[1].split("dBFS")[0].strip())
            if "LRA:" in lines[j] and "LU" in lines[j] and out["lra"] is None:
                out["lra"] = float(lines[j].split("LRA:")[1].split("LU")[0].strip())
    return out


def parse_srt(path: Path):
    cues = []
    for block in path.read_text().strip().split("\n\n"):
        lines = block.strip().splitlines()
        if len(lines) < 3:
            continue
        match = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", lines[1])
        if not match:
            continue
        v = [int(x) for x in match.groups()]
        start = v[0] * 3600 + v[1] * 60 + v[2] + v[3] / 1000
        end = v[4] * 3600 + v[5] * 60 + v[6] + v[7] / 1000
        cues.append((start, end, " ".join(lines[2:])))
    return cues


def tail_silence(path: Path):
    data, sr = sf.read(path, always_2d=True)
    peak = np.max(np.abs(data), axis=1)
    active = np.where(peak > 10 ** (-50 / 20))[0]
    return (len(data) - 1 - active[-1]) / sr if len(active) else len(data) / sr


def stem_peak(path: Path):
    data, _ = sf.read(path, always_2d=True)
    return 20 * np.log10(max(1e-9, float(np.max(np.abs(data)))))


def stem_spike_ratio(sfx_path: Path, voice_path: Path):
    sfx, sr = sf.read(sfx_path, always_2d=True)
    voice, _ = sf.read(voice_path, always_2d=True)
    n = min(len(sfx), len(voice))
    window = int(0.05 * sr)
    if n < window:
        return None, None
    sfx = sfx[:n].mean(axis=1)
    voice = voice[:n].mean(axis=1)
    count = n // window
    sfx_rms = np.sqrt(np.mean(sfx[:count * window].reshape(count, window) ** 2, axis=1))
    voice_rms = np.sqrt(np.mean(voice[:count * window].reshape(count, window) ** 2, axis=1))
    active = voice_rms > 10 ** (-45 / 20)
    if not active.any():
        return None, None
    db = 20 * np.log10(np.maximum(sfx_rms[active], 1e-9) / np.maximum(voice_rms[active], 1e-9))
    return float(db.max()), float(20 * np.log10(max(1e-9, np.sqrt(np.mean(voice ** 2)))))


def loop_mae(first: Path, last: Path):
    a = Image.open(first).convert("RGB").resize((270, 480))
    b = Image.open(last).convert("RGB").resize((270, 480))
    stat = ImageStat.Stat(ImageChops.difference(a, b))
    return float(sum(stat.mean) / 3)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--previews-dir", default=str(EP / "previews"))
    parser.add_argument("--smoke-dir", default=str(EP / "render_project/smoke_out"))
    parser.add_argument("--out", default=str(EP / "qc/media_qc.json"))
    parser.add_argument("--frames-root", default=str(EP / "qc/loop_frames"))
    parser.add_argument("--skip-video", action="store_true")
    args = parser.parse_args()
    previews = Path(args.previews_dir)
    smoke = Path(args.smoke_dir)
    frames_root = Path(args.frames_root)
    failures = []
    report = {"status": "PASS", "failures": [], "videos": {}, "audio": {}, "srt": {},
              "caption_timing": {}, "loops": {}}

    def fail(code, message):
        failures.append({"code": code, "message": message})

    shot_data = json.loads((EP / "visuals/visual_shots.json").read_text())
    long_info = shot_data["long"]
    if not 570.0 <= float(long_info["duration_s"]) <= 630.0:
        fail("long_duration", f"long: outside 570–630s: {long_info['duration_s']}")
    if not 12.0 <= float(long_info.get("endcard_duration_s", 0)) <= 16.0:
        fail("long_endcard", f"long: endcard outside 12–16s: {long_info.get('endcard_duration_s')}")
    videos = [("long", previews / "long_preview_960x540.mp4", 960, 540, 24,
               float(shot_data["long"]["duration_s"]))]
    for item in shot_data["shorts"]:
        key = item["id"]
        videos.append((key, previews / f"{key}_preview_540x960.mp4", 540, 960, 24, item["duration_s"]))
    if not args.skip_video:
        for key, path, W, H, fps, expected_duration in videos:
            entry = {"path": str(path)}
            report["videos"][key] = entry
            if not path.exists() or path.stat().st_size < 500_000:
                fail("preview_missing_or_small", f"{key}: missing or <500KB")
                continue
            info = probe(path)
            vs = next((s for s in info["streams"] if s.get("codec_type") == "video"), None)
            au = next((s for s in info["streams"] if s.get("codec_type") == "audio"), None)
            duration = float(info["format"].get("duration", 0))
            entry.update({"width": vs.get("width") if vs else None, "height": vs.get("height") if vs else None,
                          "fps": rate_value(vs.get("avg_frame_rate", "0/0")) if vs else None,
                          "duration": duration, "bytes": path.stat().st_size})
            if not vs or (vs.get("width"), vs.get("height")) != (W, H):
                fail("dimensions", f"{key}: expected {W}x{H}")
            if not vs or vs.get("codec_name") != "h264" or vs.get("pix_fmt") != "yuv420p":
                fail("video_codec", f"{key}: expected H.264/yuv420p")
            if not vs or abs(entry["fps"] - fps) > 0.01:
                fail("fps", f"{key}: expected {fps}, got {entry['fps']}")
            if abs(duration - expected_duration) > 0.20:
                fail("duration", f"{key}: expected {expected_duration}, got {duration}")
            if not au or au.get("codec_name") != "aac" or int(au.get("sample_rate", 0)) != 48000:
                fail("audio_stream", f"{key}: expected 48kHz AAC")
            for filter_name, pattern in [("freezedetect", "freeze_start"), ("blackdetect", "black_start")]:
                vf = "freezedetect=n=0.003:d=0.5" if filter_name == "freezedetect" else "blackdetect=d=0.10:pix_th=0.10"
                result = run([ffmpeg_exe(), "-i", path, "-vf", vf, "-an", "-f", "null", "-"], timeout=600)
                events = result.stderr.count(pattern)
                entry[filter_name + "_events"] = events
                if events:
                    fail(filter_name, f"{key}: {events} events")
        # Cloud smoke outputs are checked independently of the previews.
        for key, W, H in [("long", 1920, 1080), ("short_1", 1080, 1920), ("short_2", 1080, 1920), ("short_3", 1080, 1920)]:
            path = smoke / f"{key}.mp4"
            if not path.exists():
                fail("smoke_missing", str(path))
                continue
            info = probe(path)
            vs = next((s for s in info["streams"] if s.get("codec_type") == "video"), None)
            duration = float(info["format"].get("duration", 0))
            fps = rate_value(vs.get("avg_frame_rate", "0/0")) if vs else 0
            report["videos"][key + "_smoke"] = {"path": str(path), "width": vs.get("width") if vs else None,
                "height": vs.get("height") if vs else None, "fps": fps, "duration": duration}
            if not vs or (vs.get("width"), vs.get("height")) != (W, H) or duration < 2.0 or fps <= 0:
                fail("smoke_invalid", f"{key}: invalid 1080p smoke output")

    # Master and stem measurements.
    for key in ["long", "short_1", "short_2", "short_3"]:
        master = EP / f"audio/master/{key}_master_48k.wav"
        loud = ebur128(master)
        report["audio"][key] = {"master": str(master), "ebur128": loud}
        if loud["integrated"] is None or not (-15.0 <= loud["integrated"] <= -14.0):
            fail("loudness", f"{key}: {loud}")
        if loud["true_peak"] is None or loud["true_peak"] > -1.0:
            fail("true_peak", f"{key}: {loud}")
        sfx = EP / ("audio/sfx/long_sfx_final_48k.wav" if key == "long" else f"audio/sfx/{key}_sfx_48k.wav")
        voice = EP / ("audio/voice/long_voice_final_48k.wav" if key == "long" else f"audio/voice/{key}_voice_norm_48k.wav")
        peak = stem_peak(sfx)
        spike, voice_rms = stem_spike_ratio(sfx, voice)
        tail = tail_silence(master)
        report["audio"][key].update({"sfx_peak_dbfs": peak, "sfx_to_voice_50ms_max_db": spike,
                                     "voice_rms_dbfs": voice_rms, "tail_silence_s": tail})
        if peak > -14.0:
            fail("sfx_peak", f"{key}: {peak}")
        if spike is not None and spike > 12.0:
            fail("sfx_spike", f"{key}: {spike} dB above voice RMS")
        if key != "long" and tail > 0.15:
            fail("short_tail", f"{key}: {tail}")

    for key in ["long", "short_1", "short_2", "short_3"]:
        path = EP / f"audio/{key}.srt"
        cues = parse_srt(path)
        report["srt"][key] = {"cues": len(cues), "path": str(path)}
        if len(cues) < 3:
            fail("srt_cues", f"{key}: only {len(cues)}")
        previous_end = -1
        for start, end, text in cues:
            if end <= start or not text.strip() or start < previous_end - 0.05:
                fail("srt_timing", f"{key}: invalid cue {start}->{end}")
            previous_end = end

        # Do not accept an ordered but stale SRT.  Compare it with the cue
        # timing written by the synthesis pass and the actual PCM WAV length.
        timing_path = EP / "qc" / f"{key}_caption_timing.json"
        timing_report = {"path": str(timing_path)}
        report["caption_timing"][key] = timing_report
        if not timing_path.exists():
            fail("caption_timing_missing", f"{key}: missing {timing_path}")
            continue
        timing = json.loads(timing_path.read_text())
        timing_cues = timing.get("cues", [])
        timing_report.update({
            "cue_count": len(timing_cues),
            "source_sha256": timing.get("source_sha256"),
            "synthesis_sha256": timing.get("synthesis_sha256"),
            "alignment_scope": "cue-level PCM timing; not word-level/Whisper alignment",
        })
        if not timing.get("synthesis_sha256"):
            fail("stale_caption_timing", f"{key}: synthesis cache key is missing")
        if len(timing_cues) != len(cues):
            fail("caption_count_mismatch", f"{key}: SRT {len(cues)} vs timing {len(timing_cues)}")
        voice_path = EP / f"audio/voice/{key}_voice_48k.wav"
        try:
            info = sf.info(str(voice_path))
            wav_duration = info.frames / info.samplerate
            timing_report["wav_duration_s"] = round(wav_duration, 6)
            if abs(wav_duration - float(timing.get("duration_s", -1))) > 0.00002:
                fail("caption_wav_duration", f"{key}: WAV {wav_duration} vs timing {timing.get('duration_s')}")
        except Exception as exc:
            fail("caption_wav_missing", f"{key}: {exc}")
            continue
        max_start_delta = 0.0
        max_end_delta = 0.0
        for i, (start, end, text) in enumerate(cues):
            if i >= len(timing_cues):
                break
            expected = timing_cues[i]
            max_start_delta = max(max_start_delta, abs(start - float(expected["start"])))
            max_end_delta = max(max_end_delta, abs(end - float(expected["end"])))
            if text != expected.get("display"):
                fail("caption_text_mismatch", f"{key}: cue {i + 1} text differs from timing JSON")
            if i + 1 < len(cues) and i + 1 < len(timing_cues):
                expected_gap = (float(expected.get("pause_after", 0.0))
                                if float(expected.get("pause_after", 0.0)) > 0
                                else float(timing.get("synthesis_parameters", {}).get("inter_cue_pause", 0.0)))
                actual_gap = float(cues[i + 1][0]) - end
                if abs(actual_gap - expected_gap) > 0.002:
                    fail("caption_pause_mismatch", f"{key}: cue {i + 1} gap {actual_gap:.4f} vs {expected_gap:.4f}")
        timing_report["max_srt_start_delta_s"] = round(max_start_delta, 6)
        timing_report["max_srt_end_delta_s"] = round(max_end_delta, 6)
        if max_start_delta > 0.0011 or max_end_delta > 0.0011:
            fail("caption_timing_mismatch", f"{key}: SRT differs from cue timing by >1.1ms")
        if timing_cues:
            expected_tail = float(timing_cues[-1].get("pause_after", 0.0))
            actual_tail = wav_duration - float(timing_cues[-1]["end"])
            timing_report["voice_tail_after_last_cue_s"] = round(actual_tail, 6)
            if abs(actual_tail - expected_tail) > 0.002:
                fail("caption_tail_mismatch", f"{key}: tail {actual_tail:.4f} vs {expected_tail:.4f}")

    if not args.skip_video:
        for item in shot_data["shorts"]:
            key = item["id"]
            preview = previews / f"{key}_preview_540x960.mp4"
            folder = frames_root / key
            folder.mkdir(parents=True, exist_ok=True)
            first = folder / "first.jpg"
            last = folder / "last.jpg"
            if preview.exists():
                # Extract the actual encoded boundary frames, not source frames
                # from a temporary render directory.
                run([ffmpeg_exe(), "-y", "-i", preview, "-frames:v", "1", "-update", "1", first], timeout=120)
                # Seeking to the exact final frame can produce no packet after
                # container rounding; a 100 ms EOF seek reliably extracts the
                # last encoded frame for the loop comparison.
                run([ffmpeg_exe(), "-y", "-sseof", "-0.10", "-i", preview, "-frames:v", "1", "-update", "1", last], timeout=120)
            if first.exists() and last.exists():
                mae = loop_mae(first, last)
                report["loops"][key] = {"first": str(first), "last": str(last), "mean_abs_pixel_difference_0_255": mae}
                if mae > 35.0:
                    fail("loop_match", f"{key}: MAE {mae}")
            else:
                fail("loop_frames_missing", key)
        # The three Shorts must not be duplicate timelines or duplicate scripts.
        signatures = []
        for item in shot_data["shorts"]:
            signatures.append([(s["world"], s["hero"]) for s in item["scenes"]])
        if len({json.dumps(s) for s in signatures}) != 3:
            fail("short_differentiation", "Short scene signatures are not distinct")

    report["status"] = "FAIL" if failures else "PASS"
    report["failures"] = failures
    report["scope"] = ("Programmatic media QC and cue-level SRT/WAV consistency; "
                       "not word-level alignment or human real-time watching/listening.")
    Path(args.out).write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
