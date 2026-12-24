#!/usr/bin/env python3
"""Build the measured, resolution-independent Phase F scene graph.

The Long timeline is driven by the actual SRT cue boundaries and the measured
voice WAV.  The final musical endcard targets 14.314 s while preserving a
576 s minimum timeline.  Shorts use their measured master durations.  Every
scene is split into real sub-shots; no post-hoc slicing is required by the
renderer.
"""
from __future__ import annotations

import json
import math
import wave
from pathlib import Path

EP = Path(__file__).resolve().parents[1] / "episodes" / "ep01"
OUT = EP / "visuals"
OUT.mkdir(parents=True, exist_ok=True)
LONG_TOTAL = 576.0  # minimum timeline; finalized audio may require a longer total
TARGET_ENDCARD = 14.314


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / w.getframerate()


def read_srt(path: Path):
    cues = []
    for block in path.read_text().strip().split("\n\n"):
        lines = block.strip().splitlines()
        if len(lines) < 3:
            continue
        def seconds(value: str) -> float:
            h, m, rest = value.split(":")
            s, ms = rest.replace(".", ",").split(",")
            return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000
        start, end = lines[1].split(" --> ")
        cues.append({"start": seconds(start), "end": seconds(end), "text": " ".join(lines[2:])})
    return cues


def make_subshots(sid: str, t0: float, duration: float, hero: str):
    # Use genuine framing changes without forcing a short scene into two
    # sub-3-second shots.  Longer scenes use two to four shots, each no more
    # than 7.5 s and (after rounding) at least 3 s where possible.
    n = 1 if duration < 6.0 else max(2, math.ceil(duration / 7.5))
    while n > 1 and duration / n < 3.0:
        n -= 1
    focuses = ["wide", "macro", "detail", "return"]
    zooms = [1.0, 1.28, 1.16, 1.08]
    pans = [0.0, 0.08, -0.06, 0.0]
    beats = [["breathe", "drift"], ["reveal", "pulse"], ["shift", "glow"], ["settle", "orbit"]]
    shots = []
    for i in range(n):
        a = t0 + duration * i / n
        b = t0 + duration * (i + 1) / n
        shots.append({
            "id": f"{sid}{chr(97 + i)}",
            "t0": round(a, 3),
            "duration": round(b - a, 3),
            "focus": focuses[i % len(focuses)],
            "composition": ["wide", "macro", "split", "return"][i % 4],
            "camera": {"zoom": zooms[i % 4], "pan": pans[i % 4]},
            "microbeats": beats[i % 4],
            "hero": hero,
        })
    return shots


def scene(sid, t0, t1, world, hero, painter, labels=None, kind="illustrated_scene",
          rehook=None, loop_return=False, end_badge=False):
    labels = labels or []
    label_out = []
    for item in labels:
        # item = (absolute seconds, text, slot)
        label_out.append({"text": item[1], "t": round(max(0.0, item[0] - t0), 3),
                          "slot": item[2] if len(item) > 2 else "left"})
    return {
        "id": sid,
        "t0": round(t0, 3),
        "duration": round(t1 - t0, 3),
        "world": world,
        "painter": painter,
        "hero": hero,
        "kind": kind,
        "coverage": "text_led" if kind == "text_dominant" else "image_led",
        "shots": make_subshots(sid, t0, t1 - t0, hero),
        "labels": label_out,
        "rehook": rehook,
        "loop_return": loop_return,
        "end_badge": end_badge,
    }


