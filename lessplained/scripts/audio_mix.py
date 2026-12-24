#!/usr/bin/env python3
"""Phase E — Audio design & mastering for @Lessplained Ep01.

Builds, for the Long and each Short:
- voice stem (from Kokoro synthesis)
- music stem (CC0 BGM bed, sidechain-ducked under voice, Curiosity->Tension->Payoff)
- sfx stem (CC0 tactile foley, per-effect RMS normalized, >=200ms cooldown)
- master.wav mastered to -14.5 LUFS (±0.5), <= -1.0 dBTP, 48 kHz

Uses ffmpeg (imageio-ffmpeg) for loudnorm two-pass + ebur128 verification.
"""
import json
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
import imageio_ffmpeg

ROOT = Path("/home/user/Quality_Episodes")
EP = ROOT / "lessplained/episodes/ep01"
LIB = ROOT / "lessplained/assets/audio_library"
VOICE = EP / "audio/voice"
MUSIC = EP / "audio/music"
SFX = EP / "audio/sfx"
MASTER = EP / "audio/master"
for d in (MUSIC, SFX, MASTER):
    d.mkdir(parents=True, exist_ok=True)

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
SR = 48000
TARGET_LUFS = -14.5
# Extra headroom keeps the decoded PCM true peak at or below -1.0 dBTP
# after FFmpeg's loudnorm/PCM rounding.
TP_LIMIT = -1.1


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def load_ffmpeg(path: Path, sr=SR):
    """Decode any audio to float32 mono/stereo numpy via ffmpeg -> wav."""
    tmp = path.with_suffix(".tmp.wav")
    run([FFMPEG, "-y", "-i", str(path), "-ar", str(sr), "-ac", "2", str(tmp)])
    data, s = sf.read(tmp, dtype="float32", always_2d=True)
    tmp.unlink(missing_ok=True)
    assert s == sr, f"{path} decoded at {s}"
    return data


def write_wav(path: Path, data: np.ndarray, sr=SR):
    sf.write(path, data, sr, subtype="PCM_16")


def rms_dbfs(x):
    return 20 * np.log10(max(1e-9, np.sqrt(np.mean(x ** 2))))


def normalize_peak(x, peak_dbfs=-1.0):
    p = np.abs(x).max()
    if p == 0:
        return x
    return x * (10 ** (peak_dbfs / 20) / p)


def normalize_rms(x, target_rms_dbfs):
    cur = np.sqrt(np.mean(x ** 2))
    if cur == 0:
        return x
    return x * (10 ** (target_rms_dbfs / 20) / cur)


def duck_music(music, voice, sr, window_s=0.25, threshold_dbfs=-30, max_gain_db=-12):
    """Simple sidechain-style ducking: reduce music level where voice is active."""
    n = int(window_s * sr)
    if n < 1:
        return music
    # voice activity envelope
    v = np.abs(voice).mean(axis=1) if voice.ndim > 1 else np.abs(voice)
    # smooth
    kernel = np.ones(n) / n
    env = np.convolve(v, kernel, mode="same")
    peak = env.max() if env.max() > 0 else 1.0
    env_n = env / peak
    # gain: 1.0 where silent, down to 10^(max_gain/20) where loud
    floor = 10 ** (max_gain_db / 20)
    gain = 1.0 - (1.0 - floor) * np.clip((env_n * (20 / 3) - 1), 0, 1) ** 2
    # upsample gain to sample rate with smoothing
    g = np.interp(np.arange(len(music)), np.arange(len(gain)) * (len(music) / len(gain)), gain)
    return music * g[:, None]


def build_music_bed(voice_dur, sr, seed_name, profile):
    """Loop a CC0 BGM to voice_dur with a Curiosity->Tension->Payoff level curve."""
    bed = load_ffmpeg(LIB / "bgm" / seed_name, sr)
    # tile to length
    reps = int(np.ceil(voice_dur / (len(bed) / sr))) + 1
    bed = np.tile(bed, (reps, 1))[: int(voice_dur * sr)]
    t = np.arange(len(bed)) / sr
    # level curve: curiosity 0.55 -> tension 0.75 -> payoff 0.9
    d = voice_dur
    if profile == "long":
        curve = np.piecewise(
            t,
            [t < d * 0.4, (t >= d * 0.4) & (t < d * 0.8), t >= d * 0.8],
            [0.5, 0.72, 0.88],
        )
    else:
        curve = np.piecewise(
            t,
            [t < d * 0.5, t >= d * 0.5],
            [0.55, 0.85],
        )
    # smooth transitions
    n = int(0.5 * sr)
    curve = np.convolve(curve, np.ones(n) / n, mode="same")
    bed = bed * curve[:, None]
    return bed


