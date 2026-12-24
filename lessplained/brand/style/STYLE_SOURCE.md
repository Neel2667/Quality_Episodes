# Visual Style Provenance — `kurzgesagt-cosmos`

- **Style ID:** `kurzgesagt-cosmos` (`Flat Vector Science Cosmos` / `高饱和扁平矢量宇宙科普`)
- **Upstream Repository:** `https://github.com/doorlessai/explainer-video`
- **Verified `main` Commit SHA:** `2bb84a407dbe7786ad60a839d05f4fae7e08519c`
- **Directory Last Commit (from GitHub UI):** `faf246d1cef84d67c8eadcccf9927759be2d7ffb` (`Dec 13, 2026`)
- **Verified Upstream Files:**
  - `styles/kurzgesagt-cosmos/STYLE.md` (`5,051 bytes`) -> saved in `lessplained/brand/style/STYLE.md` and `shared/style_presets/kurzgesagt-cosmos/STYLE.md`
  - `styles/kurzgesagt-cosmos/style.json` (`2,174 bytes`) -> saved in `lessplained/brand/style/style.json` and `shared/style_presets/kurzgesagt-cosmos/style.json`
  - `styles/kurzgesagt-cosmos/demo/index.html` (`42,526 bytes`) -> saved in `shared/style_presets/kurzgesagt-cosmos/reference_demo_index.html`
- **Upstream License:** MIT (`SPDX: MIT`, verified via GitHub License API).
- **Porting Strategy:** Native resolution-independent `@napi-rs/canvas` 2D vector renderer (`engine.mjs`) preserving full `kurzgesagt-cosmos` craft rules: broad rounded Bézier shapes, dark-neighbor contrast separation (zero uniform black cartoon outlines), 2-tone shadow planes, beveled metallic shading, top-left specular rim highlights, 3 depth planes per scene, crisp geometric sans typography (`800` Outfit / Space Grotesk), and exact `1920×1080` / `1080×1920` safe margins.
