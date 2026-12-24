# Prompt for the Next Video-Polishing Pass

You are the creative director, factual editor, animation director, audio producer, and QC lead for @Lessplained. Take the existing Ep01 package in `/home/user/Quality_Episodes/lessplained/episodes/ep01` and polish it without discarding the verified research, locked packaging, or working render pipeline.

## Starting point

- Topic: Michel Siffre's cave experiments and why the human body clock is not exactly 24 hours.
- Primary title: `Why Your Body Clock Isn't 24 Hours`.
- Existing files: `narration/`, `audio/`, `visuals/visual_shots.json`, `render_project/`, `previews/`, `thumbs/`, `research_ledger.md`, `AUDIT.md`.
- Current status is **PARTIAL — NOT READY TO PUBLISH**. Do not claim that a video was watched, an asset was verified, or a render succeeded unless you actually run and observe the relevant check.

## Required corrections

1. **Fix the molecular-clock science — APPLIED 2026-12-24; verify, do not redo.** The Long narration now distinguishes the Drosophila PER/TIM/DBT feedback loop from the mammalian CLOCK/BMAL1–PER/CRY mechanism and does not imply that DBT is the mammalian protein. `narration/scripts.json`, `narration/long_script.md`, the spoken audio, `audio/long.srt`, and scene timing were regenerated from the corrected source, and `qc/content_qc.json` passes. If you touch the wording again, re-run pronunciation and factual checks against `research_ledger.md`; do not invent a source or quotation.
2. **Make all three Shorts genuinely verbally seamless — APPLIED 2026-12-24; verify, do not redo.** Each Short now ends on an incomplete clause whose next word is Word 1 of its opening line (`when In`, `that Your`, `when On`), with matching opening visuals. Narration, SRTs, and burned-in caption groups were regenerated and all three remain within 55–60s (55.279s/56.431s/55.813s). `qc/content_qc.json` verifies the handoffs; a human must still listen to the joins in real time.
3. **Preserve the distinct Short angles.** Short 1 is the failed prediction/cave-calendar story; Short 2 is the hidden retinal light sensor; Short 3 is the 36-hour-day/NASA anomaly. Do not turn them into crops or copies of the Long.
4. **Polish the vector art without weakening the pipeline.** Use the existing resolution-independent `@napi-rs/canvas` engine. Increase scene-specific visual storytelling where the current generic planet/orb/clock compositions repeat. Keep full-bleed environments, large heroes, stable text safe zones, genuine sub-shot composition changes, deterministic global-time motion, and periodic Short motion. Do not introduce modulo teleportation, static slides, floating cards, or post-hoc fake shot slicing.
5. **Review captions and motion.** Keep Short caption pop groups to 1–3 words in y=74–82% with the right 18% clear. Keep the circular logo on every video. Verify the subscribe pill only on Long during 250–295s. Inspect adjacent encoded frames at real sub-shot boundaries and repeating traveler cycles.
6. **Recheck the audio.** Preserve separate voice/music/SFX stems, sidechain priority, 48kHz masters, approximately −14.5 LUFS integrated, true peak at or below −1.0 dBTP, and the SFX stem ceiling/ratio limits. Listen to the corrected narration in real time; check numbers, names, units, and the new loop endings.
7. **Recheck packaging assets.** Inspect every thumbnail/cover at full size and mobile glance size for spelling, contrast, safe areas, and artifacts. Confirm the logo's provenance with the publisher; do not claim independent channel authentication unless it is actually performed.

## Required verification and delivery

Run and save fresh reports; never merely edit an old PASS report:

```bash
python3 lessplained/scripts/script_lint.py --scripts-json lessplained/episodes/ep01/narration/scripts.json
python3 lessplained/scripts/content_qc.py
python3 lessplained/scripts/audio_mix.py && python3 lessplained/scripts/finalize_audio.py
python3 lessplained/scripts/build_visual_shots.py
node lessplained/scripts/qc.mjs --shots lessplained/episodes/ep01/visuals/visual_shots.json --proof-root lessplained/episodes/ep01/visuals/proofs --out lessplained/episodes/ep01/qc/layout_qc.json
python3 lessplained/scripts/render_previews.py
python3 lessplained/scripts/make_qc_sheets.py
python3 lessplained/scripts/media_qc.py --previews-dir lessplained/episodes/ep01/previews --smoke-dir lessplained/episodes/ep01/render_project/smoke_out --out lessplained/episodes/ep01/qc/media_qc.json
python3 lessplained/scripts/package_delivery.py
```

Render fresh 540p previews and a bounded 1080p smoke test using the existing `cloud_render.py` workflow. Then perform a full human real-time watch/listen review of all four previews and, if full masters are produced, all four 1080p outputs. Verify `unzip -l` contents and byte counts for the final ZIP.

Only after all corrections and checks pass may you report `PREVIEW-VERIFIED — READY FOR CLOUD 1080P RENDER` (or `READY` if full 1080p masters were also rendered). Otherwise retain `PARTIAL — NOT READY TO PUBLISH` and list the exact remaining blocker.