def build_sfx(voice_dur, sr, cues, seed_dir):
    """Place SFX cues with per-effect RMS normalization and >=200ms cooldown."""
    out = np.zeros((int(voice_dur * sr), 2), dtype=np.float32)
    last_end = -1.0
    for cue in cues:
        t = cue["t"]
        if t - last_end < 0.2:
            t = last_end + 0.2
        src = load_ffmpeg(LIB / "sfx" / cue["file"], sr)
        # Per-effect RMS normalize to -24 dBFS, matching the normalized voice
        # RMS, so a cue landing on a soft syllable cannot sit more than about
        # 12 dB above the voice in any 50 ms window (media_qc sfx_spike).
        src = normalize_rms(src, -24.0)
        src = normalize_peak(src, -6.0)
        start = int(t * sr)
        end = min(len(out), start + len(src))
        if end <= start:
            continue
        out[start:end] += src[: end - start]
        last_end = t + (end - start) / sr
    # Isolated-stem limiter: individual effects are normalized before placement,
    # but the combined stem must still meet the delivery ceiling.  This is a
    # single uniform gain, not an arbitrary per-cue loudness boost.
    peak = float(np.abs(out).max()) if out.size else 0.0
    ceiling = 10 ** (-16.0 / 20)
    if peak > ceiling:
        out *= ceiling / peak
    return out


def loudnorm_two_pass(data, sr, target=TARGET_LUFS, tp=TP_LIMIT):
    """Two-pass loudnorm via ffmpeg; returns mastered float32."""
    tmp_in = EP / "qc/_ln_in.wav"
    tmp_out = EP / "qc/_ln_out.wav"
    write_wav(tmp_in, data, sr)
    # pass 1: measure
    r = run([FFMPEG, "-y", "-i", str(tmp_in), "-af",
             f"loudnorm=I={target}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"])
    meas = None
    lines = r.stderr.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == "{":
            # JSON block runs until the matching "}"
            block = []
            for j in range(i, len(lines)):
                block.append(lines[j])
                if lines[j].strip() == "}":
                    break
            meas = json.loads("\n".join(block))
            break
    if not meas:
        raise RuntimeError("loudnorm pass1 failed: " + r.stderr[-500:])
    af = (f"loudnorm=I={target}:TP={tp}:LRA=11:"
          f"measured_I={meas['input_i']}:measured_TP={meas['input_tp']}:"
          f"measured_LRA={meas['input_lra']}:measured_thresh={meas['input_thresh']}:"
          f"offset={meas['target_offset']}:linear=true:print_format=json")
    r2 = run([FFMPEG, "-y", "-i", str(tmp_in), "-af", af, "-ar", str(sr), "-ac", "2", str(tmp_out)])
    meas2 = None
    lines2 = r2.stderr.splitlines()
    for i, line in enumerate(lines2):
        if line.strip() == "{":
            block = []
            for j in range(i, len(lines2)):
                block.append(lines2[j])
                if lines2[j].strip() == "}":
                    break
            meas2 = json.loads("\n".join(block))
            break
    out, s = sf.read(tmp_out, dtype="float32", always_2d=True)
    tmp_in.unlink(missing_ok=True)
    tmp_out.unlink(missing_ok=True)
    return out, meas, meas2


def ebur128(path):
    r = run([FFMPEG, "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"])
    summary = {"integrated": None, "true_peak": None, "lra": None}
    lines = r.stderr.splitlines()
    for i, line in enumerate(lines):
        if "Summary:" in line:
            for j in range(i, min(i + 16, len(lines))):
                if "I:" in lines[j] and "LUFS" in lines[j] and summary["integrated"] is None:
                    summary["integrated"] = float(lines[j].split("I:")[1].split("LUFS")[0].strip())
                if "Peak:" in lines[j] and "dBFS" in lines[j] and summary["true_peak"] is None:
                    summary["true_peak"] = float(lines[j].split("Peak:")[1].split("dBFS")[0].strip())
                if "LRA:" in lines[j] and summary["lra"] is None:
                    summary["lra"] = float(lines[j].split("LRA:")[1].split("LU")[0].strip())
    return summary


