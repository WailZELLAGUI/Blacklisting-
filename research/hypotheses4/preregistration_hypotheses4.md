# Plan written before the run: four settings set by hand (3 Dec 2026)

Written before any number of this run exists. Nothing in this plan is changed after the run; any correction is added
below with its date.

## Purpose

Section 6 of the chapter declares four settings of the simulator as set by hand. Section 7.4 must show how the
results move when each of them changes. This run is descriptive: **no threshold changes, nothing is recalibrated**.
These are breaking points, not a new choice of values.

## Settings, each varied alone (the others at their reference value)

| Setting | Values | Reference value |
|---|---|---|
| `p_self_busy` (the fraudster's own account is old and has other income) | 0, 0.5, 1 | 0.5 |
| `p_doc` (a second account is opened with another identity document) | 0, 0.2, 0.5 | 0.2 |
| `p_second_key_match` (name and date of birth match between two accounts of a person) | 0.5, 0.8, 0.95 | 0.95 |
| `p_victim_pays_from_account` (a victim pays the seed from the account later refunded) | 0.3, 0.7, 1 | 0.7 |

The reference value appears once per setting (it is the same world each time); 9 distinct configurations in all.

## World

- Generator of the final test: `experiments26.BASE` = `TEST3_CFG` with `blacklist_model="alert"`,
  `horizon_days=365`, `budget_cap="all"`; setting 1 of the final test only (median fraud EUR 30,000, 50 % of the money
  reaching exchanges).
- **`streams="paired"`**: the frauds (amount, pattern, number of handlers, dates) are the same for every value.
- New worlds, never used: **46000-46019** (20 worlds per value). Worlds already used, not touched: 6000-6009,
  14000-19019, 41000-45019, and the earlier sets listed in `research/README.md`.
- Graded at tau + 90 days, with only what is visible at that date (`evaltime.candidate_table_at`).

## Rules (frozen)

`rules.json`, entry `rev5`: view V1 (a single exchange, kappa* 70 %) and view V3 (with the protocol, kappa* 50 %),
fan-out route off. Exactly the rules of the final test.

## Measures

For each configuration and each view: precision of G2+ (with the 95 % bootstrap interval over worlds and its 5 %
bound), share of the involved accounts found by G2+, precision of G3, false alerts per fraud, and false alerts by
role; for reference, the same measures for our first threshold (X >= EUR 10,000). Same code as the final test
(`experiments26.metrics`).

## Checks that must pass, or the run stops and nothing is written

1. Before the run, `tests/test_paired.py` is extended to the four settings: for each value, every fraud keeps its
   amount stolen, pattern, number of handlers and dates.
2. **Control**: for `p_doc` and `p_second_key_match`, the results of view V1 must be identical, to the last digit, for
   the three values (these settings only change how accounts are linked across exchanges; the code draws the same
   random numbers whatever their value). Any difference is a bug.
3. The budget check of `experiments26` (no fraud sends more than it stole) passes on every world.

## Known limit of the pairing, stated in advance

With `p_self_busy = 0` the code draws no random number for this choice (`cfg.p_self_busy > 0 and rng.random() < ...`),
so inside each fraud the details of the accounts (not the parameters of the fraud) differ between 0 and the other
values. The parameters of the fraud are drawn from their own stream and stay the same. We report this with the
results rather than change the code, so that every earlier result stays reproducible.

## Writing rule, fixed in advance

Every result is reported as it comes, favourable or not, with its interval. With 20 worlds per value, a difference of a
few points between two values can come from the draw; we say so. The results go to Section 7.4 as breaking points.

## Files

Script `experiments31.py` (research folder), output `results21/hypotheses4.json` and `.csv`, log `results21/run.log`.

---

## Results (added 3 Dec 2026, after the run; nothing above was changed)

**Note on the files.** The first run was made with a version of `experiments31.py` that imported `experiments26.py`
from the full research folder. That folder was lost with the working environment the same afternoon, before it was
committed. The run was redone the same day with `experiments31.py` in this directory, which copies the functions it
used from `experiments26.py` without change and imports only `py/`. No rule, world, setting or measure was changed;
the rerun gives the same numbers, to the last digit, as the first run reported.

**Checks.** (1) `tests/test_paired.py`, extended to the four settings, passes. (2) Control: view V1 is identical, to
the last digit, for the three values of `p_doc` and of `p_second_key_match`. (3) Budget check passed on every world.
Every configuration holds the same 800 frauds and 2,568 involved accounts with a traced payment.

Precision / share of involved accounts found (%), worlds 46000-46019, tau + 90 d, rules rev5:

| Configuration | 10k | V1 G2+ | V3 G2+ (5 % bound) | V3 G3 | V3 G2+ victims flagged |
|---|---|---|---|---|---|
| reference | 82.1 / 11.8 | 94.5 / 25.2 | 94.5 / 37.5 (93.3) | 98.7 / 28.7 | 15 |
| p_self_busy = 0 | 81.2 / 11.6 | 94.4 / 26.9 | 95.2 / 40.5 (94.2) | 99.6 / 30.6 | 14 |
| p_self_busy = 1 | 81.3 / 11.8 | 93.8 / 23.7 | 94.3 / 34.5 (92.9) | 99.0 / 26.7 | 12 |
| p_doc = 0 | 82.1 / 11.8 | 94.5 / 25.2 | 94.5 / 37.6 (93.3) | 98.7 / 28.8 | 15 |
| p_doc = 0.5 | 82.1 / 11.8 | 94.5 / 25.2 | 94.5 / 37.6 (93.3) | 98.7 / 28.7 | 15 |
| p_second_key_match = 0.5 | 82.1 / 11.8 | 94.5 / 25.2 | 94.4 / 37.0 (93.2) | 98.6 / 28.1 | 15 |
| p_second_key_match = 0.8 | 82.1 / 11.8 | 94.5 / 25.2 | 94.5 / 37.4 (93.2) | 98.7 / 28.5 | 15 |
| p_victim_pays_from_account = 0.3 | 81.7 / 11.9 | 92.5 / 25.4 | 92.9 / 37.7 (91.3) | 98.5 / 28.6 | 34 |
| p_victim_pays_from_account = 1 | 81.6 / 11.6 | 96.1 / 25.2 | 96.0 / 37.5 (94.9) | 98.9 / 28.7 | 0 |

Reading (descriptive, as fixed in advance): the two identity keys change almost nothing; an old, active account of
the fraudster lowers the share found (V3 G2+ 40.5 % at 0, 34.5 % at 1) more than the precision; the share of victims
paying from their account acts on the precision (V3 G2+ 92.9 % to 96.0 %) through the victims that v cannot see, not
on the share found. With 20 worlds per value, differences of one or two points can come from the draw. As stated in
advance, with `p_self_busy = 0` the details of the accounts inside each fraud differ from the other values.
Full numbers, intervals and false alerts by role: `hypotheses4.json`, `hypotheses4.csv`.
