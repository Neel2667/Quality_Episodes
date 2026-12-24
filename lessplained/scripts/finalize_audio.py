#!/usr/bin/env python3
"""Add the Long's separate musical endcard and remaster the final mix.

The narration and its original stems are already synthesized.  The narration-only
master is copied to /tmp before replacement so this step is reversible.  The
timeline keeps a 576 s minimum and at least a 14.314 s endcard; both values are
reported from the measured narration when the corrected audio needs more room.
"""
from pathlib import Path
import json
import shutil
import sys

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audio_mix import (EP, SR, load_ffmpeg, loudnorm_two_pass, ebur128,
                       normalize_rms, rms_dbfs, write_wav, LIB)

ROOT = EP.parents[2]
MIN_TOTAL = 576.0
TARGET_ENDCARD = 14.314
MAX_TOTAL = 630.0
VOICE = EP / "audio/voice"
MUSIC = EP / "audio/music"
SFX = EP / "audio/sfx"
MASTER = EP / "audio/master"


def pad_to(x, n):
    if len(x) >= n:
        return x[:n]
    return np.concatenate([x, np.zeros((n - len(x), x.shape[1]), dtype=x.dtype)], axis=0)


def main():
    voice_path = VOICE / "long_voice_norm_48k.wav"
    music_path = MUSIC / "long_music_48k.wav"
    sfx_path = SFX / "long_sfx_48k.wav"
    master_path = MASTER / "long_master_48k.wav"
    voice = load_ffmpeg(voice_path, SR)
    music = load_ffmpeg(music_path, SR)
    sfx = load_ffmpeg(sfx_path, SR)
    narration = len(voice) / SR
    total = max(MIN_TOTAL, narration + TARGET_ENDCARD)
    if total > MAX_TOTAL:
        raise RuntimeError(f"Narration requires {total:.3f}s, beyond the 630s delivery limit")
    N = int(round(total * SR))
    endcard_n = N - len(voice)
    if endcard_n <= 0:
        raise RuntimeError("Narration is already longer than the target timeline")
    endcard_s = endcard_n / SR
    if not 12.0 <= endcard_s <= 16.0:
        raise RuntimeError(
            f"Narration is {narration:.3f}s; required endcard would be {endcard_s:.3f}s "
            "(allowed: 12–16s). Correct the narration pacing before mastering."
        )

    # Use the licensed CC0 bed for the endcard, with short edge fades.  Match its
    # RMS to the existing bed rather than introducing an arbitrary loud sting.
    bed = load_ffmpeg(LIB / "bgm" / "human_mind.mp3", SR)
    if len(bed) < endcard_n:
        bed = np.tile(bed, (int(np.ceil(endcard_n / len(bed))) + 1, 1))[:endcard_n]
    else:
        bed = bed[:endcard_n]
    tail_rms = rms_dbfs(music[-min(len(music), 10 * SR):])
    bed = normalize_rms(bed, tail_rms + 2.0)
    fade_in = min(int(0.6 * SR), len(bed))
    fade_out = min(int(1.4 * SR), len(bed))
    bed[:fade_in] *= np.linspace(0, 1, fade_in)[:, None]
    bed[-fade_out:] *= np.linspace(1, 0, fade_out)[:, None]

    voice_final = pad_to(voice, N)
    music_final = np.concatenate([music, bed], axis=0)
    music_final = pad_to(music_final, N)
    sfx_final = pad_to(sfx, N)
    mix = voice_final * 1.0 + music_final * 0.55 + sfx_final * 0.9

    backup = Path("/tmp/long_master_narration_only_48k.wav")
    shutil.copy2(master_path, backup)
    master, _, pass2 = loudnorm_two_pass(mix, SR)
    write_wav(master_path, master, SR)
    write_wav(VOICE / "long_voice_final_48k.wav", voice_final, SR)
    write_wav(MUSIC / "long_music_final_48k.wav", music_final, SR)
    write_wav(SFX / "long_sfx_final_48k.wav", sfx_final, SR)
    measured = ebur128(master_path)

    qc_path = EP / "qc/audio_mix.json"
    report = json.loads(qc_path.read_text()) if qc_path.exists() else {}
    old = report.get("long", {})
    report["long"] = {
        **old,
        "narration_duration_s": round(narration, 6),
        "endcard_duration_s": round(endcard_n / SR, 6),
        "duration_s": round(len(master) / SR, 6),
        "master": str(master_path.relative_to(ROOT)),
        "ebur128": measured,
        "narration_only_ebur128": old.get("ebur128"),
        "loudnorm_pass2": pass2,
        "final_stems": {
            "voice": str((VOICE / "long_voice_final_48k.wav").relative_to(ROOT)),
            "music": str((MUSIC / "long_music_final_48k.wav").relative_to(ROOT)),
            "sfx": str((SFX / "long_sfx_final_48k.wav").relative_to(ROOT)),
        },
        "endcard_note": f"Separate {endcard_n / SR:.3f} s CC0 music endcard; narration and timing were regenerated from the corrected source.",
    }
    qc_path.write_text(json.dumps(report, indent=2))
    print(json.dumps({"duration_s": len(master) / SR, "ebur128": measured,
                      "backup": str(backup)}, indent=2))


if __name__ == "__main__":
    main()
