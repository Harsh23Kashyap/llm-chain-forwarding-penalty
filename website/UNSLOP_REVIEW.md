# Unslop review

Method: unslop by Damir Sokolovsky (CC BY 4.0, commit 620163e): `SKILL.md`, `references/signs.md` and `references/tokens.md`. I read the QA screenshots in `qa/screenshots/` as images, in viewport-sized crops, in two rounds.

- Round 1, after QA run 3 (41 of 41 checks passing): `desktop-home.png` (four crops), `phone-home.png` (two crops), `desktop-dark.png` (two crops).
- Round 2, after the fixes below: the application section on desktop, `step-play-the-relay.png`, the application section in dark mode, and the order strip on a phone.

QA runs: run 1 failed 4 of 41 checks (text overflow at 200% and 250%, and Lighthouse layout shift 0.93 on mobile and 0.85 on desktop). Run 2 failed 1 of 41 (250% text on a phone). Runs 3 to 6 passed 41 of 41. The reports of runs 1 to 5 are in `qa/history/`, and the console logs are `qa/run-1.log` to `qa/run-6.log`. Run 6 is the final one, after every fix on this page.

## Direction

- Product: an independent check of a published annotation method, plus a planned measurement that has not run.
- Character: exact, patient, plain-spoken.
- World: a routing slip on an annotation desk. Ink on cool paper, one highlighter.
- Moments: the order strip and the routing slip of the selected order.
- Signature: the amber highlighter mark for what a link kept and for order A.

## Signs found in round 1, and the fix

1. Copy, saved example: the heading "Saved example: the order fixed in the protocol" was followed by the slip's own line "Fixed in the protocol for the paired tests." That line now appears only on the Order A slip.
2. Chart, forward chain and random forwarding rows: the labels "mean 55.70" and "mean 49.85" sat inside the rows, and order ticks crossed them. The means moved into the row label column, with a small triangle on the track.
3. Chart, single links row: the dashed average-single-link line ran through the label "Qwen2.5-1.5B 41.42". The reference lines now cross only the three order rows.
4. Surfaces: a 4px ink stripe ran down the left of the status card and of the checks block, the usual callout template. Both stripes are gone. The status card is a hairline card, and the checks block has a heading.
5. Meta: claim tags such as "C13, clean rerun" broke across lines and left "C13," at the end of a line. The tags are inline blocks now, so they wrap as a unit.
6. Layout: the Order B card stretched to the height of Order A and left an empty band under its evidence row. The cards now align to the top.
7. Copy, export note: the checker command wrapped in the middle of a sentence. It now sits on its own line.
## Found in round 2 and the checklist pass

- Spacing: the pin labels in the strip were spaced 22px apart, which is off the 4px grid. They are 24px apart now.
- Console: Lighthouse logged a 404 for `/favicon.ico` (best practices 96). The pages now carry an inline SVG icon, the wordmark's two squares, and best practices is 100.
- Phones: the figure note repeated the dashed-line values that the narrow layout already lists under the strip. The note is hidden in the narrow layout.
- The /humanizer pass over the static copy changed five strings: "Main result: not measured yet" became "No main result yet". "The file names both orders" read as a noun phrase and became "The file lists both orders". "Where the answer will be read" became "The outcome rules on one axis". "The value sits at" became "Source of the values". The evidence intro claimed that every factual sentence on the page is a claim, which is false for the method and limits text, so it now says that every result and count comes from a claim and that tagged sentences quote their claim word for word. Claim sentences were not edited: they are filled from claims.json at load time.

## Checked and absent

Groups from `signs.md`, all checked:
- Surfaces and color: no hue gradients, glows, blobs, glass or neon borders.
- Type: no gradient text, no uppercase tracked labels, no italic, weights 400, 500 and 600 only.
- Icons and components: no emoji, no badges, no pills.
- Copy: no exclamation marks and no hype words.
- Motion: no looping motion, no `transition-all` and no hover scaling.
- Data: no placeholder numbers. A scan of the rendered page with every disclosure open (`qa/rendered/index.html`, step numbers and file pointers removed) finds no number outside claims.json.

