# Honest Production Audit — Lessplained Ep01

**Audit date:** 2026-12-24 (UTC)  
**Status:** **PARTIAL — NOT READY TO PUBLISH**

This audit distinguishes generated files, programmatic checks, and visual review. A generated file or a passing metadata check is not treated as proof of human watching, listening, factual approval, or publication readiness.

## 1. Delivered artifacts

| Artifact | Exact path | Observed result |
| --- | --- | --- |
| Long preview | `previews/long_preview_960x540.mp4` | 960×540, 24fps, 576.000s, H.264 `yuv420p`, 48kHz AAC; 79,218,377 bytes at the last encode |
| Short 1 preview | `previews/short_1_preview_540x960.mp4` | 540×960, 24fps, 55.292s, H.264 `yuv420p`, 48kHz AAC |
| Short 2 preview | `previews/short_2_preview_540x960.mp4` | 540×960, 24fps, 56.431s, H.264 `yuv420p`, 48kHz AAC |
| Short 3 preview | `previews/short_3_preview_540x960.mp4` | 540×960, 24fps, 55.833s, H.264 `yuv420p`, 48kHz AAC |
| Long master | `audio/master/long_master_48k.wav` | 576.000s; −14.6 LUFS integrated, −1.1 dBTP, LRA 2.4 |
| Short masters | `audio/master/short_1..3_master_48k.wav` | −14.6, −14.6, −14.5 LUFS; −1.1 dBTP |
| Long endcard | `audio/master/long_master_48k.wav` final 14.565s | Separate musical endcard after 561.435s narration |
| Native proofs | `visuals/proofs/` and `visuals/contact_sheets/` | 1080p stills and contact sheets generated and opened for review |
| Cloud smoke outputs | `render_project/smoke_out/` | 2.000s each, 30fps, native 1080p dimensions, H.264 `yuv420p`, 48kHz AAC |
| Offline project | `render_project/cloud_render.py`, `render_project/render.mjs` | Relative asset paths; multi-worker frame ranges; `--fps 30|60` forwarded |
| Preview page | `index.html` | Local relative preview/thumbnail/download paths; no external CDN |
| Draft upload copy | `upload-pack.md` | Titles, descriptions, chapters, sources, hashtags, pinned comments, social captions |

## 2. Programmatic QC results

- `qc/layout_qc.json`: **PASS**. 36 Long scenes; 8 scenes per Short; contiguous timelines; maximum sub-shot duration 7.45s on Long and below 3.6s on Shorts; no painter used more than twice; logo present in every sampled proof (36/36 Long, 16/16 each Short); no recorded label/caption safe-zone failures. The hero-span value is a **metadata bounding-box check**, not a pixel-segmentation measurement.
- `qc/media_qc.json`: **PASS**. All four previews probe with the expected dimensions, frame rate, duration, H.264 `yuv420p`, and 48kHz AAC. `freezedetect` reported 0 events and `blackdetect` reported 0 events on every preview.
- `qc/content_qc.json`: **PASS** after the correction pass. It independently records the three verbal loop handoffs (`when In`, `that Your`, `when On`) and the fly PER/TIM/DBT versus mammalian CLOCK/BMAL1–PER/CRY wording as present, with the old conflating wording absent. Human listening is still required; this remains an editorial check, not a substitute for hearing the audio.
- Audio: Long −14.6 LUFS / −1.1 dBTP; Short 1 −14.6 / −1.1; Short 2 −14.6 / −1.1; Short 3 −14.5 / −1.1. Isolated SFX stems peak at −26.0 dBFS; the maximum measured 50ms SFX-to-voice ratio is 9.34 dB (Long), below the QC limit of 12 dB.
- SRTs: Long 163 cues; Short 1 28; Short 2 19; Short 3 24. The parser found valid, ordered cues, and cue ends match the measured narration WAV durations within 0.0005s.
- Encoded loop-frame comparisons: mean absolute pixel differences of approximately 1.80, 1.94, and 2.14 on a 0–255 scale for Short 1/2/3. These are pixel comparisons, not proof of verbal seamlessness.
- 1080p smoke test: Long 1920×1080 and Shorts 1080×1920, all 30fps, 2.000s, valid non-zero duration and 48kHz AAC. **No full-length 1080p MP4 was rendered.**

## 3. Visual review performed

