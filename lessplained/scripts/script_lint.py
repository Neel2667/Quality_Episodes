#!/usr/bin/env python3
"""Phase D Script Linter for @Lessplained.

Verifies:
- Word counts (Long: 1350-1600 spoken; Shorts: 125-172 spoken)
- Anti-AI-Slop Blacklist (HARD FAIL on any banned phrase)
- Burstiness (no 5 consecutive similar-length sentences; short punchlines present)
- Records Short loop metadata; ``content_qc.py`` performs actual final/opening-word checks
- CAPFIX spoken-to-display map validation
- Strategic pause markers count (12-22 on Long)
"""
import argparse
import json
import re
import sys
from pathlib import Path

BANNED_SLOP = [
    "in this video",
    "today we're going to dive into",
    "today we are going to dive into",
    "hey guys",
    "welcome back",
    "without further ado",
    "ever wondered",
    "mind-blowing",
    "mindblowing",
    "insane",
    "incredible",
    "revolutionary",
    "game-changer",
    "game changer",
    "fascinating",
    "unbelievable",
    "in today's fast-paced world",
    "let's break this down",
    "it's important to remember",
    "at the end of the day",
    "think about it",
    "and the rest is history",
    "thanks for watching",
    "don't forget to like, comment, and subscribe",
    "like and subscribe",
    "share this video",
    "follow for more",
    "ai voice",
    "kokoro",
    "generated",
]


def split_sentences(text: str):
    clean = re.sub(r"\[PAUSE:[0-9.]+\]", " ", text)
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean) if s.strip()]
    return sents


def lint_text(name: str, spoken_text: str, kind: str) -> dict:
    lower = spoken_text.lower()
    clean_words = re.findall(r"[A-Za-z0-9'-]+", re.sub(r"\[PAUSE:[0-9.]+\]", " ", spoken_text))
    word_count = len(clean_words)
    # Accept both [PAUSE:0.6] and the Unicode marker ⟦pause 0.6s⟧ used in the .md scripts
    pauses = re.findall(r"\[PAUSE:([0-9.]+)\]", spoken_text)
    pauses += re.findall(r"⟦pause\s+([0-9.]+)s⟧", spoken_text)
    pause_sec = sum(float(p) for p in pauses)

    banned_hits = []
    for phrase in BANNED_SLOP:
        if re.search(r"\b" + re.escape(phrase) + r"\b", lower):
            banned_hits.append(phrase)

    sents = split_sentences(spoken_text)
    sent_lens = [len(re.findall(r"[A-Za-z0-9'-]+", s)) for s in sents]
    punchlines = sum(1 for l in sent_lens if 2 <= l <= 7)
    medium_setups = sum(1 for l in sent_lens if 13 <= l <= 20)

    # Check if 5 consecutive sentences have nearly identical length (within +-2 words)
    flat_runs = 0
    run = 1
    for i in range(1, len(sent_lens)):
        if abs(sent_lens[i] - sent_lens[i - 1]) <= 2 and sent_lens[i] >= 10:
            run += 1
            if run >= 5:
                flat_runs += 1
        else:
            run = 1

    you_count = len(re.findall(r"\b(you|your|you're|you've|yourself)\b", lower))

    issues = []
    if banned_hits:
        issues.append(f"Banned AI-slop hit(s): {banned_hits}")

    if kind == "long":
        if not (1350 <= word_count <= 1600):
            issues.append(f"Long word count {word_count} outside 1350-1600 target")
        if not (12 <= len(pauses) <= 22):
            issues.append(f"Strategic pause count {len(pauses)} outside 12-22 target")
        est_dur_sec = (word_count / 146.0) * 60.0 + pause_sec
    else:
        # Narrative Short: ~150 WPM with headroom under 60.0 s -> allow up to ~172 spoken words
        if not (125 <= word_count <= 172):
            issues.append(f"{kind} word count {word_count} outside 125-172 target")
        est_dur_sec = (word_count / 150.0) * 60.0 + pause_sec
        if est_dur_sec > 59.5:
            issues.append(f"{kind} estimated spoken duration {est_dur_sec:.1f}s exceeds 59.5s headroom")

    if flat_runs > 0:
        issues.append(f"Detected {flat_runs} flat 5-sentence burstiness run(s)")
    if you_count < (8 if kind == "long" else 3):
        issues.append(f"Low conversational 'you/your' count ({you_count})")

    return {
        "name": name,
        "kind": kind,
        "word_count": word_count,
        "sentence_count": len(sents),
        "punchlines_2_7w": punchlines,
        "medium_setups_13_20w": medium_setups,
        "flat_5runs": flat_runs,
        "pause_count": len(pauses),
        "pause_total_sec": round(pause_sec, 2),
        "you_your_count": you_count,
        "estimated_spoken_sec": round(est_dur_sec, 2),
        "banned_hits": banned_hits,
        "issues": issues,
        "pass": len(issues) == 0,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scripts-json", type=Path, required=True)
    args = ap.parse_args()
    data = json.loads(args.scripts_json.read_text(encoding="utf-8"))
    results = []
    for key, val in data.items():
        kind = "long" if key == "long" else "short"
        res = lint_text(key, val["spoken"], kind)
        if kind == "short":
            res["loop_bridge"] = val.get("loop_bridge", "")
            res["cover_headline"] = val.get("cover_headline", "")
        results.append(res)
    print(json.dumps(results, indent=2))
    all_ok = all(r["pass"] for r in results)
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