def build_long(cues, narration_end):
    # (first cue, last cue inclusive, world, hero, painter, labels, rehook)
    # Cue numbers refer to the actual long.srt, not to an estimated timeline.
    # Labels use the same one-based cue numbering as the scene ranges.
    def cue_time(number, offset=0.0):
        return cues[number - 1]["start"] + offset

    total = max(LONG_TOTAL, narration_end + TARGET_ENDCARD)
    endcard_duration = total - narration_end
    if not 12.0 <= endcard_duration <= 16.0:
        raise ValueError(
            f"Narration is {narration_end:.3f}s; endcard would be {endcard_duration:.3f}s "
            "(allowed: 12–16s). Correct narration pacing before building visuals."
        )

    specs = [
        (1, 5, 'glacier_cavern', 'explorer_lantern_frozen_watch', 'painter_ice',
         [(cue_time(5), '25 DAYS LOST')],
         'OPEN_LOOP_1'),
        (6, 10, 'alps_surface', 'siffre_descent', 'painter_alps',
         [(cue_time(6), 'SCARASSON ABYSS'), (cue_time(8), '130 M DEEP')],
         None),
        (11, 15, 'cave_interior', 'cave_isolation', 'painter_cave_arrival',
         [(cue_time(12), '63 DAYS'), (cue_time(15), 'NO CLOCK')],
         None),
        (16, 23, 'cave_calendar', 'calendar_rift', 'painter_cave_calendar',
         [(cue_time(16), 'AUG 20'), (cue_time(17), 'SEP 14'), (cue_time(17, 1), '25 DAYS GONE')],
         None),
        (24, 25, 'bedroom_dawn', 'healthy_person_clock', 'painter_room_healthy',
         [(cue_time(24), 'HEALTHY'), (cue_time(25), 'YOUR CLOCK')],
         None),
        (26, 32, 'cosmos_dial', 'dial_24_18', 'painter_dial_misconception',
         [(cue_time(26), '24 HOURS?'), (cue_time(30), '24.18 H'), (cue_time(31), '11 MIN/DAY')],
         'OPEN_LOOP_2'),
        (33, 36, 'research_lab', 'forced_desynchrony', 'painter_lab_forced',
         [(cue_time(33), '1999'), (cue_time(36), '28-HOUR DAY')],
         None),
        (37, 42, 'cosmos_dial', 'study_result', 'painter_dial_study',
         [(cue_time(37), '24.18 H'), (cue_time(38), 'BOTH AGES')],
         None),
        (43, 47, 'neural_path', 'light_reset', 'painter_neural_reset',
         [(cue_time(46), 'LIGHT RESETS')],
         None),
        (48, 53, 'cave_interior', 'counting_hands', 'painter_cave_count',
         [(cue_time(50), 'COUNT 120'), (cue_time(51), '5 MINUTES')],
         None),
        (54, 58, 'cave_cycle', 'sleep_cycle', 'painter_cave_cycle',
         [(cue_time(54), '24.5 H'), (cue_time(55), 'NO SUN')],
         None),
        (59, 62, 'neural_path', 'scn_cluster', 'painter_neural_scn',
         [(cue_time(58), 'SCN'), (cue_time(59), '10,000 NEURONS')],
         None),
        (63, 72, 'macro_eye', 'eye_cutaway', 'painter_eye_cutaway',
         [(cue_time(67), 'ipRGCs'), (cue_time(72), '480 NM')],
         None),
        (73, 77, 'neural_path', 'private_channel', 'painter_neural_private',
         [(cue_time(74), 'PRIVATE CHANNEL'), (cue_time(77), 'LIGHT RESET')],
         None),
        (78, 81, 'blind_darkness', 'missing_sensor', 'painter_dark_missing',
         [(cue_time(79), 'NO RESET')],
         None),
        (82, 86, 'non24_drift', 'non24_drift', 'painter_dark_non24',
         [(cue_time(82), 'NON-24'), (cue_time(83), '>50% BLIND')],
         None),
        (87, 91, 'living_room_night', 'blue_screen', 'painter_room_screen',
         [(cue_time(91), 'NIGHT LIGHT')],
         None),
        (92, 96, 'research_lab', 'melatonin_meter', 'painter_lab_melatonin',
         [(cue_time(92), '2011'), (cue_time(95), '71% LESS'), (cue_time(96), '90 MIN LATE')],
         None),
        (97, 98, 'living_room_night', 'daylight_context', 'painter_room_daylight',
         [(cue_time(97), '10,000 LUX'), (cue_time(98), 'ROOM = DAY')],
         None),
        (99, 103, 'city_commute', 'social_jetlag', 'painter_city_social',
         [(cue_time(103), 'SOCIAL JET LAG')],
         None),
        (104, 106, 'alarm_crowd', 'alarm_crowd', 'painter_city_alarms',
         [(cue_time(106), 'WORK'), (cue_time(106, 1), 'ALARMS')],
         None),
        (107, 109, 'city_data', 'alarm_percent', 'painter_city_percent',
         [(cue_time(107), '80%'), (cue_time(107, 1), '65,000 PEOPLE')],
         None),
        (110, 113, 'who_lab', 'shift_warning', 'painter_lab_warning',
         [(cue_time(111), '2020'), (cue_time(112), 'GROUP 2A')],
         None),
        (114, 118, 'who_lab', 'evidence_caution', 'painter_lab_caution',
         [(cue_time(114), 'NOT CERTAIN'), (cue_time(118), 'STUBBORN CURIOSITY')],
         None),
        (119, 125, 'texas_cave', 'nasa_monitor', 'painter_texas_nasa',
         [(cue_time(119), '1972'), (cue_time(119, 1), '205 DAYS'), (cue_time(123), '36-HOUR DAY')],
         'OPEN_LOOP_4'),
        (126, 128, 'molecular_gears', 'nobel_medal', 'painter_molecular_nobel',
         [(cue_time(127), 'NOBEL 2017')],
         None),
        (129, 132, 'molecular_gears', 'per_tim_feedback', 'painter_molecular_feedback',
         [(cue_time(129), 'PER'), (cue_time(129, 1), 'TIM'), (cue_time(129, 2), 'DBT'), (cue_time(132), 'BILLIONS')],
         None),
        (133, 139, 'cave_resolution', 'natural_clock', 'painter_cave_natural',
         [(cue_time(135), '24 HOURS +'), (cue_time(138), '11 MIN/DAY')],
         'CLOSE_LOOP_1_4'),
        (140, 143, 'cave_calendar', 'calendar_align', 'painter_cave_align',
         [(cue_time(140), 'CALENDARS DIVERGE'), (cue_time(143), 'NEEDS SUN')],
         None),
        (144, 148, 'sunrise_field', 'morning_signal', 'painter_field_signal',
         [(cue_time(145), 'MORNING LIGHT'), (cue_time(148), 'DAILY RESET')],
         None),
        (149, 153, 'sunrise_field', 'person_outside', 'painter_field_person',
         [(cue_time(149), 'GET OUTSIDE'), (cue_time(152), 'DIM SCREENS')],
         None),
        (154, 156, 'cave_resolution', 'honest_clock', 'painter_cave_honest',
         [(cue_time(155), 'NOT BROKEN'), (cue_time(156), 'JUST HONEST')],
         None),
        (157, 160, 'sunrise_field', 'truth_all_along', 'painter_field_truth',
         [(cue_time(158), 'TRUTH ALL ALONG')],
         None),
        (161, 162, 'cosmos_question', 'loop_question', 'painter_cosmos_question',
         [(cue_time(161), 'HOW MANY DAYS?')],
         None),
        (163, 163, 'texas_cave', 'full_story_badge', 'painter_texas_fullstory',
         [(cue_time(163), 'FULL STORY'), (cue_time(163, 1), '10-MIN VIDEO')],
         None),
    ]
    scenes = []
    previous_end = 0.0
    for i, (first, last, world, hero, painter, labels, rehook) in enumerate(specs, 1):
        t0 = previous_end
        # Contiguous ranges: the next scene begins at the next range's first
        # cue.  The final range ends at the measured audio duration.
        if i < len(specs):
            next_first = specs[i][0]
            t1 = cues[next_first - 1]["start"]
        else:
            t1 = narration_end
        if t1 <= t0:
            raise ValueError(f"non-positive scene {i}: {t0} -> {t1}")
        scenes.append(scene(f"L{i:02d}", t0, t1, world, hero, painter, labels, rehook=rehook))
        previous_end = t1
    # Separate musical endcard after the measured narration.
    scenes.append(scene("L36", narration_end, total, "endcard_cosmos", "lessplained_endcard",
                        "painter_cosmos_endcard", [(narration_end + 0.4, "@Lessplained"),
                                                   (narration_end + 4.0, "WHAT IF?")],
                        kind="text_dominant", rehook="MUSICAL_ENDCARD"))
    return {
        "id": "long", "aspect": "16:9", "fps": 24, "preview": [960, 540], "prod": [1920, 1080],
        "duration_s": round(total, 6), "narration_duration_s": round(narration_end, 3),
        "endcard_duration_s": round(total - narration_end, 3), "scenes": scenes,
    }