The following were opened and inspected in this session: the genuine logo asset, all three Long thumbnails, all three Short covers, the 200px/160px mobile glance sheets, native 1080p proof sheets, encoded preview contact sheets, loop pairs, and adjacent-frame motion boundary strips.

Observed positives: headline spelling is legible at full and mobile glance sizes; cover text remains in the intended upper safe area; the bottom-right duration-badge area is clear; the circular logo is rendered on Long and Shorts; the final Short frames no longer retain the end badge or captions.

Limitations: the illustrations are stylized AI artwork with anatomical abstraction; this review is not a certification of zero AI artifacts. The contact sheets are sampled frames, not a full real-time watch. Audio was measured programmatically but was not listened to in real time.

## 4. Publication blockers

### A. Verbal Short loop bridges — corrected; human listening still required

The narration sources, SRTs, and previews were rebuilt so each Short now ends with an open clause whose next word is the opening line's first word:

- `short_1` hands off with “…when In” back to “In nineteen sixty-two…”.
- `short_2` hands off with “…that Your” back to “Your eyes carry…”.
- `short_3` hands off with “…when On” back to “On September fourteenth…”.

`qc/content_qc.json` verifies the three handoffs case-insensitively (status PASS), and the corrected audio was re-synthesized with cue-level timing (Short 1/2/3 = 55.279s/56.431s/55.813s). A human must still listen to each Short in real time before calling it verbally seamless; programmatic text checks cannot prove how the join sounds.

### B. Molecular-clock wording — corrected; human listening still required

The Long narration now distinguishes the models: fruit flies run a PER/TIM/DBT feedback loop, while mammals and humans use CLOCK/BMAL1 to activate PER/CRY genes. `qc/content_qc.json` confirms both sentences and the absence of the old conflating sentence (status PASS). The Long was fully re-synthesized from the corrected source (163 cues, 561.435s) and all dependent timing, scenes, and previews were regenerated. A human must still listen to the corrected passages in real time.

### C. Full playback and final-master review — NOT COMPLETE

No full human real-time playback/listening review was performed, and no full-length 1080p master was rendered. The two-second smoke test verifies the cloud path only; it is not a full 1080p delivery.

### D. Asset/provenance review — publisher confirmation required

The logo file is present and visually matches the circular @Lessplained mark, and its download provenance is recorded. Independent authentication of channel ownership was not performed. Final AI artwork should also be checked at the actual upload size for artifacts.

## 5. Duration and copy notes

- The Long is **09:36**, within the hard 9:30–10:30 range but shorter than the preferred ~10-minute target. The narration is 561.435s and the separate endcard is 14.565s.
- `upload-pack.md` is a draft. Its public copy does not mention the narration engine or image-generation workflow. Synthetic-media disclosure must be reviewed and set by the publisher under current YouTube rules; no disclosure setting was applied here.

## 6. Package verification

- `final_package.zip`: **261,789,721 bytes**, 231 files, SHA-256 `54b93e4dd92fe2fc8d1bcb1f47f608d462229c92ef042d160005a3291a73b043`. The copies of `AUDIT.md`/`RUN_CHECKPOINT.md` inside the ZIP predate this hash line by one build; `package_manifest.json` beside the ZIP records the final hash.
- `qc/package_qc.json`: ZIP CRC/integrity PASS; no missing required entries; no `node_modules`, cache, or `.pyc` entries. The full listing is saved in `qc/unzip_list.txt`.
- `qc/extracted_zip_smoke.json`: **PASS** after extracting the ZIP to a separate directory, running a fresh `npm ci`, and executing `cloud_render.py --mode both --workers 1 --fps 30 --smoke-seconds 2`. All four extracted-project smoke outputs probed as native 1080p, 30fps, 2.000s, `yuv420p`, 48kHz AAC.
- `package_manifest.json` records the ZIP hash and package status. The ZIP is a partial delivery package for correction/cloud rendering, not a publish approval.

## 7. Status decision

Blockers A and B were corrected in this pass and verified programmatically (`qc/content_qc.json` PASS; regenerated narration, SRTs, scenes, and previews). Blockers C and D remain: no full human real-time watch/listen review, no full-length 1080p master, and no independent logo-ownership authentication. Because C and D remain — and because the corrected audio has not been heard by a human — the required status is **PARTIAL — NOT READY TO PUBLISH**. Do not upgrade to `PREVIEW-VERIFIED — READY FOR CLOUD 1080P RENDER` until the full preview review and provenance checks are complete.
