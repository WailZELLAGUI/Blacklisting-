# Archive of the research folder, state of 15 November 2026

The research folder `fraudster_plus1` was never in git, and the copy used by the working sessions was lost on
3 December 2026. This directory restores it from a copy found on the author's computer (`fp1_code.zip`, files dated
3 to 15 November 2026). It is kept as a record of how the results were obtained; nothing in `py/`, the website or the
tests imports from it.

Removed from the copy:
- `realdata/prices/`: copies of two public repositories, `github.com/coinmetrics/data` (crypto prices) and
  `github.com/datasets/exchange-rates` (exchange rates), with their `.git` folders. They are third-party data under
  their own licences; get them from these repositories to rerun the conversion of amounts to euros.
- `__pycache__/` folders.

Not in this copy (later than 15 November and not elsewhere in the repository): `seeds_as_deposit.py`, `results12`,
`results14` to `results17`, and the sweep of four hypotheses of 3 December 2026 (`experiments31.py`, `results21/`),
of which a written record is kept in `thesis/chapter5/hypotheses4_record.md`.

Main contents: `experiments*.py` (pilot to experiments19c) and `results*/`; `realdata/bq/` (BigQuery queries and their
extracts in `realdata/bq/results/`); `realdata/analysis/` (`grades_real.py`, `share_bounds.py`, ...);
`realdata/timing/` (`measure_tau.py`, `measure_tether.py`, `build_timing_params.py`); `handoff.md` (old hand-over
note; it contains errors corrected later, see `research/HANDOFF.md`).