def build_short(idx, cues, duration, title, specs):
    scenes = []
    n = len(specs)
    for i, (world, hero, label) in enumerate(specs):
        t0 = duration * i / n
        t1 = duration * (i + 1) / n
        loop_return = i == n - 1
        scenes.append(scene(
            f"S{idx}_{i + 1:02d}", t0, t1, world, hero, f"painter_S{idx}_{i + 1:02d}",
            [(t0 + 0.35, label)], loop_return=loop_return, end_badge=loop_return,
        ))
    # The return scene uses the opening world/hero and the same wide camera;
    # the engine supplies periodic motion and removes the badge for the seam.
    first = scenes[0]
    last = scenes[-1]
    last["world"] = first["world"]
    last["hero"] = first["hero"]
    last["loop_return"] = True
    last["loop_source"] = first["id"]
    last["end_badge"] = True
    if last["shots"]:
        # Approach the opening composition on the final sub-shot.  Earlier
        # sub-shots may use a macro change, but the last frame must match Frame 0.
        for sh in last["shots"][:-1]:
            sh["composition"] = "macro"
            sh["camera"] = {"zoom": 1.28, "pan": 0.04}
        last["shots"][-1]["camera"] = dict(first["shots"][0]["camera"])
        last["shots"][-1]["composition"] = first["shots"][0]["composition"]
    return {
        "id": f"short_{idx}", "title": title, "aspect": "9:16", "fps": 24,
        "preview": [540, 960], "prod": [1080, 1920], "duration_s": round(duration, 6),
        "scenes": scenes,
    }


