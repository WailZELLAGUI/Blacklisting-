# Fraudster +1: simulator and experiments (pilot and second test)

Code for the experiments of our thesis chapter "Blacklisting on Centralized
Exchanges". It builds synthetic worlds with several exchanges where every account's
true role is known, applies our EUR 10,000 baseline and our evidence grades, and
scores them. We ran two tests: a pilot with simple behaviour, and a second test where
the simulated people behave as real data and published studies say.

## Run

```bash
pip install numpy pandas scikit-learn matplotlib
python3 test_figures.py      # Experiment 1: the EUR 10,000 rule reproduces Figures 3 and 4
python3 experiments.py       # calibration + Experiments 3, 4, 7, 8, 11 (about 1 minute once tables are cached)
python3 experiments2.py      # Experiments 6 (splitting), 10 (robustness), 11b (framing), about 3 minutes
python3 figures.py           # figures/ (PNG and PDF)

# second test (realistic behaviour)
python3 experiments3.py C    # first realistic run, worlds C (kept for transparency)
python3 experiments3.py D    # revision 2: calibration + main test on fresh worlds D, ablations, delay
python3 experiments4.py      # sweeps of unsourced numbers + attack scenarios (about 20 minutes)
python3 figures2.py          # figures2/ network figure; result charts via figures2.result_charts()
```

Generated candidate tables are cached in `results/*.pkl`; delete them to regenerate.
All randomness is seeded (world seeds are listed in `experiments.py`).

## Files

| File | Content |
| --- | --- |
| `sim.py` | World generator: exchanges, identities (two documents, second linkage key), legitimate customers (including fast cash-out users), shops and processors, fraud seeds, typologies T1 to T8, and the innocent roles (P2P buyers, victims paid back, dust, framing) |
| `features.py` | FIFO tracing inside accounts; indicators X, seed share sigma, concentration kappa, pass-through pi (1 h, 24 h, 168 h), victim signature v, account age, multi-seed exposure, identity aggregation under each visibility regime, convergence |
| `detectors.py` | Baselines B0 (per exchange), B1 (PID shared), B2 (any exposure); evidence tiers G1 to G3; calibration by maximum recall under a precision target |
| `experiments.py` | Calibration on T1 to T5 worlds, evaluation on shifted held-out worlds (T1 to T8), bootstrap intervals, scorecard (P2) and gradient boosting (P3), ablation, threshold sensitivity, disclosure counts |
| `experiments2.py` | Splitting curves, robustness (second documents, clustering misses, busier customers), framing budget |
| `figures.py` | The four figures used in the chapter draft |
| `results/` | CSV outputs, `log.json` (calibrated values, scorecard coefficients, disclosure), `heldout_A/` (first held-out run, before revision 1) |

## Roles and labels