The accent is used for order A, the kept share of each link and the focus ring, and nowhere else. The wordmark is text plus two flat squares in solid amber and ink.

## Checklist (SKILL.md)

- Direction written and followed: yes, in `UI-SPEC.md`.
- 4px scale: spacing and sizes are rem steps of 4px. The odd values are the 5px and 7px borders that draw the mean triangle, which the rule allows for exact centering. One exception is stated rather than fixed: rows inside 24px-padded cards keep the 10px row radius from tokens.md, where the nested-radius formula would give 4.
- One ink ramp, three text roles, one accent with measured contrast: yes, 44 of 44 pairs pass in `qa/contrast.txt`.
- Numbers: tabular figures everywhere. F1 values carry two decimals and counts are integers, exactly as in claims.json.
- Motion: one curve, cubic-bezier(0.22, 1, 0.36, 1). The relay playback is user-started, has 4 steps, pauses on hidden tabs and is replaced by the static slip under reduced motion.
- Template check: the strip of 24 orders, the received and kept counts and the routing slips only make sense for this study. With another product's name swapped in, the page would not fit.

## Left as is

- On phones the native select cuts off long order names. The full order is in the slip right below it.
- Lighthouse SEO is 60 because of the deliberate `noindex`. It is not a QA gate.
- No spoken screen-reader session (VoiceOver or NVDA) and no usability test with people were run. The QA report lists both as unverified.

## Round 3, after the evaluation run and the final verification (2026-12-01)

Method as above. Every segment in `qa/segments/` was read as an image: 49 of 49 (desktop with every disclosure open 10, tablet 11, phone 17, tablet at 200% text 4, phone at 250% text 7), plus the six step images, the home, dark and light captures and the 404 page at 250% text. The segments are byte-identical to the ones the final QA run wrote (`qa/segments/index.json`).

The three defects from VERIFICATION.md, Website quality:

1. Text resize. A routing slip narrower than 26em now stacks: step number and model name on the first line, then the counts across the full slip width, then the bar, and each metric label above its value. `overflow-wrap: anywhere` is gone from the names; a name breaks only after a hyphen, and the counts break only at spaces. Page gutters and card padding are capped in vw, so 250% text on a 390 px phone leaves a 358 px column instead of 310 px (and 325 px instead of 188 px inside the status card). Long words hyphenate only when the page column is narrower than 20em, words under 10 letters never, code never. The hero, picker and slip columns switch with em container queries instead of px media queries, so they follow enlarged text too.
2. Missing views. `tools/qa_segments.mjs` captures the five tall states in segments of 2,400 px (expanded) and 4,000 px (large text), each under the 16,384 px capture limit. The end of the evidence list (C57), the open sources and licenses section and the footer are in `desktop-expanded-09.png` and `-10.png`, `tablet-expanded-11.png` and `phone-expanded-16.png` and `-17.png`; at large text the closed sections and the footer are in `tablet-text-200-04.png` and `phone-text-250-07.png`. The toolkit runner's own full-page images of four states are still taller than 16,384 px and repeat the page top past that line; the segments replace them for review.
3. Choose-order steps. `qa.config.json` focuses each select before choosing, so both step images show the order strip, the two selects and both slips, with the changed order in each (sha256 dd8d42090e4b and d457d9985d82).

Signs found in this round, and the fix:

