#!/usr/bin/env python3
"""Deterministic narration and audio-derived caption timing for Ep01.

The source of truth is ``narration/scripts.json``.  Each sentence/clause is
synthesized separately, resampled to 48 kHz, and measured as PCM.  SRT and JSON
 timings therefore come from the generated audio rather than word estimates.
Explicit ``[PAUSE:seconds]`` markers are attached to the preceding cue.

This is cue-level audio timing, not Whisper/phoneme alignment.  In particular,
the renderer still divides each SRT cue into short caption pop groups.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

ROOT = Path(__file__).resolve().parents[2]
EP = ROOT / "lessplained/episodes/ep01"
NARR = EP / "narration"
VOICE = EP / "audio/voice"
SR = 48000
PAUSE_RE = re.compile(r"\[PAUSE:([0-9.]+)\]")

# The Long was originally synthesized as multi-sentence segments with Kokoro's
# 0.25 s sentence pacing.  Per-cue synthesis must restore that gap; otherwise it
# loses about 24 s and creates an invalid endcard.  The Shorts retain the measured
# 80 ms gap to stay within their 55–60 s delivery window.
PACING_PRESETS = {
    "long": {"inter_cue_pause": 0.25, "sentence_pause": 0.25, "clause_pause": 0.1},
    "short_1": {"inter_cue_pause": 0.08, "sentence_pause": 0.0, "clause_pause": 0.0},
    "short_2": {"inter_cue_pause": 0.08, "sentence_pause": 0.0, "clause_pause": 0.0},
    "short_3": {"inter_cue_pause": 0.08, "sentence_pause": 0.0, "clause_pause": 0.0},
}

# Spoken-to-display replacements used by the SRT and caption renderer.
CAPFIX = {
    "four hundred and eighty nanometres": "480 nm",
    "twenty-four point one eight": "24.18",
    "one hundred and thirty metres": "130 m",
    "two hundred and five days": "205 days",
    "nineteen sixty-two": "1962",
    "nineteen seventy-two": "1972",
    "nineteen ninety-nine": "1999",
    "twenty seventeen": "2017",
    "two thousand and eleven": "2011",
    "two thousand and twenty": "2020",
    "twenty-five": "25",
    "sixty-three": "63",
    "twenty-three": "23",
    "eleven minutes": "11 minutes",
    "seventy-one percent": "71%",
    "ninety minutes": "90 minutes",
    "ten thousand lux": "10,000 lux",
    "twenty-four hours": "24 hours",
    "CLOCK and BMAL1": "CLOCK/BMAL1",
    "PER and CRY": "PER/CRY",
}


def display_text(text: str) -> str:
    text = PAUSE_RE.sub(" ", text)
    for spoken, shown in sorted(CAPFIX.items(), key=lambda x: -len(x[0])):
        text = re.sub(re.escape(spoken), shown, text, flags=re.I)
    return re.sub(r"\s+", " ", text).strip()


def _sentences(segment: str):
    # The scripts spell out decimals and do not use abbreviations with periods.
    # Splitting here also preserves a final open clause with no full stop.
    return [p.strip() for p in re.split(r"(?<=[.!?])\s+", segment.strip()) if p.strip()]


def split_cues(text: str):
    """Return spoken cues with pauses attached to the preceding cue.

    Pause markers are delimiters, not words.  This avoids the common error of
    attaching a marker to the following sentence when it was written after a
    sentence boundary.
    """
    cues = []
    pos = 0
    for marker in PAUSE_RE.finditer(text):
        segment = text[pos:marker.start()].strip()
        if segment:
            part = [{"spoken": s, "pause_after": 0.0} for s in _sentences(segment)]
            if part:
                part[-1]["pause_after"] = float(marker.group(1))
                cues.extend(part)
        pos = marker.end()
    tail = text[pos:].strip()
    if tail:
        cues.extend({"spoken": s, "pause_after": 0.0} for s in _sentences(tail))
    return cues


def resample_linear(x: np.ndarray, src: int, dst: int) -> np.ndarray:
    n_out = int(round(len(x) * dst / src))
    if n_out == len(x):
        return np.asarray(x, dtype=np.float32)
    t_in = np.arange(len(x))
    t_out = np.linspace(0, len(x) - 1, n_out)
    return np.interp(t_out, t_in, x).astype(np.float32)


def trim_edge_silence(x: np.ndarray, sr: int, threshold_db: float = -55.0):
    if not len(x):
        return x
    peak = np.max(np.abs(x), axis=1) if x.ndim > 1 else np.abs(x)
    active = np.where(peak > 10 ** (threshold_db / 20))[0]
    if not len(active):
        return x[:0]
    pad = int(0.025 * sr)
    return x[max(0, active[0] - pad): min(len(x), active[-1] + pad + 1)]


def srt_time(seconds: float) -> str:
    ms = max(0, int(round(seconds * 1000)))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(path: Path, cues):
    path.parent.mkdir(parents=True, exist_ok=True)
    blocks = []
    for i, cue in enumerate(cues, 1):
        blocks.append(f"{i}\n{srt_time(cue['start'])} --> {srt_time(cue['end'])}\n{cue['display']}")
    path.write_text("\n\n".join(blocks) + "\n")


def make_kokoro():
    model = ROOT / ".cache_models/kokoro-82m-v1.0-q8.onnx"
    voice_path = ROOT / ".cache_models/am_michael.npy"
    bank_path = ROOT / ".cache_models/am_michael.bin"
    if not model.exists() or not voice_path.exists() or not bank_path.exists():
        raise RuntimeError("Local Kokoro model/voice files are missing")
    bank = np.fromfile(bank_path, dtype=np.float32).reshape(-1, 256)
    kokoro = Kokoro(str(model), str(voice_path))

    def style_for(self, voice, length):
        idx = min(max(length - 2, 0), len(voice) - 1)
        return np.asarray(voice[idx], dtype=np.float32).reshape(1, 256)

    kokoro._style_for = style_for.__get__(kokoro, Kokoro)
    return kokoro, bank


def _source_hash(data: dict) -> str:
    payload = json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def synthesis_parameters(inter_cue_pause: float = 0.08, speed: float = 0.98,
                         lang: str = "en-us", trim: bool = True,
                         sentence_pause: float = 0.0, clause_pause: float = 0.0) -> dict:
    """The complete synthesis configuration that belongs in the audio cache key."""
    if not np.isfinite(inter_cue_pause) or inter_cue_pause < 0:
        raise ValueError("inter_cue_pause must be a finite, non-negative number")
    if not np.isfinite(speed) or speed <= 0:
        raise ValueError("speed must be a finite, positive number")
    for name, value in (("sentence_pause", sentence_pause), ("clause_pause", clause_pause)):
        if not np.isfinite(value) or value < 0:
            raise ValueError(f"{name} must be a finite, non-negative number")
    return {
        "voice": "am_michael",
        "speed": float(speed),
        "language": lang,
        "trim": bool(trim),
        "sentence_pause": float(sentence_pause),
        "clause_pause": float(clause_pause),
        "inter_cue_pause": float(inter_cue_pause),
        "output_sample_rate": SR,
    }


def _synthesis_hash(parameters: dict) -> str:
    payload = json.dumps(parameters, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def synthesize(key: str, data: dict, kokoro, bank, force: bool = False,
               inter_cue_pause: float = 0.08, speed: float = 0.98,
               lang: str = "en-us", trim: bool = True,
               sentence_pause: float = 0.0, clause_pause: float = 0.0):
    """Synthesize one narration and write its WAV, SRT, and timing JSON.

    ``inter_cue_pause`` prevents independently synthesized sentences from
    running together.  An explicit pause replaces, rather than adds to, that
    default gap.  Gaps are inserted *before* the following cue, using the
    preceding cue's explicit pause when present.  Thus a 0.6 s explicit pause
    produces exactly 0.6 s of silence, not 0.6 s plus another 0.08 s.  All
    durations are calculated in integer samples.
    """
    VOICE.mkdir(parents=True, exist_ok=True)
    (EP / "audio").mkdir(parents=True, exist_ok=True)
    (EP / "qc").mkdir(parents=True, exist_ok=True)
    out = VOICE / f"{key}_voice_48k.wav"
    timing_path = EP / "qc" / f"{key}_caption_timing.json"
    source_hash = _source_hash(data)
    parameters = synthesis_parameters(
        inter_cue_pause, speed, lang, trim, sentence_pause, clause_pause,
    )
    synthesis_hash = _synthesis_hash(parameters)
    if out.exists() and timing_path.exists() and not force:
        old = json.loads(timing_path.read_text())
        if (old.get("source_sha256") == source_hash
                and old.get("synthesis_sha256") == synthesis_hash):
            return old

    cues = split_cues(data["spoken"])
    if not cues:
        raise RuntimeError(f"No narration cues for {key}")
    pieces = []
    timing = []
    cursor_samples = 0
    for i, cue in enumerate(cues):
        pause_after = float(cue.get("pause_after", 0.0))
        if pause_after < 0 or not np.isfinite(pause_after):
            raise ValueError(f"Invalid pause_after for {key} cue {i + 1}")
        gap_before = 0.0
        if i:
            previous_pause = float(cues[i - 1].get("pause_after", 0.0))
            # The explicit pause is the inter-cue gap when present.  Otherwise
            # use the small default gap.  No additional gap is appended here.
            gap_before = previous_pause if previous_pause > 0 else float(inter_cue_pause)
            gap_samples = int(round(gap_before * SR))
            if gap_samples:
                pieces.append(np.zeros(gap_samples, dtype=np.float32))
                cursor_samples += gap_samples
        audio, sr = kokoro.create(
            cue["spoken"], voice=bank, speed=speed, lang=lang,
            trim=trim, sentence_pause=sentence_pause, clause_pause=clause_pause,
        )
        audio = np.asarray(audio, dtype=np.float32)
        if sr != SR:
            audio = resample_linear(audio, sr, SR)
        if trim:
            audio = trim_edge_silence(audio, SR)
        if not len(audio):
            raise RuntimeError(f"Empty synthesis for {key} cue {i + 1}")
        start_sample = cursor_samples
        pieces.append(audio)
        cursor_samples += len(audio)
        end_sample = cursor_samples
        timing.append({
            "index": i + 1,
            "spoken": cue["spoken"],
            "display": display_text(cue["spoken"]),
            "start": round(start_sample / SR, 6),
            "end": round(end_sample / SR, 6),
            "gap_before": round(gap_before, 6),
            "pause_after": pause_after,
        })
    # A marker on the final cue is unusual, but preserve it rather than silently
    # dropping the requested silence.  Internal markers are handled as gaps
    # before the next cue above.
    trailing_pause = float(cues[-1].get("pause_after", 0.0))
    if trailing_pause:
        trailing_samples = int(round(trailing_pause * SR))
        pieces.append(np.zeros(trailing_samples, dtype=np.float32))
        cursor_samples += trailing_samples
    full = np.concatenate(pieces) if pieces else np.zeros(0, dtype=np.float32)
    if len(full) != cursor_samples:
        raise RuntimeError(f"Sample accounting mismatch for {key}")
    sf.write(out, full, SR, subtype="PCM_16")
    result = {
        "key": key,
        "path": str(out.relative_to(ROOT)),
        "sample_rate": SR,
        "duration_s": round(len(full) / SR, 6),
        "cue_count": len(timing),
        "source_sha256": source_hash,
        "synthesis_sha256": synthesis_hash,
        "synthesis_parameters": parameters,
        "timing_method": "individual Kokoro cue PCM duration; 48 kHz sample-accurate timing",
        "cue_level_audio_aligned": True,
        "word_level_aligned": False,
        "whisper_aligned": False,
        "cues": timing,
    }
    timing_path.write_text(json.dumps(result, indent=2))
    write_srt(EP / "audio" / f"{key}.srt", timing)
    print(f"{key}: {len(full) / SR:.3f}s, {len(timing)} cues", flush=True)
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", choices=["long", "short_1", "short_2", "short_3"])
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--inter-cue-pause", type=float, default=None,
                    help="Override the per-video pacing preset")
    ap.add_argument("--speed", type=float, default=0.98)
    ap.add_argument("--language", default="en-us")
    ap.add_argument("--sentence-pause", type=float, default=None)
    ap.add_argument("--clause-pause", type=float, default=None)
    ap.add_argument("--no-trim", action="store_true", help="Disable edge-silence trimming")
    args = ap.parse_args()
    data = json.loads((NARR / "scripts.json").read_text())
    keys = args.only or ["long", "short_1", "short_2", "short_3"]
    kokoro, bank = make_kokoro()
    summary = {}
    summary_path = EP / "qc/voice_synth.json"
    if summary_path.exists():
        summary = json.loads(summary_path.read_text())
    for key in keys:
        preset = PACING_PRESETS[key]
        inter_cue = (args.inter_cue_pause if args.inter_cue_pause is not None
                     else preset["inter_cue_pause"])
        sentence = (args.sentence_pause if args.sentence_pause is not None
                    else preset["sentence_pause"])
        clause = (args.clause_pause if args.clause_pause is not None
                  else preset["clause_pause"])
        result = synthesize(
            key, data[key], kokoro, bank, args.force, inter_cue,
            speed=args.speed, lang=args.language, trim=not args.no_trim,
            sentence_pause=sentence, clause_pause=clause,
        )
        summary[key] = {
            "path": result["path"],
            "duration_s": round(result["duration_s"], 2),
            "sample_rate": result["sample_rate"],
            "cue_count": result["cue_count"],
            "source_sha256": result["source_sha256"],
            "synthesis_sha256": result["synthesis_sha256"],
            "synthesis_parameters": result["synthesis_parameters"],
            "timing_method": result["timing_method"],
            "cue_level_audio_aligned": True,
            "word_level_aligned": False,
            "whisper_aligned": False,
        }
    summary_path.write_text(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
