# UI-SPEC: chain order study site

Written 2026-12-01 before any markup or styles.

## Audience and job

Readers are researchers who label social media text with language models: the paper's authors, their students, and anyone deciding whether to put cheap models in a confidence chain. In under a minute the page has to tell them three things. What the study asks (do the links fail together on the items they forward?). That the answer does not exist yet (0 of the 3,747 evaluation tweets labeled). What the reimplementation did reproduce on the development slice. After that, the page gives them a tool: pick two real orders of the same four links, see where each one's tweets went and how it scored, and download a record that a script can check.

## Direction

- Product: an independent check of a published annotation method, plus a planned measurement that has not run.
- Character: exact, patient, plain-spoken.
- World: a routing slip on an annotation desk. Each item is passed down a fixed list of readers, and each reader signs off the items they are sure of. Ink on cool paper, one highlighter.
- Moments: the order strip (every one of the 24 orders as one tick on a shared macro F1 scale) and the routing slip of the selected order. Nowhere else gets color.
- Signature: the highlighter mark. Amber marks what a link kept and which order is selected, and it is used for nothing else.

## Type pairing

- Atkinson Hyperlegible Next (400, 500, 600) for interface and reading text. Its letterforms keep 1, l and I apart, and 0 and O. This page is dense with figures such as 0.10, 1.06 and 1,098, and those characters are the ones that get misread.
- Atkinson Hyperlegible Mono (400, 500) for figures, claim ids, file paths and kept counts, with tabular figures.
- Both are SIL Open Font License 1.1, self-hosted from the @fontsource packages (latin subset only), so the page makes no third-party font request.
- Scale in px: 12 meta, 14 small, 16 body (line height 1.6, measure at most 68ch), 20 section lead, 24 section title, 36 page title on desktop and 28 on phones. Weights 400 and 500, with 600 only for the selected figure. No uppercase labels, no italic, no negative tracking below 24px.

## Palette and contrast

One cool ink ramp for surfaces and text, one amber accent. Every pair is declared in `palette.json` and checked by `prt contrast`.

| Role | Light | Dark |
|---|---|---|
| Page | #f5f7fa | #0b0d14 |
| Card | #ffffff | #11141c |
| Raised (selected row, input) | #eceff4 | #1a1e28 |
| Primary text | #111827 | #eef0f5 |
| Secondary text | #4b5565 | #a3a9b8 |
| Muted text (meta only) | #5d6577 | #8a91a3 |
| Accent marks and fills | #b7791f | #e3a23b |
| Accent as text | #7f5310 | #e3a23b |
| Ink marks (order B, single links) | #374151 | #c5cad6 |
| Hairline | primary text at 10% | primary text at 12% |

