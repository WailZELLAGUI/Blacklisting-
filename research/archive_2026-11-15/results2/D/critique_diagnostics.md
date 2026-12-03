# Critique of our second-test results, and diagnostics (not a new claim)

Status: exploratory. Everything below was computed after we had read the results of test worlds D,
so the numbers on D are **diagnostics only**. Any change to the rule must be declared as revision 3,
tuned on calibration worlds, and tested on fresh worlds E that we have never looked at.

## 1. Recall by role (frozen rule, V3, test worlds D)

| Group | Accounts | G1 | G2 | G3 | EUR 10k rule |
|---|---|---|---|---|---|
| Fraudster's own accounts (SELF) | 537 | 98.5 % | 56.1 % | 37.4 % | 21.8 % |
| own accounts, without T9 (small monthly payments) | 459 | 99.8 % | 65.4 % | 43.6 % | 25.5 % |
| Mules | 1,401 | 95.9 % | 29.0 % | 25.7 % | 3.6 % |
| mules, without T7 (busy mules who wait) | 928 | 97.0 % | 42.3 % | 38.6 % | 4.3 % |
| Facilitators (T8) | 79 | 100 % | 77.2 % | 57.0 % | 40.5 % |
| **All involved accounts** | 2,017 | 96.7 % | **38.1 %** | 30.0 % | 9.9 % |
| all, without T7 and T9 | 1,466 | 98.0 % | 51.4 % | 41.1 % | 12.9 % |
| Paid accomplices (secondary target) | 1,674 | 89.4 % | 1.9 % | 0.1 % | 0.7 % |

Other views already in our results: value recall 73.7 %; the fraudster's own account reaches G2 in
55 % of frauds that have one (`unmasking_vs_helpers.csv`). File: `recall_by_role.csv`.

## 2. Where the involved accounts are lost (G1 reached, G2 not: 1,183 accounts)

| Reason | Mules | Own accounts | Facilitators |
|---|---|---|---|
| seed share too small (< 15 %, < 10k, no common destination), behaviour fine | 578 | 66 | 18 |
| behaviour fails only (concentration < 50 % and pass-through < 90 % in 24 h) | 29 | 77 | 0 |
| both fail | 330 | 85 | 0 |

By pattern: "both fail" is mostly T7 (281) and T9 (59), the two patterns we accepted to miss.
"Share too small" is mostly T4/T5 mules (433): the fraud is split across several mules, so each one
gets a small share of the seed's money, below our 15 % G2 floor.

## 3. Is there room for more recall?

**Learned model, ceiling.** A gradient-boosting model trained on calibration worlds, with the
threshold set on test worlds D (optimistic, for diagnosis only): 72.0 % recall at 85.6 % precision.
The information is in our features; our rule uses about half of it. With the threshold set honestly on
calibration worlds, the same model fell to 76.8 % precision on D (target 90 %), so it does not hold its
precision on new patterns; this is why we kept a rule.

**What does not work: "siblings" alone.** Letting small-share accounts through when other accounts of
the same seed also pass the money on drops precision to 41-65 % on D: P2P sellers, framed accounts and
victims also pass money through quickly (median pass-through in 24 h: P2P 95 %, framed 93 %,
victims 78 %). The seed-share floor is what protects precision.

**What works on the first try: a fan-out route.** An account at G1 that passes the behaviour test, is not
a victim, and has at least 2 other accounts of the same seed at the same exchange that received a similar
amount (ratio <= 1.3) within 24 h of it:

| | Calibration worlds | Test worlds D (diagnostic) |
|---|---|---|
| frozen rule, G2 or more | precision 90.2 %, recall 45.7 % | precision 85.6 %, recall 38.1 % |
| + fan-out route (one exchange) | precision 92.3 %, recall 64.5 % | precision 88.3 %, recall 54.1 % |
| + fan-out route (across exchanges, V3) | precision 87.6 %, recall 75.0 % | precision 84.0 %, recall 66.9 % |

Gain by role on D (one-exchange version): mules 29.0 % -> 52.0 % (without T7: 42.3 % -> 72.8 %);
own accounts and facilitators unchanged.

**Risk.** Fan-out into similar amounts within a day is close to how our simulator splits money between
mules (weights 0.8-1.2, sent within 24 h). Fan-out is a standard laundering typology, but the exact
window and ratio are our simulator's. Before any claim we must (1) find sources for how mule payments
are split, (2) sweep the simulator's split spread and timing (e.g. weights 0.5-1.5, 0-72 h) to show the
route does not depend on our own choices, (3) test on fresh worlds E.

## 4. Other weaknesses we see

- T7 (busy mules who wait, 23 % of involved accounts) is almost invisible (2.7 %). A delayed,
  amount-matched exit (most of the received amount leaves within 1-2 weeks) could reveal them, but
  again our simulator fixes that amount (95 %), so it needs a source and a sweep.
- The 90 % precision target is our choice; at 80 % the frozen rule only reaches 41 % recall, so the limit
  is the rule's structure, not the target.
- Paid accomplices (+2) are almost never G2 (1.9 %); they are reached only through the +2 step.
- The real-data test covers only the on-chain part of the rule (see `realdata/bq/README.md`).


**Follow-up.** The fan-out idea was declared as revision 3 and tested once on fresh worlds E; results and robustness are in the main README ("Revision 3: results") and `results3/`.
