# Bundled Font Binaries & Licenses

All `.ttf` fonts are bundled locally from Google Fonts (`https://github.com/google/fonts`) under the **SIL Open Font License 1.1 (OFL)** so `cloud_render.py` runs 100% offline with zero network fetches:

| Font Family | File | Source Path | License File |
| --- | --- | --- | --- |
| Outfit (Geometric Display Sans) | `Outfit-Variable.ttf` | `google/fonts/ofl/outfit/Outfit[wght].ttf` | `LICENSE-OUTFIT-OFL.txt` |
| Space Grotesk (Technical Numbers & Labels) | `Spacegrotesk-Variable.ttf` | `google/fonts/ofl/spacegrotesk/SpaceGrotesk[wght].ttf` | `LICENSE-SPACEGROTESK-OFL.txt` |
| Inter (Clean Body / Captions) | `Inter-Variable.ttf` | `google/fonts/ofl/inter/Inter[opsz,wght].ttf` | `LICENSE-INTER-OFL.txt` |

All three font families were verified to register and measure accurately in `@napi-rs/canvas` (`GlobalFonts.registerFromPath`).