Targets: text pairs at least 4.5 to 1, chart marks and control borders at least 3 to 1. Text on an amber fill is always primary ink (#111827), never white.

## Spacing

4px grid: 4, 8, 12, 16, 24, 32, 48, 64. Controls pad 8 to 12, cards 24, gaps between groups 16 to 24, between sections 48, page edge 24 (16 on phones). Radius: 6 for small controls, 10 for buttons and inputs, 14 for cards; inner radius equals outer minus padding.

## Layout archetype

A report with an instrument beside it. On desktop the first screen is a split. On the left: the question as the page title, the status card (finding with its denominator), the control result in one line, and one action. On the right: the saved example, the routing slip of the protocol's fixed order, with its four links, kept counts and three scores. Below the split sit the disclosures in reading order: application (open), extension, reproduction, methods and limits, evidence, sources and licenses. Content is capped at 1200px. Prose stays at 68ch inside that. On phones everything stacks in reading order, with the slip after the action.

## Signature visualisation: the order strip

The research object is a chain whose order is a choice. The same four links run in 24 orders, and the strip shows all of them at once. It has four rows on one macro F1 axis:

1. single links: four labeled pins (27.89 to 60.76);
2. random forwarding: 24 ticks, one per order;
3. forward chain: 24 ticks;
4. rank ensemble: 24 ticks.

The axis has no numeric ticks. It is anchored only by labeled values from claims.json (the four single links, the means 46.42, 49.85 and 55.70). Order A's three ticks are amber and taller. Order B's are ink outlines. Everything else is muted ink. The strip is `aria-hidden`, and the same values sit in a table in the application disclosure. Built from HTML and CSS with percentage positions, so labels keep their size on phones instead of shrinking with an SVG.

A second, smaller figure in the extension section draws the outcome rules on a penalty axis in points: a tie zone inside plus or minus 3 and the correlated target at 5 or more. A scale bar shows the projected interval width (plus or minus 0.95), labeled as a width only. It never sits at a position, because no penalty has been measured.

## Control states

- Selects (order A, order B): default, hover (raised surface), focus (2px amber outline plus 2px offset), disabled not used.
- Buttons: primary (ink fill, white text) for Download; secondary (card, hairline) for Play, Pause, Reset and Retry; pressed scale 0.98; focus ring as above.
- Loading: status line with `aria-busy="true"`, "Loading saved results". Error: an explained message plus Retry. Missing or corrupt data shows the same explained error.
- Playback state text (`#playstate`): ready, playing, paused, done.
- Empty state is impossible by construction (24 orders always load), so none is designed.

## Motion

- One easing curve, cubic-bezier(0.22, 1, 0.36, 1). 150ms for hover and press, 300ms for the slip row highlight.
- Relay playback is the only animation: user-started, 4 steps of 1.2s, finite, pausable, paused when the tab is hidden. Under reduced motion the Play control is hidden and the slip shows every step at once.
- No entrance animation, no looping motion, no animated layout properties.

## Copy tone

Plain sentences that carry their denominator and their qualifier (development slice, projected, estimate, unrun). Claim text is used as written. Signs are spelled as words (minus 1.06). Labels and buttons are short, in sentence case, without trailing periods. Nothing on the page implies a measured penalty.

## References used and the decision each informed

1. Unslop by Damir Sokolovsky (CC BY 4.0, commit 620163e): SKILL.md, references/signs.md and references/tokens.md. These set the 4px scale, the ink ramp, weights 400 to 600, one accent per chart and the motion curve, and they are the checklist for the screenshot review in `UNSLOP_REVIEW.md`.
2. The owner's /ui skill (`~/.claude/skills/ui/SKILL.md`): the design-lead method (tokens first, then critique against defaults), the banned palettes and five default looks, the focus and reading-measure checks. It led to the amber-on-ink choice in place of a cream, serif and terracotta page. Its floating toolbar, edit system and custom cursor are left out on purpose: a public study page must not ship an editor, and the cursor adds nothing for keyboard readers.
3. The paper's Figure 3 (arXiv 2410.13006v2, read in stage 3), which plots forward chain, rank ensemble and random forwarding against chain length. That pairing of method and control on one axis became the strip's rows.
4. `PROTOCOL.md` Methods, the forwarding rule (link i keeps the top share of what reaches it, ties kept): the routing slip shows received and kept counts per link, and the relay playback walks those steps with the real counts, ties included.
5. The Fontsource packages for Atkinson Hyperlegible Next (v7) and Mono (v8), their metadata.json and LICENSE: confirmed OFL-1.1, weights 400 to 600 and a latin-only subset (about 12 KB per weight), so the page loads five small font files and credits the project authors in THIRD_PARTY_NOTICES.md.

## Addendum, 2026-12-01, after the evaluation run

The spec above was written before the code and before the run; it stays as written. Changes made after the run, when stages 15 and 16 ran again:

- First screen: the status card now carries the measured primary result (C11) and the run's cost (C12), and the control line carries random forwarding on the evaluation tweets (C50). The saved example slip is still the development slice and its heading says so.
- Signature figure in the extension: the outcome-rules axis now draws the measured 95% interval as an ink bar and the estimate as a dot, on the same minus 8 to plus 8 point scale as the zones; the label above the axis spells the signs in words. Below 36em of figure width the label moves into the rules list.
- Copy: the line "Nothing on the page implies a measured penalty" no longer applies; every result sentence is still a claim used as written.
- Large text: page gutters and card padding are capped in vw, and the layout switches are container queries in em. A routing slip narrower than 26em stacks the model name above its counts and each metric label above its value; model names break only after a hyphen; long words hyphenate when the page column is narrower than 20em.

## Addendum 2, 2026-12-01, accent and the third fix round

- Accent: the amber highlighter (#b7791f, dark #e3a23b) is now a rose highlighter: #c4467c for marks and fills, #962a5b for accent text (links, tags), and #ee82b0 for both in dark. The design registry gained a package from the same university with accent #9a5a12, CIEDE2000 12.2 from the amber, under the minimum of 15. The rose is 23.5 from the nearest entry in the registry window (#b3261e) and 37.7 or more from the other three. Pink is the other common desk highlighter, so the world stays an annotation desk. Where the spec above says amber, read rose. Its job is the same: it marks what a link kept, order A and order A's table row, and nothing else.
- No text sits on a solid accent fill, so palette.json drops the pair "primary text on accent fill" and declares the order A table row instead (accent at 16% over the card, 18% in dark): primary text at 14.26 to 1 in light and 12.02 to 1 in dark. 44 of 44 pairs pass.
- Application on narrow columns: when the page column is narrower than 32em (a phone at any text size, or a tablet whose text is already at 200% when the page loads), the application starts closed. The hero action opens it, and so does a link to #application. At 250% text on a 390 px phone the open application made the default page 27,429 px tall, more than a full-page capture can hold (16,384 px) and a long scroll for a reader at that size. Wider columns still open it on load. The choice is made while the content is still hidden, so nothing turns or moves on load.
- Order strip labels: when the strip is narrower than 52em, the label of the best single link drops to a second line under the label of the average single link, and its dashed line runs down to it. At 768 px the two labels had overlapped. `tools/qa_overlap.mjs` checks every label in both figures for collisions at 30 widths from 360 to 1440 px (every 40 px, plus 390 and 768) and in the two enlarged-text states.
- Headings name their setting. Claims about the evaluation tweets sit under a heading or section title that says so, and development-slice claims under one that says development slice. C20, the one claim that uses both, sits under "Precision: projected from the development slice, measured on the evaluation tweets". C24 moved to Methods and limits, under "Not run". The saved example in the first screen is captioned by C13 (the development-slice means over the 24 orders) instead of C15, whose first words, "those 24 chains", had nothing to point back to there.
- Outcome-rules labels: under the axis, "zero" now has the first row to itself and the tie text starts on the row below. Between 680 and 768 px the two-line tie text had run into "zero".
- Large text: when hyphenation is on (page column under 20em), only words of 12 letters or more break, with at least 4 letters on each side, so "evaluation", "development" and "forwarding" stay whole. Disclosure rows are a grid of chevron, title and note, so a title that wraps keeps the chevron on its first line. Below 60em of page column the note sits under the title, and below 20em the chevron takes its own line above the title, because Chrome did not hyphenate a capitalized first word such as "Reproduction:" in the narrower column.
- `src/base.css` from the site starter loads before `style.css` (skip link, 44 px controls, reduced motion). `style.css` keeps hyphenation off until the page column is narrower than 20em, as before.