def main():
    long_cues = read_srt(EP / "audio/long.srt")
    # The final master includes a separate musical endcard; narration timing
    # comes from the measured voice stem, not from the extended master.
    long_audio = wav_duration(EP / "audio/voice/long_voice_48k.wav")
    long = build_long(long_cues, long_audio)
    short_specs = {
        1: [
            ("glacier_cavern", "explorer_lantern", "AUG 20"),
            ("glacier_watch", "frozen_watch", "NO CLOCK"),
            ("cave_interior", "calendar_rift", "SEP 14"),
            ("cave_darkness", "cave_isolation", "63 DAYS"),
            ("cosmos_dial", "counting_hands", "25 DAYS GONE"),
            ("cosmos_drift", "dial_drift", "NOT 24 HOURS"),
            ("sunrise_field", "sunrise_field", "IT DRIFTS"),
            ("glacier_cavern", "explorer_lantern", "FULL STORY"),
        ],
        2: [
            ("macro_eye", "eye_cutaway", "HIDDEN SENSOR"),
            ("eye_retina", "melanopsin_cells", "MELANOPSIN"),
            ("neural_path", "private_channel", "480 NM BLUE"),
            ("scn_cluster", "scn_cluster", "PRIVATE CHANNEL"),
            ("blind_darkness", "non24_drift", "MASTER CLOCK"),
            ("living_room_night", "blue_screen", "NEVER LOCKS"),
            ("sunrise_field", "morning_signal", "LIGHT RESET"),
            ("macro_eye", "eye_cutaway", "FULL STORY"),
        ],
        3: [
            ("texas_cave", "nasa_monitor", "25 DAYS MISSING"),
            ("cosmic_hourglass", "36_hour_day", "NASA WATCHING"),
            ("cave_interior", "calendar_rift", "63 DAYS"),
            ("cave_darkness", "cave_isolation", "NO CLOCK"),
            ("molecular_gears", "per_tim_feedback", "36-HOUR DAY"),
            ("nobel_medal", "nobel_medal", "NOBEL 2017"),
            ("sunrise_field", "morning_signal", "NEW DAY"),
            ("texas_cave", "nasa_monitor", "FULL STORY"),
        ],
    }
    titles = {
        1: "He Lived 63 Days in a Cave and Lost 25 Days",
        2: "The Hidden Sensor in Your Eyes That Resets Sleep",
        3: "Living on a 36-Hour Day Broke His Mind",
    }
    shorts = []
    for idx in (1, 2, 3):
        key = f"short_{idx}"
        cues = read_srt(EP / f"audio/{key}.srt")
        duration = wav_duration(EP / f"audio/master/{key}_master_48k.wav")
        shorts.append(build_short(idx, cues, duration, titles[idx], short_specs[idx]))
    data = {"long": long, "shorts": shorts}
    (OUT / "visual_shots.json").write_text(json.dumps(data, indent=2))

    def coverage(video):
        total = sum(s["duration"] for s in video["scenes"])
        kinds = {}
        for s in video["scenes"]:
            kinds[s["kind"]] = kinds.get(s["kind"], 0) + s["duration"]
        return {k: round(v / total, 4) for k, v in kinds.items()}
    summary = {"long": coverage(long)}
    for s in shorts:
        summary[s["id"]] = coverage(s)
    (OUT / "visual_coverage.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    print("long scenes:", len(long["scenes"]), "duration:", long["duration_s"],
          "narration:", long["narration_duration_s"])
    for s in shorts:
        print(s["id"], "scenes:", len(s["scenes"]), "duration:", s["duration_s"])


if __name__ == "__main__":
    main()
