# Plan written before the run: amount of the fraud known to the authority (4 Dec 2026)

Written before any number of this run exists. Nothing in this plan is changed after the run.

## Purpose

Table 6 of the chapter marks "Amount known to the authority" ($\hat F = F$) as set by hand and varied. The earlier
run (experiments25, F_known at 50 % and 25 % of F) was lost with the research folder on 3 Dec 2026 and cannot be
checked. This run redoes it. Descriptive: no threshold changes, nothing is recalibrated.

## Setting

`F_known_frac` (share of F known to the authority): (1, 1) reference, (0.5, 0.5), (0.25, 0.25). The others at the
reference value.

## World

Same generator, rules, offset, measures and code as `research/hypotheses4/experiments31.py` (setting 1 of the final
test, `streams="paired"`, tau + 90 days, rules rev5 V1 and V3, fan-out route off). New worlds, never used:
47000-47019.

## Checks that must pass

1. `F_known_frac` draws its random number in every case (`pr.uniform`), so the frauds are the same for the three
   values: same number of frauds and of involved accounts with a traced payment in every configuration.
2. Budget check passes on every world.

## Writing rule

Every result is reported as it comes, with its interval. Expected direction (not a test): a smaller F_known can only
raise the share sigma = X / max(out, F_known), so G2 can only grow or stay.

Script `experiments32.py`, output `fhat.json` and `fhat.csv` in this folder.

---

## Results (added 4 Dec 2026, after the run; nothing above was changed)

Checks: same 800 frauds and 2,428 involved accounts with a traced payment in the three configurations; budget check
passed. Precision / share of involved accounts found (%), worlds 47000-47019, tau + 90 d, rules rev5:

| Configuration | 10k | V1 G2+ | V3 G2+ | V3 G3 |
|---|---|---|---|---|
| reference (F_known = F) | 79.3 / 13.1 | 94.0 / 25.4 | 95.0 / 39.6 | 99.1 / 30.1 |
| F_known = F / 2 | 79.3 / 13.1 | 93.1 / 25.7 | 94.4 / 40.0 | 99.1 / 30.3 |
| F_known = F / 4 | 79.3 / 13.1 | 93.0 / 25.7 | 94.3 / 40.0 | 99.1 / 30.3 |

The earlier note (experiments25, lost) said "0.2 point at most"; this run gives 0.7 point on the precision of V3 G2+
and 1.0 point on V1 G2+. The chapter uses this run.