Positives (proceeds handlers): SELF (the fraudster's own KYC account), MULE, FACILITATOR.
Secondary target, reported separately: ACCOMPLICE (paid for a service).
Negatives: SERVICE, P2P, VICTIM, DUST, FRAMED.

## Typologies

| Code | How the seed moves its proceeds |
| --- | --- |
| T1 | One transfer to its own account |
| T2 | Several transfers to its own account |
| T3 | Its own identity at several exchanges |
| T4 | k mules at one exchange |
| T5 | k mules at several exchanges |
| T6 | T1 to T5 through its own intermediary address, which clustering may miss |
| T7 | Mules who keep normal activity and wait about two days |
| T8 | A professional launderer serving several seeds |

## Main assumptions of the pilot (change them in `Config`)

Every number below is an assumption of the simulation, not a measured fact:
fraud size lognormal (median EUR 15,000, sigma 1.2); 80 to 95% of proceeds go to
handlers; mules move money after about 4 hours on average, the fraudster's own
account after about 12 hours; 25% of ordinary customers cash out each deposit within
about 6 hours; 20% of second registrations use a different document; shops settle
every 1, 3 or 7 days. The held-out worlds shift several of these (see `HELD_CFG`).

## Declared revision 1 (pilot)

The first held-out set (seeds 2000 to 2019) showed that professional launderers were
missed. Revision 1 added the dominant-recipient route (`sigma_dom`). Reported results
use a second, untouched held-out set (seeds 3000 to 3019).


## Second test (realistic behaviour)

New files: `experiments3.py`, `experiments4.py`, `detectors2.py`, `figures2.py`, `realdata/`.
New options in `Config` keep the pilot behaviour by default, so the pilot results are unchanged.

| Behaviour | Pilot | Second test | Source |
| --- | --- | --- | --- |
| Mule speed | Exp(4 h) | 28% within 15 min, 53% within 1 h, 85% within 24 h (`mule_exit_model="rusi"`) | RUSI study on Lloyds Bank data |
| Fraudster's own account | Exp(12 h) | holding times of 129 real scam addresses (`self_exit_model="blte"`) | BLTE dataset, `realdata/` |
| Own account is old and busy | never | 50% (`p_self_busy`) | no source, swept 0 to 100% |
| Brand-new mule accounts | 70% | 25% | RUSI: most mule accounts older than one year |
| Victim refunds | 30% of seeds, EUR 50 to 500 | 17%, real refund sizes (`refund_model="blte"`) | BLTE |
| Money reaching our exchanges | 100% | 30% (`cex_share`) | Global Ledger 15% to Chainalysis over 50% (no exact source; 14 Nov 2026: 50% in experiments17) |
| Collector wallet | never | 2 seeds in 3 (`p_collector`) | BLTE: 67% send >= 90% to one address; since `experiments7.py` each world draws it from 26.7-71.2% (BigQuery, see below) |
| Trace stops at the collector | 30% (`p_cluster_miss`, no source) | 30% | measured afterwards on our BigQuery data: 8.9% (95% CI 5.8-12.3%); used since `experiments7.py` |
| Period | 70 days | 180 days | monthly patterns |
| New patterns | none | T9 slow monthly payments to own busy account, paid helpers, bait, landlords, +2 payments | no source, scenarios |

Rule changes (`detectors2.py`): seed share divided by max(money sent, known fraud total);
concentration over the same +-15 days on both sides; longer pass-through windows in the search.

### Declared revision 2

The first realistic run (worlds C, seeds 4000-4019 calibration, 5000-5019 test) showed that one
share served both G1 and G2 (G1 shrank to 1.3 accounts per seed), that repetition as a G3 clue
had 9.5% precision, and that a 1% second-seed floor let shops through. Before drawing new worlds
we declared revision 2: a fixed 1% G1 floor and a separate G2 share (`sigma_g1`), no repetition
clue (`g3_rep=False`), a second-seed floor chosen on calibration worlds (`ms_floor`), and landlords
in the calibration worlds. Reported results use fresh worlds D (calibration 7000-7019, test
8000-8019); sweeps use 6000-6009 and scenarios 6100-6104 and 6200-6201.

Final rule (`results2/D/rule.json`): G2 share 15%, concentration 50% OR 90% passed on within 24 h,
second-seed floor 5%.

### Outputs (`results2/D/`)

`main_results.csv`, `recall_by_pattern.csv`, `funnel.csv`, `g3_channels.csv`, `unmasking_vs_helpers.csv`,
`plus2_test_worlds.csv`, `ablation.csv`, `stability.csv`, `theta_sweep.csv`, `strength_alone.csv`,
`blacklist_delay.csv`, `sweeps.csv`, `scenarios_roles.csv`, `scenarios_plus2.csv`, `scenarios_small_share.csv`.
The first realistic run is in `results2/C/`.

Main result (worlds D, protocol V3): G2 or G3 85.6% precision, 38.1% recall; G3 99.2% precision,
30.0% recall; EUR 10,000 rule 52.9% precision, 10.0% recall.

## Revision 3 (declared before running it): a fan-out route to G2

Declared on 2026-11-09, after the diagnosis in `results2/D/critique_diagnostics.md` and before any run on
the fresh test worlds E (seeds 9000-9019), which no earlier run has used.

**Why.** On test worlds D, 578 mules passed the behaviour test (concentration or 24 h pass-through) but
were stopped by the G2 seed-share floor (15 %): the fraud was split between several mules, so each got a
small share. Letting every small-share pass-through account through fails (P2P sellers, framed accounts
and victims also pass money on), so the share floor stays; we add a narrower route.

**The route.** An account at G1 that passes the behaviour test and is not a victim also reaches G2 if at
least `fan_k` other accounts of the same seed (each >= 100 EUR and >= 1 % of the seed's money) received
an amount within a factor `fan_ratio` of its own, within `fan_dt` hours of it. One exchange alone (V1) and
identity sharing (V2) see only siblings at the same exchange; our protocol (V3) and the oracle (V4) see all
exchanges, which requires the protocol to share, per case pseudonym, the amount and time of each receipt.

**Sources for the idea.** Fraud proceeds are broken into smaller amounts and dispersed across multiple
accounts (Vocalink / Mastercard, "The rise of the mule", 2nd ed., 2019); funds may be split into smaller
transactions before cash-out (FCA review of money mule activity, 140 cases from 22 firms, as reported by
AML Watcher, Sept 2026; we have not located the FCA text itself); fast fan-in and
fan-out is the first trait of laundering agents in real bank data (Sun et al., MonLAD, 2022); scam operators
spread deposits across exchanges and time windows ("staggered settlement", Elliptic).

**No number is fixed by hand.**
- `fan_k`, `fan_dt` and `fan_ratio` are chosen by the same search as every other threshold: highest G2
  recall with precision >= 90 % on calibration worlds, "no route" being one of the options.
  Search ranges: `fan_k` 1-3; `fan_dt` 1, 6, 24, 72, 168 h (sources describe moves within minutes to hours,
  a dispersion tree over 18.5 h, and deliberate staggering); `fan_ratio` 1.1, 1.3, 1.5, 2, 3 (no
  quantitative source; the one documented dispersion tree shows unequal amounts).
- The simulator's own split (amount weights U(0.8, 1.2), mules paid within 24 h) had no source. It is now
  a setting, and since no source gives it, every calibration and test world draws it per fraud:
  spread U(0, 0.8) (weights from U(1, 1) to U(0.2, 1.8)) and payment window from 1 h to 7 days
  (log-uniform). With the old values every earlier world is reproduced exactly (checked on worlds 7005,
  8000, 8013).
- New calibration worlds (seeds 10000-10019, patterns T1-T5 as before) because the old ones all used the
  pilot split. The whole rule is searched again; revision 2 is also re-searched on the same worlds, so we can
  separate the effect of the route from the effect of the new worlds.
- Robustness after the single test: fixed split settings (spread 0 / 0.2 / 0.5 / 0.8 x mule window
  1 h / 24 h / 72 h / 7 days) and number of handlers per fraud (2 / 3 / 5 / 10).
- Not in revision 3: a "delayed matched exit" route for busy mules who wait (T7). The FCA review supports
  the idea ("similar amounts subsequently debiting the account", FCA multi-firm review "Proceeds of fraud -
  detecting and preventing money mules"), but T7 is a pattern our calibration worlds
  do not contain, so the search could only switch such a route off; T7 stays a stated limit.

Sources checked for revision 3:
- Vocalink / Mastercard, *The rise of the mule*, 2nd ed., Oct 2019:
  https://b2b.mastercard.com/media/1fsooyfv/the-rise-of-the-mule-second-edition.pdf
  (sums broken into smaller amounts and dispersed across accounts; dispersion example 11 May 18:22 to
  12 May 12:56; no statistics on split sizes or timing)
- AML Watcher, "FCA Finds Money Mules Moving Fraud Proceeds Through Multiple Accounts", Sept 2026:
  https://amlwatcher.com/news/fca-finds-money-mules-moving-fraud-proceeds-through-multiple-accounts/
  (2-5 mule accounts before cash-out; funds split into smaller transactions; no amounts or timing)
- FCA, "Proceeds of fraud - Detecting and preventing money mules" (multi-firm review):
  https://www.fca.org.uk/publications/multi-firm-reviews/proceeds-fraud-detecting-preventing-money-mules
- Sun et al., "MonLAD: Money Laundering Agents Detection in Transaction Streams", WSDM 2022,
  https://arxiv.org/abs/2201.10051 (trait 1: fast fan-in and fan-out, real bank data)
- Elliptic, "On-chain detection of pig butchering scam wallet infrastructure and cash-out patterns":
  https://www.elliptic.co/corpus/gen-3774/digital-network-intelligence/on-chain-detection-of-pig-butchering-scam-wallet-infrastructure-and-cash-out-patterns.html
  ("staggered settlement" across exchanges and time windows)
- RUSI, *Following the Fraud: The Role of Money Mules*, 2025 (Lloyds data; already used for mule exit speed).
None of these gives the distribution of split sizes or of the time between payments to different mules,
which is why those two settings are drawn over wide ranges instead of fixed.

### Revision 3: results (one run, `python3 experiments5.py`, outputs in `results3/`, figure `figures3/revision3_results.png`)

**Thresholds chosen by the search on calibration worlds (precision >= 90 %).** Our protocol (V3):
G2 share 20 %, concentration 30 %, pass-through 50 % in 24 h (OR), fan-out route with at least 2 other
accounts of the same fraud, within 6 h, amounts within a factor 2; second-seed floor 5 %.
One exchange alone (V1): G2 share 30 %, fan-out with 1 other account, 6 h, factor 1.5.
Re-searched on the same calibration worlds without the route, revision 2 reaches 38.5 % recall there (V3) and 35.0 % on test worlds E (precision 92.1 %): the gain below comes from the route, not from the new worlds.

**Fresh test worlds E (seeds 9000-9019, split drawn per fraud), G2 or G3, 95 % intervals over worlds:**

| | Precision | Recall | Value recall | False alerts per fraud |
|---|---|---|---|---|
| EUR 10k rule (one exchange) | 57.4 % | 8.2 % | 54.3 % | 0.16 |
| Revision 2 frozen, V3 | 88.9 % [86.8-90.6] | 39.6 % [36.5-42.7] | 71.7 % | 0.13 |
| **Revision 3, V3** | **87.5 % [84.6-89.5]** | **61.4 % [57.7-65.2]** | **81.8 %** | 0.22 |
| Revision 2 frozen, V1 | 88.9 % | 21.6 % | 57.8 % | 0.07 |
| Revision 3, V1 | 85.4 % | 35.7 % | 63.1 % | 0.16 |
| Revision 3, V3, G3 | 99.0 % | 33.2 % | 35.2 % | 0.01 |

Paired bootstrap over worlds (rev. 3 minus rev. 2, V3): recall +21.7 points [+19.0, +24.5];
precision -1.4 points [-3.0, +0.2]. Neither revision reaches the 90 % precision target on test worlds.

By role (V3, G2 or G3): own account 53.7 % -> 58.7 % (without T9: 61.3 % -> 66.5 %); mules 30.2 % -> 62.5 %
(without T7: 41.1 % -> 74.7 %); facilitators 80.5 % -> 64.9 % (the re-searched share floor is higher);
paid accomplices 1.4 % -> 1.4 %. Frauds with at least one involved account found: 59.0 % -> 64.8 %;
frauds whose own account is found: 54.6 % -> 53.7 %.
The route adds 551 accounts: 417 mules, 45 own accounts, 66 P2P sellers, 8 victims, 8 paid accomplices,
3 framed, 3 bait, 1 landlord. False-alert rate rises most for landlords (4.4 % -> 10.4 %) and P2P (1.8 % -> 3.9 %).

**Robustness (fixed split settings, 10 worlds each, V3 G2+).**
- Recall of revision 3 is at least that of revision 2 in all 16 settings, but the gain depends on speed:
  mules paid within 1 h: 66-74 % vs 38-41 %; within 24 h: 55-66 % vs 37-40 %; 72 h: 44-51 % vs 37-42 %;
  7 days: 40-42 % vs 37-38 % (no gain). Precision falls with slow fan-out: 78-85 % at 72 h - 7 days
  vs 85-89 % for revision 2.
- Number of handlers per fraud: 2 handlers: revision 3 is worse (precision 70 % vs 80 %, recall 44 % vs 45 %);
  3: 79 % / 53 % vs 82 % / 40 %; 5: 82 % / 61 % vs 83 % / 41 %; 10: 88 % / 63 % vs 87 % / 35 %.
- With the pilot split for every fraud (worlds E0): 87.0 % / 62.6 % vs 88.6 % / 39.5 %.

**Reading.** The fan-out route finds about half again as many involved accounts at a precision 1-2 points
lower, as long as frauds pay three or more mules within about a day. Against fraudsters who stagger
payments over days or use only two mules, it brings nothing and costs a few points of precision. No source
tells us how often each case happens, so we report both.

### Revision 3: what the sources do and do not say, and a check on our real Ethereum data

**Sources for fan-out as a laundering pattern** (none gives sizes, timing or number of mules):
- Vocalink / Mastercard, *The rise of the mule*, 2019 (UK Faster Payments data, 12 banks): sums broken into
  smaller amounts and dispersed across multiple accounts; one dispersion example over about 18.5 h with
  unequal amounts.
- Sun et al., MonLAD, WSDM 2022 (real bank data): fast fan-in and fan-out is trait 1 of laundering agents.
- FCA review of mule activity (140 cases, 22 firms), as reported by AML Watcher, Sept 2026: funds split into
  smaller transactions while passing through 2-5 mule accounts.
- Altman et al., AMLworld, NeurIPS 2023 (IBM / ETH, synthetic benchmark): fan-out (one account paying
  k >= 2 accounts) is one of 8 standard laundering patterns, taken from AMLSim (Suzumura and Kanezashi).
- Elliptic (pig-butchering typologies): "staggered settlement" across exchanges and time windows, i.e.
  scammers deliberately avoid paying several accounts at the same time.

**Check on our real data (Ethereum phishing seeds, Jul 2022 - Feb 2023, `realdata/bq/results/real_candidates.csv`).**
198 of 422 seeds paid at least two exchange deposit addresses (>= 100 EUR each). Over all pairs of deposit
addresses paid by the same seed: median time gap 593 h (about 25 days), median amount ratio 3.6; only 1.3 %
of pairs are within 6 h and a factor 2 (5.7 % within 24 h). With the revision-3 setting (2 siblings, 6 h,
factor 2) the route would fire for 6 of these 198 seeds (3.0 %), i.e. 2.9 % of their deposit addresses.
For crypto phishing cash-outs, fast fan-out to several exchange accounts is therefore rare. This is a
different fraud type from the bank-mule networks the sources describe, and the deposit addresses may be
the scammer's own accounts used over weeks, but it is the only measurement we have and it does not
support the "fast fan-out" condition under which revision 3 gains.

## Collector miss rate: the measured value (`experiments6.py`, `results4/`)

`p_cluster_miss` (the trace stops at the fraudster's own second wallet, so the accounts behind it are not
reached) was set to 0.3 without a source. No published rate exists for Ethereum: Victor (FC 2020, "Address
clustering heuristics for Ethereum") notes that without ground truth the error rate is very difficult to
quantify. The closest published figure is for Bitcoin and another heuristic (multi-input heuristic against
addresses reported by European exchanges, arXiv 2607.07414, 2026: pair recall 0.71).

We measured it on our own data (`realdata/bq/results/collector_stop_per_seed.csv`). The simulator draws the miss
once per fraud, so we count seeds: 293 phishing seeds send >= 90% of their money to one forwarding wallet; for 26
of them (8.9%, bootstrap 95% CI 5.8-12.3%) the trace stops there: 8 wallets are busy (> 1,000 transfers, not
followed) and 18 collectors pass nothing on within 180 days. Weighted by money: 3.4%.

Frozen rules (calibrated with 0.3), same test worlds E, only the miss rate changes (`results4/frozen_rules_by_miss_rate.csv`;
the 0.3 run reproduces `results3/main_results_E.csv` exactly):

| Miss rate | 10k rule precision | Rev 2 V3 precision | Rev 2 V3 recall | Rev 3 V3 precision | Rev 3 V3 recall |
| --- | --- | --- | --- | --- | --- |
| 0.3 (old) | 57.4% | 88.9% | 39.6% | 87.5% | 61.4% |
| 0.089 (measured) | 60.3% | 90.3% | 38.6% | 89.1% | 60.8% |
| 0.058 (CI low) | 60.6% | 90.3% | 38.4% | 89.1% | 60.7% |
| 0.123 (CI high) | 59.9% | 90.0% | 38.5% | 88.8% | 60.7% |
| 0.089 and collector 0.354 | 65.9% | 92.4% | 42.0% | 89.9% | 63.0% |

Precision rises by 1-3 points, recall moves by less than 1 point; the ranking of the methods does not change.
Revision 3 recalibrated on calibration worlds with 0.089 picks other values for V3 (kappa 0.5, pi 0.9 at 168 h,
fan-out amounts within x1.5) and reaches 89.3% precision, 65.3% recall on E (`results4/recalibrated_measured.csv`);
E had already been used, so we report the frozen rules as the main result.

## Collector share drawn per world, and the main test with measured settings (`experiments7.py`)

The share of frauds with a collector (`p_collector`) depends on the cutoff that defines a collector, and no source
fixes that cutoff. On our BigQuery data (1,448 phishing seeds) the share of seeds whose top recipient gets at least
the cutoff is 71.2% (50%), 51.5% (70%), 43.2% (80%), 35.4% (90%), 31.8% (95%), 26.7% (99%). The collector stop
rate barely moves with the cutoff: 7.3%, 7.2%, 7.2%, 8.9%, 9.3%, 8.7%. So we fix the stop rate at 8.9% and let each
world draw its own share, `p_collector_range=(0.267, 0.712)` in `sim.Config` (drawn from a child random generator,
so the rest of the world is unchanged; old configurations reproduce exactly).

`experiments7.py` re-runs every test stage of revision 3 with these settings and the frozen rules
(`results4/*_measured.csv`; 20 test worlds E, their drawn share from 30.5% to 69.2%, median 47.2%):

| Method (V3) | Precision | Recall | Value recall | False alerts per fraud |
| --- | --- | --- | --- | --- |
| 10k rule per exchange | 60.4% [53.0-66.9] | 10.1% [8.0-12.3] | 56.2% | 0.21 |
| Revision 2, G2+ | 90.1% [87.1-92.5] | 41.4% [39.3-43.4] | 72.6% | 0.15 |
| Revision 2, G3 | 98.4% [97.3-99.3] | 31.8% [29.4-34.1] | 31.8% | 0.02 |
| Revision 3, G2+ | 88.1% [85.7-90.2] | 62.2% [59.8-65.0] | 82.7% | 0.27 |
| Revision 3, G3 | 97.8% [96.5-98.7] | 33.0% [30.2-35.8] | 32.3% | 0.02 |
| Revision 3 one exchange (V1), G2+ | 86.9% [83.5-89.8] | 37.8% [35.1-40.9] | 65.6% | 0.18 |

Every number moves by less than 3 points against `results3/` and the conclusions stay: revision 3 finds the most
involved accounts with the protocol, revision 2 keeps the fewest false alerts, the 10k rule finds about 1 in 10.
By role and by pattern: `results4/recall_by_role_E_measured.csv`, `results4/recall_by_pattern_E_measured.csv`;
sweeps of the split and of the number of handlers: `results4/sweeps_measured.csv` (same pattern as before: the
fan-out route needs fast payments and 3 or more handlers). The website uses these settings and these results.

## Supervisor review (12 Nov 2026): no "whole fraud" branch, and grading at the blacklisting date (`experiments8.py`, `results5/`)

1. **Amount branch.** `X >= min(10k, F)` becomes `X >= 10k` (`Rule.whole_fraud=False`). An account that received the
   whole fraud already passes the share condition, so the "whole fraud" part added nothing. Same values as revision 2,
   test worlds E: G2 precision 90.1% -> 90.8%, found unchanged (41.4%), G1 and G3 unchanged.
2. **Evaluation date** (`evaltime.py`). Each fraud is graded at t_e = tau + 7 days or tau + 30 days with only the data
   available then (until now: once, at the end of the 180-day horizon). With the revision 2 values and no whole-fraud
   branch, G2 is 92.6% precision [SUPERSEDED: biased, the seed total was taken at the end; corrected value 88.6% at tau+7, see 'Blacklisting speed measured'] / 41.3% found at tau + 7 days, 92.1% / 41.4% at tau + 30 days, 90.8% / 41.4% at 180 days.
   Results barely move because in the simulator the money is distributed around the blacklisting date
   (median 2.7 days before; 90% of frauds within 2 days after). That delay is an assumption without source.
3. **Re-searched at each date** (same grid and goal), the chosen values change a lot (share 15-20%, concentration
   5-30%, pass-through 30-90% within 1-30 days) for results within 1-3 points: the optimum is flat, so single values
   should not be over-read. The revision 2 values without the whole-fraud branch keep >= 90% precision at every date. [SUPERSEDED by experiments9: with measured dates G2 is 84-85% before tau+90]

## Blacklisting speed, measured (13 Nov 2026): `blacklist_model`, `experiments9.py`, `results6/`

**Why.** Until now the blacklisting date tau was hand-set: 0-10 days after a 2-10 day collection, with all payments
in one burst around it. Measured on real data (`realdata/timing/`, tables in `realdata/bq/README.md`), it is not:

- ScamSniffer (the early-warning list our real-data test uses): listed a median 6 days after the first money
  (19% before it); seeds stay active for weeks (median 28 days) and 66% of the money leaves after the listing.
- Tether USDT freezes (query e, 2023): a median 26 days after the first money (15% after > 180 days);
  84% of the USDT is already gone when the freeze comes.

**Simulator** (`sim.Config.blacklist_model`; default `"old"` reproduces every earlier result exactly):
- `"alert"`: each fraud copies one real ScamSniffer seed: its listing delay and the delays at which its money
  reached each of its exchange deposit accounts (199 seeds, 574 accounts). Every payment to an exchange account
  (handler, P2P buyer, accomplice, framed customer) is shifted by such a delay.
- `"freeze"`: delay from a real Tether case (176 addresses that paid out before the freeze); payments spread
  over that address's real pay-out window (last USDT sent before the freeze), in the order of an alert seed.
- Separate random stream: the rest of the world (amounts, accounts, patterns) is identical across the three models.
- Horizon 365 days for the measured models (delays reach months).
- `evaltime.py` now also cuts the seed's total sent at the evaluation date (denominator of the share). Before,
  the final total was used, which made early grading look better: rev4 G2 at tau+7 d was 92.6% precision in
  `results5/`; with the fix (and 365 days) it is 88.6%.

**Check against the real data** (`validate_timing.py`, `results6/timing_validation.csv`, test worlds E):
alert worlds: first money at an exchange account a median 10.6 days after tau (real: 8.6); accounts reached by
tau / tau+7 / tau+30: 30 / 44 / 71% (real: 35 / 48 / 74%); 75% of the traced money paid after tau (real: 66%).

**Results** (rule revision 4, frozen; test worlds E; precision / found, found = of ALL accounts that will ever
receive the fraud's money):

| blacklist | graded at | accounts already reached | 10k rule | G1 | G2 | G3 |
|---|---|---|---|---|---|---|
| alert | tau + 1 d | 32% | 59.4 / 2.5 | 41.7 / 31.0 | 85.3 / 11.6 | 99.6 / 8.9 |
| alert | tau + 7 d | 44% | 52.4 / 3.5 | 42.2 / 43.2 | 84.3 / 15.1 | 99.6 / 11.3 |
| alert | tau + 30 d | 71% | 53.6 / 6.3 | 40.0 / 67.4 | 85.2 / 25.7 | 99.0 / 19.7 |
| alert | tau + 90 d | 91% | 53.8 / 7.7 | 39.0 / 86.5 | 89.5 / 33.9 | 98.8 / 26.3 |
| alert | end (365 d) | 100% | 52.7 / 8.7 | 35.7 / 95.0 | 90.3 / 36.7 | 98.9 / 28.2 |
| freeze | tau + 1 d | 87% | 55.9 / 7.9 | 44.2 / 81.8 | 88.1 / 33.0 | 99.7 / 24.4 |
| freeze | tau + 7 d | 99% | 54.5 / 8.9 | 41.1 / 93.7 | 89.0 / 38.3 | 99.7 / 28.9 |
| freeze | tau + 30 d | 99% | 53.5 / 8.9 | 39.4 / 94.1 | 90.0 / 37.7 | 99.6 / 28.6 |
| old | tau + 7 d | 99% | 56.3 / 8.3 | 43.8 / 93.5 | 88.6 / 38.8 | 99.6 / 29.8 |
| old | end (365 d) | 100% | 52.7 / 8.7 | 35.7 / 95.1 | 90.6 / 37.6 | 99.0 / 28.8 |

- With an early-warning list, what we can find grows with time after tau (G2: 15% at tau+7 d, 34% at tau+90 d).
- Graded early, G2 precision is about 85% (below the 90% target); P2P buyers are half of the false alerts (36 of 71 at tau+7 d; 27 of 99, about a quarter, at the end): early on,
  few accounts have been paid and a P2P buyer looks like a large share. G3 stays at 99-100% at every date.
- Re-searching the values at each date (`experiments9b.py`, `results6/research_by_blacklist_speed.csv`) does not
  bring G2 back to 90% on the test worlds (alert tau+7 d: 84.1%; tau+30 d: 85.2%): it is a limit of grading on
  partial data, not of the chosen values.
- Freeze lists come after the payments: results are close to the old ones from tau+7 d on.

**Website.** Two new selectors when creating a world: blacklist type (old / alert / freeze) and grading date
(end, tau + 1/7/30/90 days). At an early date, the counts and rates are over the accounts already reached.

## Website headline under measured timing (13 Nov 2026): `experiments10.py`

`experiments10.py` grades the test worlds of `experiments9.py` (results6/) with the 10k rule and revisions 2, 3 and 4
(V1 and V3), carrying each date's alerts onto the end-of-horizon table so that recall counts every account the
fraud will ever pay. Headline = early-warning timing, graded 90 days after blacklisting (90.5% of the accounts paid
by then): 10k rule 7.7% found / 53.8% precision; revision 4 G2 33.9% / 89.5%; revision 4 G3 26.3% / 98.8%;
revision 3 G2 48.9% / 88.4%. Files: `results6/site_main.csv`, `site_by_role.csv`, `site_by_pattern.csv`,
`site_curve.csv`; `webapp/build_data.py` and `webapp/build_world_default.py` (world 2027 with the same settings)
write them to the site. `webapp/rules.json` gains `rev4` (revision 2 values, `whole_fraud: false`).

## Stable zone of the searched values (13 Nov 2026, `experiments13.py`)

Instead of the single best combination, we keep every combination of the searched values with precision >= 90 % and
recall within 2 points of the best, on the calibration worlds (early-warning timing, graded at tau + 90 days). Same grid
as the search of revision 4 (20,160 combinations; 6,561 reach 90 % precision).

- Zone: 900 combinations. All have sigma_2 = 20 % and the OR mode. The behaviour thresholds are free inside it:
  kappa 5-70 %, pi 30-90 %, delta 24 h-30 d, sigma_dom and the amount route any value. At sigma_2 = 20 % the behaviour
  test hardly filters: the best member equals "no behaviour test" (calibration precision 90.9 % / recall 50.7 % of the accounts already paid at tau + 90 d; on test worlds "found" counts every account ever paid).
- The zone hardly moves with the date: 876 of the 900 are also in the zone at tau + 7 and tau + 30 days.
- Test worlds (tau + 90 d): every zone member gives 88.1-89.1 % precision and 35.7-37.0 % found. Revision 4 (shown as
  "Revision 2" on the site: sigma_2 15 %, kappa 50 %, pi 90 %, 24 h) is NOT in the zone: 89.5 % / 33.9 % on test,
  6 points of recall below the best on calibration.
- sigma_2 with and without the behaviour test (test, tau + 90 d, precision / found): 15 %: 89.5 / 33.9 vs 85.5 / 40.2;
  20 %: 91.2 / 31.8 vs 88.1 / 37.0; 30 %: 90.9 / 26.6 vs 88.1 / 30.2.
- Fan-out route at equal values (revision 4 + fan_k 2, 6 h, ratio 2.0), test, tau + 90 d: 89.3 % / 45.9 % found
  (revision 4: 89.5 / 33.9; revision 3: 88.4 / 48.9). The route alone brings +12 points of found for -0.2 point of
  precision and +0.05 false alert per fraud; the other thresholds of revision 3 add 3 points more.

Outputs: `results6/zone_members.csv`, `results6/zone_summary.json`.

### Correction (14 Nov 2026, `experiments14.py`, `experiments15.py`): the "free behaviour" zone was an artefact

The zone above says the behaviour test (kappa, pi) can be switched off. That is wrong, and the simulator is not the cause:

- The behaviour features are the same with hand-set and measured blacklisting dates (e.g. mules: pi_24 >= 0.9 for 64 %
  in both), and on every world set the behaviour test halves the false alerts for about 15 % of the true accounts
  (old-timing test worlds, sigma_2 = 15 %: 98 false alerts with it, 192 without). It removes landlords above all
  (calibration worlds of revision 2 at tau + 90 d, `cal_alert_tau90`, sigma_2 15 %: 47 -> 9 when adding the behaviour test to the no-behaviour rule at sigma 20 %; on the hard worlds `calhard_alert_tau90`: 35 -> 2).
- Cause 1, the worlds: experiments13 searched on the calibration worlds of revision 2 (5 patterns, 10 % framing, no bait,
  no salaries). There a share of 20 % alone reaches 90.9 % precision. The test worlds are harder on purpose (8 patterns,
  30 % framing, 20 % bait, salaries) and that rule falls to 88.1 %.
- Cause 2, the knife-edge: "most found with precision >= 90 %" picks the rule that is just above 90 %; a 1-point margin
  decides between keeping and dropping a safeguard. A bootstrap over the calibration worlds does not catch it, because
  the gap is a change of world, not noise.

Fix: 20 new calibration worlds made with the test settings (seeds 11000-11019, never used), and the constraint must hold
on the 5 % bootstrap bound (1,000 resamples of worlds). Zone (recall within 2 points of the best): 120 combinations.
- sigma_2 = 20 %, mode OR and delta = 24 h are fixed; kappa 10-70 % and pi 30-90 % are free. The behaviour test stays
  (no member switches it off: kappa >= 10 %, 24 h window); only its exact thresholds do not matter.
- Test worlds, tau + 90 d: precision 89.5-90.6 %, found 33.5-34.9 %. Revision 4 (shown as "Revision 2"): 89.5 % / 33.9 %,
  i.e. the same result. Its values are just outside the zone (sigma_2 15 %: 5 % bound 89.3 % on the hard calibration).
Outputs: `results6/zone_hard.json`, `results6/zone_hard_lo5.csv`.

### The G2 share on real data (14 Nov 2026, `realdata/analysis/sigma_check.py` -> `realdata/out/sigma_check.json`)

1,463 real pairs (seed, deposit address), on-chain, two hops. Share = X / money sent by the seed.
- Bigger share, more suspicious: the proxy "paid again by a blacklisted seed within 90 days" rises steadily with the
  account's share: < 1 %: 7.0 %; 1-5 %: 13.3 %; 5-15 %: 16.5 %; 15-20 %: 17.9 % [9.0-28.4]; >= 20 %: 23.3 % [19.5-27.4].
- No natural cut between 15 % and 20 %: only 38 pairs (2.6 %) fall between them, and their proxy overlaps both sides.
- Mismatch with the simulator: in the simulator an involved account almost never gets more than about 27 % of a fraud
  (99th percentile 26.4 %), because only 30 % of the money reaches our exchanges (cex_share, no source) and a fraud
  pays about 11 accounts of >= EUR 100. On real data half of the seeds reach a single deposit address and 14.8 % of the
  pairs receive >= 30 % of the seed's money (7.2 % >= 50 %). The value sigma_2 = 20 % found in simulation sits just
  under the simulator's ceiling: it reflects cex_share and the number of accounts per fraud, not a property of real
  frauds. Caveat: the real view is a lower bound (Ethereum only, two hops, labelled exchanges only).

## Simulator recalibrated on how real frauds spread over exchange accounts (14 Nov 2026, `experiments16.py`, results7/)

Real data (1,152 pairs with X >= EUR 100, 422 seeds, `realdata/analysis/compare_shares.py`): half of the seeds reach one
deposit account (median 1, 90th percentile 5); the share of the seed's money reaching deposit accounts is very spread
(median 15.8 %, 10th-90th percentile 1-92 %); the largest account gets a median 10.9 % (90th percentile 87 %).
The pilot simulator: 11 accounts per fraud, money reaching exchanges 31-73 %, largest share at most about 27 %.

New option `sim.Config.split_model = "real"`: each fraud copies one real seed (`realdata/out/split_params.json`): its number
of deposit accounts gives k, the sum of their shares replaces the fixed cex_share = 30 % (no source). The pilot mode is
unchanged (regression check: identical tables). Involved accounts per fraud: mean 3.1 -> 1.4 (median 1, as on real data).

Results, 20 new test worlds (seeds 13000-13019), graded at tau + 90 d:
| rule | precision | found | false alerts per fraud |
|---|---|---|---|
| 10k rule | 62.8 % | 17.7 % | 0.17 |
| revision 4 (shown as Revision 2), G2+ | 77.9 % | 31.5 % | 0.14 |
| revision 4, G3 | 93.2 % | 9.8 % | | (G3 and the thinning below: computed in a one-off check, not saved; to be re-run before any use)
Stable zone (hard calibration worlds 12000-12019, 5 % bootstrap bound >= 90 %): only 3 combinations, sigma_2 = 30 %,
kappa >= 70 % AND pi >= 70-90 % within 24 h; on test 89.5-90.7 % precision, 13.1-14.2 % found. The relative share
(X / money of the seed reaching our exchanges) does worse (zone: 7-10 % found) and is dropped.

Why precision falls: the involved accounts are now as few as on real data (1.4 per fraud), but the innocent accounts paid
by each fraud were not recalibrated (6.5 per fraud: P2P 2.9, services 1.7, victims 1.0, bait, framing, landlords). On real
data a seed reaches 2.7 deposit accounts on average IN TOTAL. Thinning the innocents to that real total (factor 0.20)
gives: revision 4 G2+ 94.6 % precision, G3 98.6 %, 10k rule 89.4 % (found unchanged). So precision now depends on the
number of innocents paid per fraud, which the simulator sets without a source, while the real view (Ethereum, two hops,
labelled exchanges, busy services excluded) is only a lower bound. "Found" does not depend on it.

### Status of `split_model = "real"` (14 Nov 2026): lower-bound stress scenario, not the main world

The on-chain counts it copies are a lower bound for exchange accounts: our trace stops after two hops (Griffin & Mei
trace five; most pig-butchering money reaches exchanges within that range), 90 % of the money is never traced to a deposit
address, and splits inside an exchange (internal transfers, P2P, small structured deposits) are invisible on-chain.
The same truncation applies to the innocents. Main results stay on the pilot split; "real" reads as "even if every
fraud used only one or two exchange accounts".

## Sourced simulator settings and the robust zone (14 Nov 2026, `experiments17*.py`, results8/)

### What changed in the world (main world = pilot split, measured ScamSniffer timing, test settings)
| setting | before | now | source (checked 14 Nov 2026) |
|---|---|---|---|
| share of a fraud's money reaching our exchanges (`cex_share`) | 30 %, no source | **50 %**, sensitivity 30 % and 86 % | Chainalysis, Money Laundering and Cryptocurrency (Jul 2024): "over 50 %" of illicit funds end at CEXs, directly or after obfuscation (figure from the gated report, quoted by the press; the public page gives no percentage). Griffin & Mei (SSRN 4742235, v1 Feb 2024): $4.3B of > $5B traced to exchanges within 5 hops (latest version: $4.4B) |
| new mule accounts (`p_new_mule_account`) | 25 % | **drawn per world in 25-50 %** | RUSI (2025, Lloyds data): most mule accounts are older than a year. FCA multi-firm review (23 Sep 2026): 47.1 % of offboarded mule accounts were closed within their first year (age at closure, a loose upper bound for "opened for the fraud") |
| accounts per fraud, innocents per fraud | 2-10 handler payments; innocent roles as before | unchanged, declared assumptions | no public source per fraud. FCA: proceeds usually cashed out between the 2nd and 5th mule account (depth of the chain). DOJ / TRM forfeiture case (Jun 2025): 144 OKX accounts, 93 scam deposit addresses, > 430 victims (one network) |
| on-chain deposit counts (`split_model="real"`) | | lower-bound stress scenario only | our BigQuery trace stops at 2 hops; Griffin & Mei trace 5, the DOJ/TRM case found funds reaching OKX after 11 hops |
New option `p_new_mule_range` (own random stream, drawn last): default worlds unchanged (regression check on seeds 9000-9001, old and alert timing: identical tables).

### Robust zone (`experiments17c.py`)
The zone of the searched values moves with the share of money reaching our exchanges (0.30: sigma_2 20 % with the
24 h behaviour test needed; 0.50: sigma_2 20-30 %, behaviour free, `experiments17b.py` with a grid widened to sigma_2 60 %
and kappa 90 %). So we keep the value sets that hold in all three plausible worlds (0.30, 0.50, 0.86): 5 % bootstrap
bound of precision >= 90 % on the hard calibration worlds of each (seeds 14000-14019, tau + 90 d), mean recall within
2 points of the best. 6,866 of 20,160+ combinations pass; zone = 60 combinations:
- **sigma_2 = 20 %, mode OR, delta = 24 h fixed; kappa 50-90 %; pi 50-90 %** (sigma_dom and the amount route free).
- Revision 4 (sigma_2 15 %, kappa 50 %, pi 90 %, 24 h) fails only on the 0.30 world (5 % bound 89.1 %). With
  sigma_2 = 20 % and nothing else changed it is a member of the zone (`experiments17d.py`, `results8/rev4_sigma20.json`).

### Test worlds (seeds 15000-15019, never used before), precision / found / false alerts per fraud
| world (cex_share) | date | 10k rule | revision 4 G2+ (sigma 15 %) | revision 4, sigma 20 % G2+ | G3 (sigma 20 %) |
|---|---|---|---|---|---|
| 0.50 | tau + 7 d | 72.8 / 7.8 / 0.12 | 91.0 / 23.5 / 0.09 | 92.6 / 22.5 / 0.07 | 100 / 16.2 |
| 0.50 | tau + 30 d | 76.0 / 11.9 / 0.13 | 89.4 / 33.9 / 0.14 | 92.5 / 33.1 / 0.09 | 99.5 / 24.6 |
| 0.50 | tau + 90 d | 77.3 / 15.0 / 0.14 | 91.9 / 42.1 / 0.12 | 94.2 / 40.8 / 0.08 | 99.3 / 30.7 |
| 0.50 | end | 76.7 / 16.5 / 0.16 | 92.7 / 45.6 / 0.12 | 94.3 / 43.9 / 0.09 | 99.2 / 33.0 |
| 0.30 | tau + 90 d | 67.0 / 8.9 / 0.14 | 90.9 / 36.8 / 0.12 | 93.3 / 34.6 / 0.08 | 99.2 / 26.9 |
| 0.86 | tau + 90 d | 84.5 / 23.8 / 0.14 | 92.9 / 48.4 / 0.12 | 95.0 / 47.1 / 0.08 | 99.3 / 32.5 |
Fan-out at equal values (0.50, tau + 90 d): revision 4 + fan-out 91.4 % / 56.6 %; revision 3: 91.6 % / 62.0 %.
One exchange alone (V1), revision 4: 89.5 % / 30.2 %.

Note on definitions: on test worlds "found" = flagged involved accounts / all accounts the fraud ever pays; on
calibration worlds the zone uses recall over the accounts already paid at tau + 90 d. False alerts per fraud divide by
the frauds that have paid at least one account at that date (experiments9 and later); `site_curve.csv`
(experiments10) divides by all frauds (0.089 vs 0.112 for the same rule at alert tau + 7 d).

## Revision 5 and the website in the sourced world (14 Nov 2026, `experiments18.py`, results9/)

Revision 5 = revision 4 with the G2 share sigma_2 = 20 % (V3, V4; V1 and V2 were already 20 %): the robust zone of
`experiments17c.py`. Shown on the website as "Revision 2" (the visitors do not know the earlier revisions); preset id
`rev5`, `webapp/rules.json`. World = `webapp/configs.py` TEST3_CFG with cex_share 0.50 and p_new_mule_range (0.25, 0.50)
(identical to experiments17.CFG for the alert timing). Test worlds 15000-15019.

Headline (alert timing, tau + 90 d, 20 test worlds, 95 % bootstrap intervals; `results9/site_main.csv`):
| rule | precision | found | money covered | false alerts per fraud |
|---|---|---|---|---|
| 10k rule | 77.3 % (73.2-81.7) | 15.0 % (13.1-17.1) | 63.0 % | 0.14 |
| revision 5 G1 (watch list) | 41.2 % | 91.9 % | 92.0 % | 4.26 |
| revision 5 G2+ (with the protocol) | 94.2 % (92.8-95.6) | 40.8 % (37.5-43.7) | 71.9 % | 0.08 |
| revision 5 G2+ (one exchange alone) | 93.7 % | 27.8 % | 63.0 % | 0.06 |
| revision 5 G3 | 99.3 % | 30.7 % | 35.2 % | 0.008 |
| revision 3 G2+ | 91.6 % | 62.0 % | 81.4 % | 0.18 |
| revision 4 G2+ (sigma_2 15 %, for comparison) | 91.9 % | 42.1 % | 72.5 % | 0.12 |
Over time (alert): revision 5 G2+ 91.5 / 16.2 % at tau + 1 d, 92.6 / 22.5 at 7 d, 92.5 / 33.1 at 30 d, 94.3 / 43.9 at the end;
G3 >= 99.2 % at every date. 93 % of the involved accounts have received money at tau + 90 d (`results9/visible.csv`).

Real Ethereum data re-graded with revision 5 (`realdata/analysis/grades_real.py` with FP1_RULE=results9/rule_rev5.json;
the revision 2 outputs are kept as `*_rev2.csv`): G1 428, G2 98, G3 14 deposit accounts (revision 2: 420, 103, 17).
Paid again by a blacklisted address within 90 days: G2 16.1 % [9.4-23.4], G3 36.4 % [6.7-75.0], unflagged 11.8 % [8.9-14.8].
Sensitivity sweeps in the same world (`experiments18s.py`, `results9/sweeps.csv`; tau + 90 d; mean over the 16 split
settings, then over 2 / 3 / 5 / 10 payments per fraud): revision 5 93.1 % / 40.8 % and 92.9 % / 48.9 %; revision 4
90.9 / 42.3 and 90.9 / 51.9; revision 3 89.5 / 54.4 and 89.4 / 62.6 (precision / found).
Timing check in the same world (`validate_timing.py`, `results9/timing_validation.csv`; FP1_OLD_WORLD=1 reproduces
results6): alert timing, pairs (fraud, account) reached by tau / tau + 7 / tau + 30 d: 35.0 / 51.3 / 75.5 % (real
ScamSniffer: 34.8 / 47.9 / 73.7 %); median first arrival tau + 6.4 d (real + 8.6 d); 67.9 % of the traced money sent
after tau (real 66.2 %). This compares dates only: the moment money reaches a deposit address is the moment the exchange
credits the account. The real shares are upper bounds (two hops only; longer paths arrive later).

### Plain 10k rule as the reference (15 Nov 2026, `experiments18p.py`, results10/)
The site's reference becomes the plain rule "account received >= EUR 10,000" (as applied in practice): 80.4 % (76.0-84.8)
precision, 15.0 % found, 0.12 false alerts per fraud (tau + 90 d, alert timing, test worlds 15000-15019). The version of
our earlier paper, >= min(EUR 10,000, F), is kept as `ten_k_paper` (77.3 % / 15.0 % / 0.14). `webapp/build_data.py` now
reads results10/ (the results9 version is `/tmp/build_data_results9.py` in the old sandbox; results9 unchanged).
The in-browser simulator (`webapi.py`, preset 10k) and `world_default.json` still use min(10k, F): to change together.

### Files from the other session (15 Nov 2026)
`experiments19.py` (innocent with a large share, innocent on two exchanges, common destination), `experiments19b.py`
(three worlds, P2P seller on two exchanges, G3 fixes tested), `experiments19c.py` (P2P seller on one account) and
`innocents.py` (share received by innocents) are stored here; their summaries are in results11/ (`exp19_summary.csv`,
`exp19b_summary.csv`, `exp19c_summary.csv`, `innocents.csv`, plus a copy of `share_bounds.json`). They expect the site's
py/ folder (detectors3, rules.json) as PY_DIR. Check (15 Nov 2026): `python3 tools/build_stress.py results11` in the site
repository rebuilds data/stress.json identical to the published file. The raw per-world CSVs stay in the other session.
