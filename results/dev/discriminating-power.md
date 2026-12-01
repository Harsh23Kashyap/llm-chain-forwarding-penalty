# Discriminating-power check (development slice, before the seal)

Run 2026-12-01 on the 416-tweet development slice; numbers from `results/dev/dev-1-k4/analysis.json` (four models, 2,000 bootstrap resamples for the penalty, 200 for the ordering). Projections scale the slice's bootstrap standard deviation by the square root of 416 / 3,747.

| Quantity | Slice estimate | Slice 95% interval | Projected 95% half-width at 3,747 | Can the cohort resolve it? |
|---|---|---|---|---|
| Forward chain minus average single link, length 4 (paper ordering) | plus 9.28 points | 6.47 to 11.80 | 0.92 | yes |
| Rank ensemble minus forward chain, length 4 (paper: plus 0.72) | plus 0.10 | minus 1.06 to plus 1.37 | 0.40 | a gap of 0.72 would be resolved; the slice estimate suggests a tie |
| Forward chain minus random forwarding, length 4 | plus 5.85 | not bootstrapped | not projected | not checked; reported descriptively |
| Pooled forwarding penalty, 12 ordered pairs (primary) | plus 1.64 | minus 1.27 to plus 4.46 | 0.95 | yes: the precision floor is a 3-point half-width |

- Minimum detectable effect for the primary endpoint at 3,747 items: projected standard error 0.48 points, so about 1.4 points at 80% power and two-sided 5% (2.8 standard errors).
- Decision 1: SmolLM2-360M is dropped (it fails fidelity check 4; see `BASELINE_FIDELITY.md`). With it the design still showed the ordering, but a link that gives every item one label adds 8 pairs whose penalty reflects only class mix.
- Decision 2: no other change. The design shows the paper's ordering at this scale (forward chain above average single link and above random forwarding) and resolves the primary endpoint well inside the precision floor.
- Decision 3: the chain for the paired secondary tests is fixed now as the length-4 chain with the best slice ensemble F1: Qwen3-1.7B, Granite-3.3-2B, Qwen2.5-1.5B, Qwen2.5-0.5B (slice ensemble 61.85, best single link 60.76).
- What the slice shows about the hypothesis is exploratory and is not a result: per-pair penalties range from minus 14.4 to plus 11.1 points; the 6 different-vendor pairs have a median of plus 7.0 points and the 2 same-series Qwen2.5 pairs minus 6.4. These numbers were seen before the seal (`results/exposure-ledger.md`); the outcome rules in `PROTOCOL.md` were not changed after seeing them.
