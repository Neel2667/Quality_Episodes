#!/usr/bin/env python3
"""Phase C Title Ladder Linter for @Lessplained.

Checks:
- Front-loads concrete subject in first 3-4 words
- Mobile 40-char safety and <= 60 chars total
- Max 2 ALL-CAPS words
- Bans vague hype words (insane, crazy, mind-blowing, secret, amazing, incredible, unbelievable)
- Scores 0-100 (target >= 90)
"""
import argparse
import json
import re
import sys
from pathlib import Path

BANNED_HYPE = {
    "insane", "crazy", "mind-blowing", "mindblowing", "secret", "secrets",
    "amazing", "incredible", "unbelievable", "shocking", "jaw-dropping",
    "epic", "viral", "ultimate", "game-changer", "gamechanger"
}

CONCRETE_ANCHORS = {
    "cave", "body", "clock", "brain", "1962", "1999", "1972", "eye", "eyes",
    "hours", "hour", "days", "day", "minutes", "minute", "alps", "harvard",
    "nobel", "melanopsin", "siffre", "sleep", "morning", "sunlight", "light",
    "midnight", "calendar", "neurons", "24", "120", "25", "63"
}


def score_title(title: str) -> dict:
    t = title.strip()
    n = len(t)
    words = re.findall(r"[A-Za-z0-9']+", t)
    first4 = [w.lower() for w in words[:4]]
    lower_words = [w.lower() for w in words]

    issues = []
    score = 100

    # Length rules
    if n > 60:
        issues.append(f"Exceeds 60 chars ({n})")
        score -= 25
    if n <= 40:
        mobile_safe = True
    elif n <= 48:
        mobile_safe = "borderline"
        score -= 4
    else:
        mobile_safe = False
        score -= 10

    # ALL CAPS check (allow short acronyms like NASA, DNA, SCN, 24h)
    all_caps = [w for w in words if len(w) >= 3 and w.isupper()]
    if len(all_caps) > 2:
        issues.append(f"Too many ALL-CAPS words: {all_caps}")
        score -= 15

    # Banned hype check
    hype_hits = [w for w in lower_words if w in BANNED_HYPE]
    if hype_hits:
        issues.append(f"Banned hype word(s): {hype_hits}")
        score -= 30

    # Concrete subject front-loaded in first 3-4 words
    front_concrete = [w for w in first4 if w in CONCRETE_ANCHORS or any(c.isdigit() for c in w)]
    if not front_concrete:
        issues.append("Concrete subject not front-loaded in first 4 words")
        score -= 15
    elif not any(w in CONCRETE_ANCHORS or any(c.isdigit() for c in w) for w in first4[:3]):
        score -= 3

    # Curiosity tension (negation, why, isn't, never, wrong, truth, lost, etc.)
    curiosity_cues = {"why", "isn't", "not", "never", "wrong", "lost", "lied", "actually", "really", "instead", "breaks", "drifts"}
    has_curiosity = any(w in lower_words for w in curiosity_cues) or ("?" in t)
    if not has_curiosity:
        issues.append("Missing strong curiosity gap / contradiction")
        score -= 10

    # Clean punctuation / no clickbait spam
    if t.count("!") > 1:
        issues.append("Excessive exclamation marks")
        score -= 10

    score = max(0, min(100, score))
    return {
        "title": t,
        "chars": n,
        "words": len(words),
        "mobile_40_safe": mobile_safe,
        "front_concrete": front_concrete,
        "all_caps_words": all_caps,
        "score": score,
        "pass_90": score >= 90 and n <= 60 and not hype_hits,
        "issues": issues,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--titles-json", type=Path, help="JSON list of title strings")
    ap.add_argument("--title", type=str, help="Single title string")
    args = ap.parse_args()

    if args.title:
        res = score_title(args.title)
        print(json.dumps(res, indent=2))
        sys.exit(0 if res["pass_90"] else 1)

    if args.titles_json:
        titles = json.loads(args.titles_json.read_text(encoding="utf-8"))
        results = [score_title(x) for x in titles]
        print(json.dumps(results, indent=2))
        sys.exit(0 if any(r["pass_90"] for r in results) else 1)

    ap.print_help()
    sys.exit(2)


if __name__ == "__main__":
    main()
