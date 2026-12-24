#!/usr/bin/env python3
"""Content-specific hard checks that media/layout QC cannot prove.

These are editorial checks, not a substitute for source verification or a
real-time human listen.  The loop check verifies the actual final word and the
first opening word, rather than trusting a label in the script metadata.
"""
import json
import re
from pathlib import Path

EP = Path(__file__).resolve().parents[1] / "episodes" / "ep01"
scripts = json.loads((EP / "narration/scripts.json").read_text())
report = {"status": "FAIL", "checks": {}, "failures": []}


def words(text):
    return re.findall(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*", text)


for key in ("short_1", "short_2", "short_3"):
    item = scripts[key]
    spoken = item["spoken"].strip()
    opening_word = words(spoken)[0] if words(spoken) else ""
    # The final clause is allowed to contain a colon, but must not end with
    # sentence punctuation.  This is the clause that will meet the opening on
    # a verbal loop.
    final_clause = re.split(r"[.!?]\s+", spoken)[-1].strip()
    final_word = words(final_clause)[-1] if words(final_clause) else ""
    bridge = item.get("loop_bridge", "").lower()
    next_word = item.get("loop_next_word", "").lower()
    declared_handoff = item.get("loop_handoff", "").lower()
    actual_handoff = f"{final_word} {opening_word}".lower()
    passed = (
        not spoken.endswith((".", "!", "?"))
        and final_word.lower() == bridge
        and opening_word.lower() == next_word
        and actual_handoff == declared_handoff
        and bridge in {"when", "that"}
    )
    report["checks"][key] = {
        "opening_word": opening_word.lower(),
        "final_clause": final_clause,
        "final_word": final_word.lower(),
        "declared_bridge": bridge,
        "declared_next_word": next_word,
        "declared_handoff": declared_handoff,
        "actual_handoff": actual_handoff,
        "verbal_loop_pass": passed,
        "human_listen_required": True,
    }
    if not passed:
        report["failures"].append({"code": "verbal_loop_bridge", "message": key})

long_spoken = scripts["long"]["spoken"]
long_sentences = re.split(r"(?<=[.!?])\s+", long_spoken)
fly_sentence = any(
    "fruit flies" in s.lower()
    and all(name in s for name in ("PER", "TIM", "DBT"))
    and "feedback loop" in s.lower()
    for s in long_sentences
)
mammal_sentence = any(
    "mammals and humans" in s.lower()
    and "CLOCK" in s and "BMAL1" in s and "PER" in s and "CRY" in s
    and "nearly every cell" in s.lower()
    for s in long_sentences
)
conflating_sentence = any(
    "PER, TIM, and DBT" in s and "nearly every cell" in s.lower()
    for s in long_sentences
)
old_wording_present = "Proteins called PER, TIM, and DBT" in long_spoken
molecular_pass = fly_sentence and mammal_sentence and not conflating_sentence and not old_wording_present
report["checks"]["long_molecular_wording"] = {
    "pass": molecular_pass,
    "fly_per_tim_dbt_sentence": fly_sentence,
    "mammalian_clock_bmal1_per_cry_sentence": mammal_sentence,
    "conflating_sentence_present": conflating_sentence,
    "old_wording_present": old_wording_present,
}
if not molecular_pass:
    report["failures"].append({
        "code": "molecular_wording",
        "message": "Long must separately identify the fly PER/TIM/DBT loop and mammalian CLOCK/BMAL1–PER/CRY loop",
    })
report["status"] = "FAIL" if report["failures"] else "PASS"
report["scope"] = "Editorial content checks; not a substitute for source verification or human listening."
(EP / "qc/content_qc.json").write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
raise SystemExit(1 if report["failures"] else 0)