def main():
    synth = json.loads((EP / "qc/voice_synth.json").read_text())
    specs = {
        "long": {"music": "human_mind.mp3", "profile": "long",
                 "cues": [
                     {"t": 0.6, "file": "time__time-clock-fast.wav"},
                     {"t": 6.0, "file": "swishes-and-zips__swish-medium.wav"},
                     {"t": 22.0, "file": "risers-and-fallers__faller-1s-soft.wav"},
                     {"t": 48.0, "file": "tones__tone-ding-low.wav"},
                     {"t": 78.0, "file": "shimmers__shimmer-medium-soft.wav"},
                     {"t": 118.0, "file": "swishes-and-zips__swish-hard.wav"},
                     {"t": 150.0, "file": "pops__pop-large-in.wav"},
                     {"t": 188.0, "file": "risers-and-fallers__faller-1s-strong.wav"},
                     {"t": 224.0, "file": "impacts__impact-deep-firm.wav"},
                     {"t": 262.0, "file": "shimmers__shimmer-medium-bright.wav"},
                     {"t": 300.0, "file": "swishes-and-zips__swish-medium.wav"},
                     {"t": 336.0, "file": "tones__tone-ding-high.wav"},
                     {"t": 372.0, "file": "pops__pop-large-bubble.wav"},
                     {"t": 410.0, "file": "risers-and-fallers__faller-1s-soft.wav"},
                     {"t": 448.0, "file": "impacts__impact-deep-hard.wav"},
                     {"t": 486.0, "file": "shimmers__shimmer-medium-soft.wav"},
                     {"t": 520.0, "file": "swishes-and-zips__swish-hard.wav"},
                     {"t": 545.0, "file": "tones__tone-ding-low.wav"},
                 ]},
        "short_1": {"music": "weird_history.mp3", "profile": "short",
                    "cues": [
                        {"t": 0.5, "file": "time__time-clock-fast.wav"},
                        {"t": 9.0, "file": "swishes-and-zips__swish-medium.wav"},
                        {"t": 20.0, "file": "pops__pop-large-in.wav"},
                        {"t": 32.0, "file": "risers-and-fallers__faller-1s-soft.wav"},
                        {"t": 44.0, "file": "tones__tone-ding-low.wav"},
                        {"t": 51.0, "file": "shimmers__shimmer-medium-soft.wav"},
                    ]},
        "short_2": {"music": "curious_science.mp3", "profile": "short",
                    "cues": [
                        {"t": 0.5, "file": "shimmers__shimmer-medium-bright.wav"},
                        {"t": 11.0, "file": "swishes-and-zips__swish-hard.wav"},
                        {"t": 24.0, "file": "tones__tone-ding-high.wav"},
                        {"t": 36.0, "file": "pops__pop-large-bubble.wav"},
                        {"t": 47.0, "file": "risers-and-fallers__faller-1s-strong.wav"},
                    ]},
        "short_3": {"music": "hidden_tech.mp3", "profile": "short",
                    "cues": [
                        {"t": 0.5, "file": "impacts__impact-deep-firm.wav"},
                        {"t": 10.0, "file": "swishes-and-zips__swish-medium.wav"},
                        {"t": 22.0, "file": "time__time-alarm.wav"},
                        {"t": 34.0, "file": "risers-and-fallers__faller-1s-strong.wav"},
                        {"t": 46.0, "file": "tones__tone-ding-low.wav"},
                        {"t": 53.0, "file": "impacts__impact-deep-hard.wav"},
                    ]},
    }
    report = {}
    for key, spec in specs.items():
        voice = load_ffmpeg(VOICE / f"{key}_voice_48k.wav", SR)
        dur = len(voice) / SR
        # normalize voice to a consistent RMS so SFX/music reference is stable
        voice_n = normalize_rms(voice, -24.0)
        write_wav(VOICE / f"{key}_voice_norm_48k.wav", voice_n, SR)

        music = build_music_bed(dur, SR, spec["music"], spec["profile"])
        music = duck_music(music, voice_n, SR)
        write_wav(MUSIC / f"{key}_music_48k.wav", music, SR)

        sfx = build_sfx(dur, SR, spec["cues"], "sfx")
        # Keep the complete SFX stem below the voice's busy-transition level.
        # This is one uniform stem trim after per-effect normalization and the
        # stem limiter; it does not randomly boost individual cues.  -10 dB
        # keeps a high-crest event (impact/ding, crest ~20 dB) at least ~2.5 dB
        # under the media_qc 12 dB sfx_spike limit even when it lands on a
        # soft syllable (voice ~-45 dBFS in a 50 ms window).
        sfx *= 10 ** (-10.0 / 20)
        write_wav(SFX / f"{key}_sfx_48k.wav", sfx, SR)

        # mix
        mix = voice_n * 1.0 + music * 0.55 + sfx * 0.9
        master, m1, m2 = loudnorm_two_pass(mix, SR)
        mp = MASTER / f"{key}_master_48k.wav"
        write_wav(mp, master, SR)
        e = ebur128(mp)
        report[key] = {
            "voice_s": round(dur, 2),
            "master": str(mp.relative_to(ROOT)),
            "ebur128": e,
            "loudnorm_pass2": m2,
            "stems": {
                "voice": str((VOICE / f"{key}_voice_norm_48k.wav").relative_to(ROOT)),
                "music": str((MUSIC / f"{key}_music_48k.wav").relative_to(ROOT)),
                "sfx": str((SFX / f"{key}_sfx_48k.wav").relative_to(ROOT)),
            },
        }
        print(f"{key}: voice {dur:.2f}s  master LUFS {e['integrated']}  TP {e['true_peak']}")
    (EP / "qc/audio_mix.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
