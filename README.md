# Quality_Episodes — Multi-Channel Video Production Monorepo

Central production repository for our three YouTube science & curiosity explainer channels:

| Channel | Folder | Handle / Brand | Status |
| --- | --- | --- | --- |
| **Outfactly** | [`outfactly/`](./outfactly/) | Fact-busting & sharp documentary explainers | Scaffolded — ready for setup |
| **Lessplained** | [`lessplained/`](./lessplained/) | [@Lessplained](https://www.youtube.com/@Lessplained) — Flat Vector Science Cosmos (`kurzgesagt-cosmos`), 1× 10-min 16:9 Long + 3× 55–60s 9:16 seamless-loop Shorts/week | **Active — Ep01 complete & preview-verified** |
| **One Weird Variable** | [`one_weird_variable/`](./one_weird_variable/) | Anomaly-driven physics, math & hidden variables | Scaffolded — ready for setup |
| **Shared Pipeline** | [`shared/`](./shared/) | Reusable rendering, QC, audio mastering, and style presets | Active |

## Repository Architecture

```text
Quality_Episodes/
├── README.md                              # Master studio overview
├── docs/
│   └── REPO_STRUCTURE.md                  # Multi-channel conventions & production SOP
├── .github/
│   └── workflows/
│       └── cloud-render-lessplained.yml   # GitHub Actions 1080p cloud renderer for Lessplained
├── shared/                                # Cross-channel engine, style presets, fonts & shared tooling
│   ├── package.json                       # Shared Node rendering dependencies (@napi-rs/canvas, ffprobe)
│   ├── style_presets/kurzgesagt-cosmos/   # Verified doorlessai/explainer-video style reference (MIT)
│   └── tools/                             # Cross-channel QC & utility scripts
├── outfactly/                             # Channel 1 workspace (brand, scripts, episodes)
├── lessplained/                           # Channel 2 workspace (@Lessplained)
│   ├── brand/                             # Official logo + provenance, fonts + OFL licenses, identity, style spec, topic bank
│   ├── assets/audio_library/              # CC0 BGM beds & 48kHz tactile SFX WAVs + licenses
│   ├── scripts/                           # Reusable end-to-end production & QC pipeline (Phases A–G)
│   └── episodes/ep01/                     # Episode 01 complete delivery package (final_package.zip, index.html, previews)
├── one_weird_variable/                    # Channel 3 workspace (brand, scripts, episodes)
└── LessPlained/Ep01/                      # Original prompt preserved untouched; points to ../../lessplained/episodes/ep01/
```

## Quick Start — Lessplained Ep01 Delivery

- **Interactive Preview Page:** Open [`lessplained/episodes/ep01/index.html`](./lessplained/episodes/ep01/index.html) locally in any browser (zero external CDNs).
- **Cloud-Render-Ready Archive:** [`lessplained/episodes/ep01/final_package.zip`](./lessplained/episodes/ep01/final_package.zip) — unzip and run `python3 cloud_render.py` (or trigger the `cloud-render-lessplained.yml` GitHub Actions workflow) to render full `1920×1080` (`long.mp4`) and `1080×1920` (`short_1.mp4`..`short_3.mp4`) at `30` or `60 fps`.
- **Audit & Polish Prompt:** See [`lessplained/episodes/ep01/AUDIT_AND_POLISH_PROMPT.md`](./lessplained/episodes/ep01/AUDIT_AND_POLISH_PROMPT.md) for the full honest technical/creative audit and ready-to-run video polish prompt.
