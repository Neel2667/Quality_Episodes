# Multi-Channel Repository Structure & Production Conventions

This monorepo (`Quality_Episodes`) powers three YouTube channels from one clean repository while keeping each channel's brand identity, assets, scripts, and episodes strictly isolated and self-contained.

## Design Principles
1. **Channel Isolation (`<channel>/`):** Each channel (`outfactly/`, `lessplained/`, `one_weird_variable/`) owns its own `brand/`, `assets/`, `scripts/`, and `episodes/epXX/` folders.
2. **Shared Infrastructure (`shared/`):** Shared Node dependencies (`@napi-rs/canvas`, `@ffprobe-installer/ffprobe`), style references, and reusable utilities live in `shared/`. Every episode package (`final_package.zip`) remains **100% self-contained** so it can render offline in GitHub Actions (`cloud-renderer`) with zero dependency on repo-wide state.
3. **Reproducible Episode Layout (`<channel>/episodes/epXX/`):**
   - `RUN_CHECKPOINT.md` & `run_manifest.md` — honest phase completion & provenance logs.
   - `research_ledger.md` & `topic_selection.md` — verified primary sources, duplicate check, scoring rubric.
   - `blueprint.md` & `narration/` — retention architecture, full Long + 3 Short scripts, `CAPFIX` replacement map, 3-Short differentiation matrix.
   - `audio/` — mastered `-14.5 LUFS` `48 kHz` audio (`long_master.wav` / `.flac`, `short_1..3_master.wav` / `.flac`) plus separate `voice/`, `music/`, and `sfx/` stems + validated `.srt` files.
   - `visuals/` — `visual_shots.json`, `visual_coverage.json`, `1080p` style proofs, contact sheets, loop-match pairs, motion continuity strips.
   - `thumbs/` — AI-generated `1280×720` Long thumbnails (`< 1.8 MB`) + `1080×1920` Short covers (`< 1.8 MB`).
   - `previews/` — playable `540p @ 24fps` MP4 previews (`960×540` Long + `540×960` Shorts `1–3`).
   - `render_project/` — self-contained offline 1080p render project (`cloud_render.py`, `package.json`, `render.mjs`, `engine.mjs`, `qc.mjs`, bundled fonts, logo, mastered audio, SRTs, thumbs).
   - `qc/` — hard-fail (`exit 1`) QC reports (`layout_qc.json`, `media_qc.json`, `anti_slop_audit.md`).
   - `upload-pack.md`, `index.html`, `final_package.zip`, `AUDIT_AND_POLISH_PROMPT.md`.
4. **Git Hygiene:** Heavy ML weights (`.cache_models/`), virtual environments (`.venv/`), and `node_modules/` are gitignored; deliverables and source code stay organized and tracked.
