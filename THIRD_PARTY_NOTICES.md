# Third-party notices

Started in stages 14 to 16 (site) and completed in stage 19; the font check below was added in the second stage 19 pass, and the font license texts in a later stage 15 pass. Terms for the data, models and Python packages, which this package downloads but does not ship, are in `DATA_AND_LICENSES.md`.

## Design method

- unslop by Damir Sokolovsky (https://heydamir.design/unslop, https://github.com/heydamir/unslop), commit 620163e, licensed CC BY 4.0. Its SKILL.md, references/signs.md and references/tokens.md guided the site's spacing, color, type and motion and the screenshot review in `website/UNSLOP_REVIEW.md`. No unslop file is copied into this package. Credit as the license asks: "unslop by Damir Sokolovsky (@heydamir), CC BY 4.0."

## Fonts shipped in website/dist

- Atkinson Hyperlegible Next, Fontsource package @fontsource/atkinson-hyperlegible-next 5.3.0 (font version v7). SIL Open Font License 1.1. Copyright 2020-2024 The Atkinson Hyperlegible Next Project Authors (https://github.com/googlefonts/atkinson-hyperlegible-next). The license text ships in the package as `LICENSE` and with the site as `LICENSE-atkinson-hyperlegible-next`.
- Atkinson Hyperlegible Mono, Fontsource package @fontsource/atkinson-hyperlegible-mono 5.3.0 (font version v8). SIL Open Font License 1.1. Copyright 2020-2024 The Atkinson Hyperlegible Mono Project Authors (https://github.com/googlefonts/atkinson-hyperlegible-next-mono). The license text ships in the package as `LICENSE` and with the site as `LICENSE-atkinson-hyperlegible-mono`.

## License text beside the fonts

- The OFL-1.1 asks that each copy of the fonts carries the copyright notice and the license. Checked on 2026-12-01 (stage 19) by reading the name table of the 5 `.woff` files in `website/dist/assets/` with a standard-library script: all 5 carry the copyright notice (name ID 0, the lines above) and the license URL https://openfontlicense.org (name ID 14), and none carries the license text (name ID 13 absent). The 5 `.woff2` files were not decoded (no Brotli decoder on this laptop).
- Added on 2026-12-01 (stage 15): `website/public/LICENSE-atkinson-hyperlegible-next` (4,599 bytes, sha256 474a034e99845062...) and `website/public/LICENSE-atkinson-hyperlegible-mono` (4,609 bytes, sha256 05327050630a640e...), unchanged copies of each package's `LICENSE`. Each equals `package/LICENSE` in the 5.3.0 registry tarball whose sha512 matches the `integrity` field in `website/package-lock.json`. The two differ only in their first line, the copyright notice; the rest is the OFL-1.1 text.
- The build copies both into `website/dist/`, beside `index.html` and `404.html`, the pages that load the 10 font files in `dist/assets/`. After the rebuild at 10:54 IST both files in `dist/` are byte-identical to the Fontsource `LICENSE` files.

## Build tools (not shipped in the built site)

- Vite 7.3.8, MIT license.
- TypeScript 5.9.3, Apache License 2.0.

## Not used

- The paper's code (https://github.com/davidthfarr/ChainEnsembles, commit 37d946b) has no license. It was read privately and none of it is copied here (claim C23).

## Python runtime (installed from the lockfile, not shipped)

- mlx 0.32.5 (MIT), mlx-lm 0.32.2 (MIT), numpy 2.5.5 (BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0), pandas 3.1.2 (BSD-3-Clause), scikit-learn 1.9.1 (BSD-3-Clause), scipy 1.18.1 (BSD License), pytest 9.2.0 (MIT).

## Our code

- MIT (`LICENSE`). No dependency requires a different license for it.
