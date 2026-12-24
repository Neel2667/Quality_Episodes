# Run Manifest — Lessplained Episode 01 (`ep01`)

- **Run Date (UTC):** `2026-12-24`
- **Channel:** `@Lessplained` (`https://www.youtube.com/@Lessplained`)
- **Repository:** `Neel2667/Quality_Episodes` (branch `arena/9d8c4af4-quality-episodes`)
- **Run Mode:** Manual — Two-Stage Split Pipeline (Preview-Inside + Full-Quality-Outside)
- **Target Package:** 1× Long (`~10:00`, native `16:9`) + 3× distinct seamless-loop Shorts (`55–60s`, native `9:16`) on the same topic.

## Phase A Capability Gate (Verified Upfront)

| Capability | Status | Observed Evidence |
| --- | --- | --- |
| Live Google Topic Sheet | **VERIFIED** | Fetched `https://docs.google.com/spreadsheets/d/1ew81ivEAmElaWi7EygYbgsMmPWIvJ7UwQuFqtvVILso/export?format=csv&gid=0` via `fetch_page` -> HTTP success, `Sheet1`, 1 row: `The Lake That Killed 1,746 People Overnight \| Globalwire`. |
| Live `@Lessplained` YouTube Channel | **VERIFIED** | Fetched `/@Lessplained`, `/@Lessplained/videos`, and `/@Lessplained/shorts` via `fetch_page` -> 25 existing Long & Short catalog entries captured for duplicate prevention. |
| Web Research (`web_search` + `fetch_page`) | **VERIFIED** | Queried and verified primary/authoritative sources (PubMed, *Science* 1999, *Science* 2002, NobelPrize.org 2017, NCBI StatPearls, New Scientist, Harvard Gazette, WHO IARC Vol. 124). |
| Genuine Circular `@Lessplained` Logo | **VERIFIED** | Downloaded `lessplained/brand/logo.png` (`130,187 bytes`, `900×900`, sha256 `781ac5d51fde81c80c8089a1c474524143f843daa629c7d825f2952cdf11907a`) from `Neel2667/lessplained-video-kit/blob/main/assets/brand/logo.png` ("Official @Lessplained YouTube avatar"). Visually inspected. |
| AI Image Generation (Thumbnails & Short Covers) | **VERIFIED** | `generate_image` tool available in this session (verified in Phase C before rendering). |
| Node.js & `@napi-rs/canvas` + `ffprobe` | **VERIFIED** | Node `v22.22.3`; `@napi-rs/canvas` installed (`shared/node_modules`, verified `createCanvas` + `GlobalFonts`); `@ffprobe-installer/ffprobe` (`N-66595-gc2b38619c0-static`) installed and verified. |
| Python 3.11 & FFmpeg | **VERIFIED** | Python `3.11.2`; `.venv` with `numpy`, `scipy`, `soundfile`, `pillow`, `imageio-ffmpeg` (`ffmpeg n9.0.2-17-g2a571b6068-20260930`). |
| Kokoro-ONNX (`am_michael`, speed `0.98`) | **VERIFIED (with honest note)** | `kokoro-onnx 0.6.1`, `misaki[en]`, `espeakng-loader` installed in `.venv`. Because sandbox outbound network restricts release downloads from `release-assets.githubusercontent.com`, standard `kokoro-v1.0.onnx` + `voices-v1.0.bin` URLs returned SSL connection refusal; instead, we assembled the genuine Apache-2.0 `Kokoro-82M-v1.0-ONNX` quantized weights (`kokoro-82m-v1.0-q8.onnx`, 92 MB, sha256 `fbae9257e1e05ffc727e951ef9b9c98418e6d79f1c9b6b13bd59f5c9028a1478` from npm `kokoro-q8-shards`) and genuine `am_michael.bin` voice embedding (`510×256 float32` from npm `kokoro-local-runtime`) and verified live synthesis (`24 kHz`, clear speech waveform, `rms=0.0575`). Our `kokoro_tts.py` supports BOTH standard `kokoro-v1.0.onnx` + `voices-v1.0.bin` (for external/cloud runs) AND this verified local ONNX model. |
| `doorlessai/explainer-video` (`kurzgesagt-cosmos`) | **VERIFIED** | Verified `styles/kurzgesagt-cosmos/STYLE.md` (`5,051 B`, sha256 `3d5c891e...`) and `style.json` (`2,174 B`, sha256 `28bd0213...`) at `main` commit `2bb84a407dbe7786ad60a839d05f4fae7e08519c` (MIT). |
| Optional Diagnostic Aid (`Leonxlnx/cinetic`) | **VERIFIED** | Confirmed `Leonxlnx/cinetic/skills/cinetic-studio/SKILL.md` accessible (used strictly as optional QC/diagnostic reference, never overriding `kurzgesagt-cosmos` style). |
| Bundled Fonts (`.ttf` + OFL) | **VERIFIED** | `Outfit-Variable.ttf`, `Spacegrotesk-Variable.ttf`, `Inter-Variable.ttf` + SIL OFL licenses downloaded from `google/fonts` and verified in `@napi-rs/canvas`. |
| CC0 Audio Library | **VERIFIED** | 7 CC0 BGM beds + 18 CC0 48kHz WAV SFX + license files pulled from `Neel2667/lessplained-video-kit`. |
| ZIP (`zip`/`unzip`) & Workspace Persistence | **VERIFIED** | `/usr/bin/zip`, `/usr/bin/unzip` available; `/home/user/Quality_Episodes` persistent. |

## Observed Sandbox Constraints (Honest Disclosure)
- **CPU/RAM:** `2 vCPU`, `3.8 GiB RAM`, `20 GiB` free disk.
- **Outbound Hosts from Bash:** Restricted to `github.com`, `codeload.github.com`, `api.github.com`, `registry.npmjs.org`, `pypi.org`, `files.pythonhosted.org` (Arena's `fetch_page` and `web_search` tools have broader web access for Google Sheets, YouTube, and scientific sources).
- **System `ffmpeg`:** Not preinstalled in `/usr/bin/ffmpeg`; resolved cleanly via `imageio-ffmpeg` (`ffmpeg n9.0.2`) and `@ffprobe-installer/ffprobe` (`N-66595-gc2b38619c0-static`).
- **Human Real-Time Playback:** Generated `1080p` style proofs, encoded contact sheets, loop-match frames, motion continuity strips, and AI thumbnails/covers were opened and inspected. Full real-time audio-visual human playback was **not** performed. Current status is `PARTIAL — NOT READY TO PUBLISH`; see `AUDIT.md` and `RUN_CHECKPOINT.md`.

## Continuation production checkpoint (2026-12-24)
- Final Long timeline is 576.000s: 561.435s narration (163 cues, corrected molecular wording) plus a separate 14.565s musical endcard.
- Final Short master durations are 55.279s, 56.431s, and 55.813s (28/19/24 cues) with corrected verbal loop handoffs (`when In`, `that Your`, `when On`). Preview MP4s were re-rendered from the corrected timing and probed successfully.
- `qc/layout_qc.json`, `qc/media_qc.json`, and `qc/content_qc.json` are PASS for their programmatic checks. The 1080p cloud smoke test produced four valid 2.000s outputs; no full 1080p master was rendered.
- The molecular-clock wording and Short loop-bridge corrections are complete and machine-verified. Publication remains blocked by the missing human real-time watch/listen review and the logo-provenance confirmation documented in `AUDIT.md`.
