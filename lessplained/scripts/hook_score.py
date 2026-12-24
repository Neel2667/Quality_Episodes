#!/usr/bin/env python3
"""Phase C Cold-Open Hook Scorer for @Lessplained.

Evaluates cold-open hooks across 5 archetypes:
(a) Hidden Flaw, (b) Failed Prediction, (c) Counter-Intuitive Fact,
(d) High-Stakes Anomaly, (e) Direct Body/"You" Hook.

Criteria (0-100, target >= 72 STRONG):
- Word count 9-24 spoken words (ideal 12-20)
- Contains concrete number/year/object (1962, 25, 63, 120, 130, 5 minutes, etc.)
- "you/your" early bonus when natural
- Unclosed curiosity gap (HARD PENALTY if resolves with 'because', 'so that', 'which means', 'that's why')
- Zero banned AI-slop / greetings ("Hey guys", "In this video", "Ever wondered", "Welcome back")
"""
import argparse
import json
import re
import sys
from pathlib import Path

RESOLVING_PHRASES = [
    "because ", "so that ", "which means ", "that's why ", "the reason is ",
    "in order to ", "meaning that "
]

BANNED_OPENERS = [
    "in this video", "today we're going", "hey guys", "welcome back",
    "without further ado", "ever wondered", "let's break this down", "think about it"
]


def score_hook(archetype: str, text: str) -> dict:
    t = text.strip()
    lower = t.lower()
    words = re.findall(r"[A-Za-z0-9'-]+", t)
    wc = len(words)
    issues = []
    score = 50  # baseline

    # Word count gate (9-24)
    if 9 <= wc <= 24:
        score += 15
        if 12 <= wc <= 20:
            score += 5
    else:
        issues.append(f"Word count {wc} outside 9-24 range")
        score -= 20

    # Concrete number / year / measurable object
    has_number = bool(re.search(r"\b\d+\b", t)) or bool(re.search(
        r"\b(one|two|three|four|five|ten|eleven|twenty|twenty-three|twenty-five|sixty|sixty-three|nineteen|hundred|thirty|1962|1972|1999)\b",
        lower
    ))
    has_concrete_noun = bool(re.search(
        r"\b(cave|glacier|diary|clock|brain|eye|eyes|seconds|minutes|days|feet|tent|phone|snow|ice|neurons|august|september)\b",
        lower
    ))
    if has_number:
        score += 12
    else:
        issues.append("Missing concrete number/year")
        score -= 8
    if has_concrete_noun:
        score += 8
    else:
        issues.append("Missing concrete physical object/setting")
        score -= 6

    # Early "you/your" when natural
    first_half = " ".join(words[: max(6, wc // 2)]).lower()
    if re.search(r"\b(you|your)\b", first_half):
        score += 6
    elif re.search(r"\b(you|your)\b", lower):
        score += 2

    # Unclosed curiosity gap check
    resolved = [p.strip() for p in RESOLVING_PHRASES if p in lower]
    if resolved:
        issues.append(f"Violates unclosed curiosity gap (contains: {resolved})")
        score -= 30
    else:
        score += 8

    # Anti-slop opener ban
    slop = [b for b in BANNED_OPENERS if b in lower]
    if slop:
        issues.append(f"Banned AI-slop phrase: {slop}")
        score -= 30

    # Stakes / anomaly punctuation bonus (contrast word: but, yet, while, swore, insisted, never, wrong)
    if re.search(r"\b(but|yet|while|swore|insisted|never|wrong|lost|actually|except|nobody|fifteen|twenty-five|five)\b", lower):
        score += 6

    score = max(0, min(100, score))
    return {
        "archetype": archetype,
        "text": t,
        "word_count": wc,
        "score": score,
        "rating": "STRONG" if score >= 72 else ("ACCEPTABLE" if score >= 60 else "WEAK"),
        "pass_72": score >= 72,
        "issues": issues,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hooks-json", type=Path, required=True)
    args = ap.parse_args()
    items = json.loads(args.hooks_json.read_text(encoding="utf-8"))
    results = [score_hook(x["archetype"], x["text"]) for x in items]
    print(json.dumps(results, indent=2))
    sys.exit(0 if all(r["pass_72"] for r in results) else 1)


if __name__ == "__main__":
    main()
