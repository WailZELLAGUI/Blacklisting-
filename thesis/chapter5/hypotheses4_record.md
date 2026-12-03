# Sweep of four hypotheses (experiments31, worlds 46000-46019) — record kept by the writing session

Written on 3 Dec 2026 by the session that writes the chapter, from the messages relayed by the author. The original
plan file (`preregistration_hypotheses4.md`), script (`experiments31.py`) and outputs (`results21/`) were lost with the
research folder of the other session. This file is a record, not the original plan.

## Plan as relayed BEFORE the run (3 Dec 2026, before any result was shown)
- Settings, each varied alone, the others at the reference value:
  p_self_busy 0 / 0.5 / 1; p_doc 0 / 0.2 / 0.5; p_second_key_match 0.5 / 0.8 / 0.95;
  p_victim_pays_from_account 0.3 / 0.7 / 1. Nine distinct configurations (the reference is shared).
- World: generator of the final test (experiments26.BASE, budget_cap="all", alert dates, 365 days), setting 1 only,
  streams="paired", worlds 46000-46019 (never used; 45000 excluded), graded at tau + 90 days.
- Frozen rules: rev5, V1 (kappa* 70 %) and V3 (kappa* 50 %), as in the final test.
- Measures: G2 precision with interval, accounts found, G3 precision, false alerts per fraud and by role, the 10k rule
  for reference; same measurement code as the final test.
- Stop checks: pairing of the frauds; V1 identical to the last digit for p_doc and p_second_key_match; budget check
  on every world.
- Limitation announced in advance: p_self_busy = 0 draws no random number; the details of the accounts change in each
  fraud, not the parameters of the fraud.
- Writing rule: everything reported as is, descriptively, in Section 7.4.
- Checked before the run: tests/test_paired.py extended to the four settings passes (18 changes of setting); a second
  test shows that with p_doc and p_second_key_match the worlds are identical except the identity keys.

## Results as relayed AFTER the run (3 Dec 2026)
All three checks passed (budget; same 800 frauds and 2,568 traced involved accounts in the nine configurations;
V1 identical for p_doc and p_second_key_match). Precision / accounts found (%):

| Configuration | G2, one exchange | G2, protocol | G3, protocol |
|---|---|---|---|
| reference | 94.5 / 25.2 | 94.5 / 37.5 | 98.7 / 28.7 |
| p_self_busy 0 | 94.4 / 26.9 | 95.2 / 40.5 | 99.6 / 30.6 |
| p_self_busy 1 | 93.8 / 23.7 | 94.3 / 34.5 | 99.0 / 26.7 |
| p_doc 0 | = reference | 94.5 / 37.6 | 98.7 / 28.8 |
| p_doc 0.5 | = reference | 94.5 / 37.6 | 98.7 / 28.7 |
| p_second_key_match 0.5 | = reference | 94.4 / 37.0 | 98.6 / 28.1 |
| p_second_key_match 0.8 | = reference | 94.5 / 37.4 | 98.7 / 28.5 |
| p_victim_pays_from_account 0.3 | 92.5 / 25.4 | 92.9 / 37.7 | 98.5 / 28.6 |
| p_victim_pays_from_account 1 | 96.1 / 25.2 | 96.0 / 37.5 | 98.9 / 28.7 |

10k rule: 81-82 % precision and about 12 % found in every configuration. Victims flagged in G2 (protocol):
34 / 15 / 0 for 0.3 / 0.7 / 1.