- Surfaces: every evidence pointer sat in its own bordered, padded card inside its claim's card, because the claim-card rule also matched the nested pointer list. Pointers are a plain list now; on the same content that took the desktop page with every disclosure open from 25,387 to 21,259 px.
- Table on narrow pages: model names broke at their hyphens into rows of five or six lines. Names stay whole now; the table fits the tablet width with its claim column, and on a narrow page a note above it says that it scrolls sideways (the verifier's minor note).
- Legend at large text: a key square could end a line while its label started the next. Each key and its label wrap as one unit.
- 404 page: its side padding grew with the text. It uses the capped gutter now.
- Code at 250% text: the checker command was hyphenated, which would break a copied command. Code is never hyphenated.

New in this round: the measured interval on the outcome-rules axis, an ink bar from plus 1.41 to plus 3.34 with a dot at plus 2.37 and a label above it (a list item in the narrow layout). It uses ink, not the accent, which stays reserved for what a link kept and for order A.

Checked again and absent, every group: no gradients, glows, blobs, emoji, badges or pills; weights 400 to 600; one accent; numbers in one two-decimal format; no exclamation marks; no motion added. QA: 43 of 43 checks after the combined evaluation job and in the final run, including the toolkit's two new checks for text squeezed into a narrow column at 200% and 250%.

## Round 4, the accent change and the third fix round (2026-12-01)

Method as above. Five QA runs, each one heavy slot of `tools/site_qa.sh` (build, toolkit QA runner, segments, the new label collision check `tools/qa_overlap.mjs`, claims scan of the rendered page), started at 09:15, 09:20, 09:28, 09:34 and 09:38 IST. Every run passed 44 of 44 runner checks, the segments, the claims scan and, from run 8 on, the collision check (run 7 failed it at 680, 720, 760 and 768 px). Console logs are `qa/run-7.log` to `qa/run-11.log`; the runner's reports of runs 7 to 10 are in `qa/history/`, and `qa/qa-report.json` is run 11's. I cut the images into pieces 1,000 px tall (desktop) or 1,300 px tall (tablet and phone) so the text stays readable, and read these pieces:

- Run 7: all 11 pieces of the runner's `phone-text-250.png` and all 11 of `tablet-text-200.png`, the four pieces of `desktop-home.png`, piece 2 of `desktop-dark.png` and of `tablet-home.png`, and piece 1 of `phone-404-250.png`.
- Run 8: pieces 3 and 6 to 10 of `phone-text-250.png`, pieces 5 and 11 of `tablet-text-200.png`; desktop segments 1 to 3 (six pieces); tablet segments 1, 2 and 4 (five pieces); phone segments 1 to 8, 12, 16 and 17 (14 pieces); the step images "open the application from the hero action" and "play the relay".
- Run 9: tablet segments 4 and 5 (three pieces), pieces 5, 10 and 11 of `tablet-text-200.png`, and all 11 pieces of `phone-text-250.png`.
- Run 10: pieces 8, 9 and 10 of `phone-text-250.png`, piece 1 of `phone-404-250.png`, piece 2 of `phone-home.png` and the step image "open the extension".
- Run 11, the final one: piece 2 of `phone-home.png`, pieces 5 and 9 of `phone-text-250.png` and the step image "open the extension". Both chevrons are at rest.

Not opened in this round: desktop segments 4 to 10 and the other pieces of segments 1 and 2; tablet segments 3 and 6 to 12 and the other pieces of segments 1 and 5; phone segments 9 to 11 and 13 to 15 and the other pieces of segments 3, 4, 6, 7, 8, 12, 16 and 17; and four of the seven step images (choose order A, choose order B, inspect evidence for A, open the table). Most of them hold the evidence list's claim cards, and in the rest the parts seen in other captures (the strip, the slips, the table and the sources) changed only in the accent color.

Signs and defects found, and the fix:

1. Accent: the registry gained a package from the same university whose accent is CIEDE2000 12.2 from the amber. The highlighter is rose now (#c4467c, accent text #962a5b, dark #ee82b0), 23.5 from the nearest registry entry. It still marks only what a link kept, order A and order A's table row, so the strip, the slips and the table read as before; on the selected row it looks like a highlighter swipe.
2. Enlarged text: at 250% on a 390 px phone the open application made the runner's full-page capture 27,429 px tall, so the image repeated the page top past 16,384 px. On a column narrower than 32em the application now starts closed and the hero action opens it; the capture is 13,380 px in run 10 and complete. At 200% on a tablet the application still opens on load and its capture (13,347 px) shows the whole strip, both slips and the export.
3. Order strip at 768 px: the labels "average single link 46.42" and "best single link 60.76" overlapped. Below 52em of strip width the second label takes its own line and its dashed line runs down to it. Run 7 left that longer dashed line in place below 36em, where the labels are hidden (a stray line in the 200% capture); run 8 ends it with the others.
4. Outcome-rules labels: the new collision check found "tie: the whole interval inside plus or minus 3" running into "zero" at 680 to 768 px. "zero" now has the first row under the axis and the tie text the rows below. A non-breaking space keeps "minus 3" together, so the 3 no longer ends up alone on a line.
5. Headings at 250% text: "evalua-tion", "devel-opment" and "forward-ing" were hyphenated. Only words of 12 letters or more break now, with at least 4 letters on each side.
6. Disclosure rows at large text: the chevron was centered against a three-line title (tablet, 200%). The row is a grid now, with the chevron on the title's first line, and below 60em the note sits under the title; at 768 px the long note "Development slice, then the evaluation tweets" had squeezed the title into three lines. On a phone at 250% the narrower title column then broke "Reproduction" as "Reproductio" plus "n" (runs 8 and 9): Chrome left the capitalized word unhyphenated even with the 4-letter limit. Below 20em of column the chevron therefore keeps its own line above the title, as before, and every title word fits whole (run 10).
7. Copy: the first screen's saved example was captioned by C15, which starts "Only 1 of those 24 chains", with nothing on the first screen for "those" to point to. The caption is C13 now, the development-slice means that the example's own scores can be read against.
8. Headings and settings: eight headings, among them "Control: random forwarding with the same counts", "How close we came" and "Precision and checks", did not say which tweets their claims were about, two section titles said it only in their side note, and "How close we came" mixed development-slice claims with C57 from the evaluation tweets. Each heading now names its setting, the reproduction has one heading per setting, C20 (which uses both) sits under "Precision: projected from the development slice, measured on the evaluation tweets", and C24 moved to Methods and limits, under "Not run".
9. Motion on load: on a phone the application closed after it was already visible, so the runner's `phone-home.png` caught its chevron halfway through the 150 ms turn (run 10). The default state is set now while the content is still hidden, and the step "open the extension" waits 300 ms before its image.

Checked and absent, all groups of `signs.md` as in round 1: no gradients, glows, blobs or glass; no uppercase tracked labels, italic or weights above 600; no emoji, badges or pills; no exclamation marks or hype words; no looping motion. The rose appears on order A's ticks and slip, on the kept share of every link, on order A's table row, on links and on the focus ring, and nowhere else. The claims scan of the rendered page with every disclosure open passes in every run.

Left as is: the selects still cut long order names on narrow screens (the slip below shows the whole order); on a phone the table of orders wraps each order into four lines inside its sideways-scrolling region; the checker command breaks at the hyphen inside its own file name, `order-comparison.json`, and copies correctly.

## Round 5, the font license files (2026-12-01)

One QA run after `website/public/` gained `LICENSE-atkinson-hyperlegible-next` and `LICENSE-atkinson-hyperlegible-mono`, the two fonts' OFL-1.1 texts: run 13, one heavy slot of `tools/site_qa.sh` from 10:54 to 10:56 IST (`qa/run-13.log`). Run 12 (`qa/run-12.log`, 10:48) stopped in the build's data step before Vite ran and left `public/` and `dist/` unchanged. The page did not change: the 16 files of run 11's `dist/` are byte-identical in run 13, which adds only the two license files. Run 13 passed 44 of 44 runner checks with the same details as run 11, the segments, the collision check (32 of 32 states) and the claims scan of the rendered page.

Images compared byte for byte with run 11, whose copies sit in `PUBLIC_RELEASE/qa/` (built at 10:37): 47 of 47 segments and 14 of 18 runner screenshots are identical. The other four have the same size and differ in a few pixels: `desktop-dark.png` 177 of 5,063,040, `tablet-home.png` 140 of 3,690,240, `phone-home.png` 15 of 1,112,670 and `tablet-expanded.png` 2 of 20,552,448, by at most 22 of 255 in one channel. I opened run 11 and run 13 side by side around every group of changed pixels (13 crops, deleted afterwards). They are edge pixels of the disclosure chevrons, the button corners, the legend keys and the rounded bar ends in the slips, and the two runs look the same. No sign found; nothing to fix.
