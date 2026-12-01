# Study site

Static site for this study: the paper, the reproduction, the extension with its measured result on the 3,747 evaluation tweets, and the order comparison tool (development slice).

## Build

```
npm ci
npm run build    # python3 build/project_data.py, then vite build into dist/
npm run check    # python3 build/check_projection.py: every data.json field against claims.json and results/
```

- `build/project_data.py` writes `public/data.json` from `claims.json`, `results/dev/dev-1-k4/analysis.json` (the application's orders and single links) and `results/extension/run-1/analysis.json` (the primary result drawn on the outcome-rules axis). It stops if a validation in `results/*-validation.json` did not pass or one of its inputs changed; a hash list (`*.sha256`) among those inputs may only have gained lines at its end, and the build prints them. It also copies `../tools/check_export.py` into `public/`, so the site serves the checker next to `data.json`.
- `public/LICENSE-atkinson-hyperlegible-next` and `public/LICENSE-atkinson-hyperlegible-mono` are unchanged copies of the `LICENSE` file of each Fontsource package: the font's copyright line and the full SIL Open Font License 1.1. Vite copies `public/` into `dist/`, so the built site carries both texts beside the pages that load the fonts. Copy them again if a font package changes version.
- In a public release the private label files and the shared dataset cache are absent. Build there with `SITE_PUBLIC_BUILD=1 npm run build`, which lists those inputs as not checked instead of stopping.
- `SITE_BASE` sets the path the host serves the site under (default `./`), for example `SITE_BASE=/chain-order/ npm run build`.
- `build/order_claims.py` wrote claims C25 to C49 (single links and the 24 orders) into `claims.json` and `CLAIMS.md`. Rerun it only if the analysis file changes.

## Check

- QA: `cd <toolkit>/qa && node qa.mjs <package>`, configured by `qa.config.json`. Reports go to `../qa/`. The runner's full-page images stop being complete past 16,384 px, so `node ../tools/qa_segments.mjs` (from `website/`) captures the tall states in segments into `../qa/segments/` and saves the rendered page for the claims scan (`../qa/rendered/`). `node ../tools/qa_overlap.mjs` checks the figure labels for collisions at 30 widths and in the two enlarged-text states (`../qa/overlap.json`). `../tools/site_qa.sh` runs the build, the QA runner and both scripts in one heavy slot.
- Export: the Download button saves `order-comparison.json`. Check it with `python3 tools/check_export.py order-comparison.json` from the package root, or with the bundled copy: `python3 check_export.py order-comparison.json --data data.json`.

## Design

`UI-SPEC.md` (written before the code), `palette.json` (contrast pairs, checked by `prt contrast`), `design-entry.json` (registry entry, checked by `prt registry-check`) and `UNSLOP_REVIEW.md` (screenshot review). `src/base.css` comes from the site starter and loads before `src/style.css`. On a page column narrower than 32em the application starts closed and the first screen's action opens it. Layout switches are container queries in em, so the routing slips stack the model name above the counts, and each metric label above its value, when enlarged text leaves the slip narrow.
