# @Lessplained — Channel Production Workspace

**Channel:** [@Lessplained](https://www.youtube.com/@Lessplained)
**Visual Style:** Flat Vector Science Cosmos (`kurzgesagt-cosmos`, ported to resolution-independent `@napi-rs/canvas`)
**Cadence:** 1× 9:30–10:30 native 16:9 Long video + 3× 55–60s native 9:16 seamless-loop Shorts (spaced 1 day apart) on the same topic.

## Workspace Contents
- `brand/`
  - `logo.png` & `logo_provenance.md` — Circular `@Lessplained` logo asset with recorded download provenance; independent channel-ownership authentication remains a publisher check.
  - `IDENTITY.md`, `THEME.json`, `TOPICS.json` — Brand rules, palette, and synced topic registry (including live Google Sheet & live YouTube duplicate log).
  - `style/STYLE.md`, `style/style.json`, `style/STYLE_SOURCE.md` — Verified `kurzgesagt-cosmos` specification from `doorlessai/explainer-video`.
  - `fonts/` — Bundled `.ttf` font binaries (`Outfit`, `SpaceGrotesk`, `Inter`) + SIL OFL licenses.
- `assets/audio_library/` — CC0 loopable BGM beds & 48kHz tactile SFX WAVs + license files (sourced from `Neel2667/lessplained-video-kit`).
- `scripts/` — End-to-end production pipeline tools (Phase A capability gate, Phase C linters, Phase D script linter, Phase E Kokoro-ONNX TTS & audio mastering, Phase F/G `@napi-rs/canvas` engine, layout QC, media QC, cloud-render template).
- `episodes/` — Weekly episode production workspaces and delivery packages (`ep01/`, ...).
- `episodes/ep01/` — Current Ep01 preview, offline render project, `index.html`, `upload-pack.md`, `RUN_CHECKPOINT.md`, `AUDIT.md`, and `POLISH_PROMPT.md`. Current status: **PARTIAL — NOT READY TO PUBLISH** (see the audit).
