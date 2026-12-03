# Handoff: Fraudster +1 (Wail Zellagui's thesis chapter), state on 15 Nov 2026

Read this whole file before doing anything. The user is Wail Zellagui, a PhD student in cybersecurity at LORIA
(Université de Lorraine), defending in April 2027. **Always answer him in French.** He is precise and checks
everything: never give a number you did not compute or read from a checked source.

---

## 1. Goal

A thesis chapter and a public website about **"Fraudster +1"**:

- A crypto scam address (the *seed*) is blacklisted at date τ.
- We trace its money into **centralized-exchange (CEX) customer accounts** and give each account an **evidence grade**:
  - **G1**: watch list, no action;
  - **G2**: an analyst opens a case;
  - **G3**: strong case, the only grade that allows acting against the customer.
- Exchanges share what they see through a privacy-preserving protocol (OPRF, RFC 9497) without revealing their customers.
- **Baseline = the current "€10,000 rule"**: review an account that received ≥ €10k of the fraud.

The **evaluation** is a simulator (we know every account's role), plus indirect checks on **real Ethereum data**
(Google BigQuery).

---

## 2. Where things are

| What | Where |
|---|---|
| Public website (GitHub Pages) | repo **WailZELLAGUI/Blacklisting-** (capital B), branch **main**, last commit `677bd0d` (15 Nov). Branch `site-measured-timing` = same commit. Local clone: `/home/claude/blacklisting-` |
| Research code + results (NOT in git) | `/home/claude/fraudster_plus1` in the old sandbox. **Archive given to the user: `fp1_code.zip`**: scripts, READMEs, CSV/JSON results and BigQuery outputs; no `*.pkl` caches; no `site/` copy. Ask him to upload it; unzip it to `/home/claude/fraudster_plus1` |
| Project log of every experiment | `fraudster_plus1/README.md` (long, chronological; latest sections dated 14 Nov) |
| Slides for the supervisor (16:9, English) | https://claude.ai/artifact/AQ8r8ynBgukK3oqCy6Rdrx (slug 4c1d30ce-fced-4861-a14b-c224ebe6d331). **OUTDATED**: built on the 13 Nov world (results6) and the old rule (σ₂ 15 %), and calls the lead rule "revision 4" |
| Poster (A3, French, Design canvas) | https://claude.ai/artifact/VvmgkpQdppsuSTnEjHkGR1 (slug ea41d736-26bf-45dc-8a6f-e80705bf8a44). **Up to date** (results9, rule σ₂ 20 %) |
| Docs "Evidence Grades G1, G2, G3 and the Reason for Every Number" | slug 179eb6ac-5f51-4e11-9722-c67110d90815. **OUTDATED** (9 Nov) |
| Docs "Research Diagnosis and Methodology Design" | slug 2261ff96-6a09-4e9b-bd64-887d788e735e (3 Nov) |
| His earlier paper (source of the €10k baseline) | `/home/claude/paper/paper.pdf` (in the old sandbox only) |
| Public label datasets (re-downloadable from GitHub) | `/home/claude/data_raw`: OFAC lists, etherscan labels, forta, EllipticPlusPlus, coinmetrics, fx, etc. |

---

## 3. The rules today

The visitors of the site **do not know the revision history**. The lead rule is shown as **"Revision 2"**. In code,
`webapp/rules.json` and result files it is **`rev5`**.

### Rule values (`webapp/rules.json` → `rev5` → `V3`, i.e. with the sharing protocol)

- **G1** = received **≥ €100** AND (share of the fraud **≥ 1 %** OR **≥ €10,000** OR **same address** as another account of the fraud).
- **G2** = G1 AND **not a victim** AND share **≥ 20 %** (or ≥ €10k, or same address) AND behaviour. Behaviour = concentration **κ ≥ 50 %** (window ± 15 days) **OR** at least **90 % passed on within 24 h**.
- **G3** = G2 AND a clue a fraudster cannot plant on an innocent:
  - the same person at ≥ 2 exchanges (protocol);
  - OR a second, unrelated blacklisted seed paid it ≥ **5 %** (and ≥ €100);
  - OR the common-destination clue (counted once).
  - Rejected clue: "paid in two different months".
- Fixed: `whole_fraud = False`. The amount branch is X ≥ €10k only; the old "or the whole fraud" branch was removed after the supervisor review of 12 Nov.
- Other fields of the entry: `sigma_dom` 0.1, `amount_route` False.

### Revision history (internal only)

| Revision | What it is |
|---|---|
| 10k | baseline |
| rev2 | values searched on calibration worlds |
| rev3 | rev2 + fan-out route (fan_k 2, 6 h, ratio 2.0), searched again |
| rev4 | rev2 without the whole-fraud branch |
| **rev5** | rev4 with σ₂ 15 % → **20 %**: the robust zone of `experiments17c.py`. V1 already had 20 % |

### How each value was fixed (keep this distinction)

- **By hand, with a reason or a source:** €100 (Tsuchiya et al., USENIX Security 2025, address poisoning); 1 % (real: BLTE, 129 scams, this floor keeps 98.9 % of the money sent to non-victims); €10k (the baseline, plus the KYC threshold); ± 15 d window (no source, tested at ± 7 / ± 30 d).
- **Searched:** objective = maximise recall subject to precision ≥ 90 % (G2+), on calibration worlds, then frozen and tested once.
- **Robust zone** (`experiments17c.py`): value sets keeping the 5 % bootstrap lower bound of precision ≥ 90 % on hard calibration worlds in **all three** plausible worlds (cex_share 0.30 / 0.50 / 0.86); mean recall within 2 pts of the best. Result = 60 combinations:
  - **σ₂ 20 %, OR, δ 24 h: fixed;**
  - **κ 50-90 %, π 50-90 %: free.**
- **G3 μ = 5 %:** the lowest floor with no false alarm on calibration; at 1-2 %, shops paid by several fraudsters passed.
- The 24 h window agrees with RUSI: 85 % of money leaves mule accounts within 24 h.

---

## 4. The simulator today

The main world = `webapp/configs.py` TEST3_CFG = `experiments17.CFG`:

- **Blacklisting dates measured.**
  - `blacklist_model="alert"` copies ScamSniffer delays: 551 seeds, median 6.1 d after the first inflow.
  - The `freeze` variant copies Tether: 261 addresses, median 26.2 d.
  - `old` = hand-set; it must reproduce the earlier results exactly.
  - Graded at **τ + 90 d** (`evaltime.candidate_table_at`).
  - **Found** = flagged involved / ALL accounts the fraud will ever pay.
- **cex_share 0.50**: Chainalysis "over 50 %", tested at 0.30 and 0.86.
- **`p_new_mule_range` (0.25, 0.50)** drawn per world: RUSI; FCA 47.1 %.
- **Collectors measured on BigQuery:** 26.7-71.2 % of frauds use one; the trace is lost for 8.9 %.
- **Split = `split_model="pilot"`**: 2-10 handler payments per fraud.
  - `split_model="real"` copies the on-chain counts and is **only a lower-bound stress scenario**. Wail's point (correct): CEX laundering splits money inside exchanges and over many hops, and our on-chain view stops at 2 hops.
- **Hypotheses with no public source:** the number of CEX accounts per fraud, and the number of innocent accounts paid per fraud.
- **Test worlds 15000-15019** (never used to choose a value). Hard calibration worlds 14000-14019.

---

## 5. Current results (`results9/`, `experiments18.py`)

Alert timing, τ + 90 d, 20 test worlds.

| rule | precision | found | money covered | false alerts per fraud |
|---|---|---|---|---|
| €10k rule | 77.3 % | 15.0 % | 63.0 % | 0.14 |
| G1 (rev5) | 41.2 % | 91.9 % | 92.0 % | 4.26 |
| **G2+ (rev5, protocol)** | **94.2 %** (92.8-95.6) | **40.8 %** (37.5-43.7) | 71.9 % | 0.08 |
| G2+ one exchange alone | 93.7 % | 27.8 % | 63.0 % | 0.06 |
| G3 | 99.3 % | 30.7 % | 35.2 % | 0.008 |
| rev3 (fan-out) G2+ | 91.6 % | 62.0 % | 81.4 % | 0.18 |

### Over time (G2+, precision / found)

| graded at | τ+1 d | τ+7 | τ+30 | τ+90 | end |
|---|---|---|---|---|---|
| G2+ | 91.5 / 16.2 | 92.6 / 22.5 | 92.5 / 33.1 | 94.2 / 40.8 | 94.3 / 43.9 |

G3 ≥ 99 % at every date.

### Robustness (G2+, precision / found)

- cex_share 0.30: 93.3 / 34.6
- cex_share 0.86: 95.0 / 47.1
- Sweeps (`experiments18s.py`): 91-96 % precision.

### Timing check (`results9/timing_validation.csv`)

Pairs reached by τ / +7 / +30 d:

| | τ | τ+7 | τ+30 |
|---|---|---|---|
| Simulator | 35.0 % | 51.3 % | 75.5 % |
| Real | 34.8 % | 47.9 % | 73.7 % |

Real shares are upper bounds: two hops only.

### Real Ethereum data (re-graded with rev5)

`realdata/analysis/grades_real.py`, run with `FP1_RULE=results9/rule_rev5.json`; the old outputs are kept as `*_rev2.csv`.

- 1,448 phishing seeds sent €87.2M; €8.2M (9.4 %) is traced to 1,034 deposit addresses within 2 hops.
- Grades: G1 428, G2 98, G3 14.
- Paid again by a blacklisted address within 90 d: G2 16.1 %, G3 36.4 % [6.7-75], unflagged 11.8 %. A hint, not a proof.
- The share received rises monotonically with "paid again" (`sigma_check.py`):

| share received | < 1 % | 1-5 % | 5-15 % | 15-20 % | ≥ 20 % |
|---|---|---|---|---|---|
| paid again | 7 % | 13 % | 17 % | 18 % | 23 % |

- No natural cut between 15 % and 20 %.

---

## 6. What changed in the last session (13-15 Nov)

1. **Measured blacklisting timing** (ScamSniffer, Tether) and the τ + offset evaluation.
2. **rev4.** The site shows a single lead rule named "Revision 2". The timeline block was added to the site, then removed (decision of 14 Nov: a single world is too noisy; the Results page shows the 20-world curve).
3. **The slides were restructured** in the order:

   problem → traceability period → hypotheses H1-H6 → formal rule → optimisation → protocol → results → real data → limits / questions.

   Then they went OUTDATED, see section 2.
4. **The stable zone saga** (important, see section 7). Its outcome is the robust zone and **rev5 (σ₂ 20 %)**.
5. **Sourced world settings** (cex_share 0.50, mule range), `experiments17*`, `experiments18*`. Everything recomputed. The site was rebuilt and merged to `main`:
   - a "Stable values" box in the simulator's advanced settings;
   - the cex slider default 0.5;
   - the real tab re-graded;
   - a clearer caption on the sim-vs-real timing curve.
6. **New options in `sim.py`:** `split_model`, `p_new_mule_range`. Both use their own random streams, so the default worlds are unchanged (regression-checked).
7. **New option in `detectors2.Rule`:** `rel_share`, with `add_rel_columns`. Abandoned (worse); kept off.
8. **Poster created**, French, A3.
9. **Two background agents** reviewed coherence and sources; their fixes are applied, see section 8.

---

## 7. Failed attempts and traps (do not repeat)

- **"Free behaviour" zone (`experiments13.py`) = artefact.**
  - What happened: the search was done on the EASY calibration worlds of rev2 (5 patterns, 10 % framing, no bait or salaries). There, a 20 % share alone gave 90.9 % precision, so the search dropped κ/π. On the hard test worlds it fell to 88.1 %.
  - The truth: the behaviour test halves the false alerts for about 15 % of the true accounts, in every world, and removes landlords above all.
  - Fix: calibrate on worlds as hard as the test, with a bootstrap margin, and across plausible worlds (`experiments14`, `15`, `17c`).
- **`split_model="real"` as the main world = wrong.**
  - On-chain counts undercount CEX accounts and innocents: 2 hops only; the DOJ/TRM case reached OKX after 11 hops; splits inside exchanges are invisible.
  - It gave rev4 77.9 % / 31.5 % (`results7/`). It is a lower-bound scenario only.
  - The "innocents thinned to real counts → 94.6 %" figure is also invalid, for the same reason, and was never saved.
- **Relative share** (X / money of the seed reaching our exchanges): worse (zone 7-10 % found). Dropped.
- **Never reuse "92.6 % at τ+7".** It was biased: the seed total was taken at the end. The corrected value is 88.6 % (old timing).
- **Grid edges.** The first zone at cex 0.5 sat at the top of the grid (σ 30 %). Always check that the zone is inside the grid (`experiments17b` widened σ to 60 % and κ to 90 %).
- **Sandbox limits.**
  - The CDN (Chart.js), Pyodide and npm are blocked: the site was tested with a stubbed Chart.js in headless Chrome (`/tmp/shot5.py` style), never with real charts or in-browser Python. Ask Wail to check the "create a world" button and the charts.
  - The GitHub Pages API is blocked through the proxy.
  - Pushes may hit a 503 "credential service unavailable": wait and retry.
  - The repo URL needs the capital B.
- **A wrong claim retracted earlier.** I once said main's history contained a "Claude" commit and that the README was lost. It was a stale local clone. The history is clean.
- **Do not narrate a re-check as the user's approval.** Only push when he asks.

---

## 8. Sources, with their exact status

Checked by an agent on 14 Nov 2026. Quote them only as below.

| Source | What it supports | Status / exact figure |
|---|---|---|
| Chainalysis, *Money Laundering and Cryptocurrency* (Jul 2024) | cex_share 0.50 | "over 50 %" of illicit funds end at CEXs, directly or after obfuscation. The figure is from the **gated report, quoted by the press** (Crypto Briefing on TradingView); the public page https://www.chainalysis.com/blog/money-laundering-cryptocurrency/ gives no percentage. Cite it as such |
| Griffin & Mei, *How Do Crypto Flows Finance Slavery?*, SSRN 4742235 | 0.86 bound, victim refunds, hops | **v1 (Feb 2024):** > $5B touched, $4.3B traced to exchanges, traces stop at 5 hops, 14,350 deposit addresses, 104,460 inducement payments (98,509 ≤ $500), each deposit address assigned to one user. **Latest (AFA) version:** $4.4B, 89,583 deposit addresses, 98,682 inducement payments per year, $27.8B per year. Say which version you cite |
| FCA multi-firm review, *Money mules: mule activity and cashing out findings* (23 Sep 2026) | mule account age range | https://www.fca.org.uk/publications/multi-firm-reviews/money-mules-activity-cashing-out-findings. Cash-out "between the second and fifth account" (depth of the chain, not breadth). 47.1 % of account tenures closed within the first year (114,984 accounts); EMI 74.1 % and PI 56.9 % within 6 months |
| RUSI, Westmore & Owen, *Following the Fraud: The Role of Money Mules* (14 Aug 2025, Lloyds data) | δ 24 h, mule speed | https://static.rusi.org/following-the-fraud-the-role-of-money-mules.pdf. 28 % leaves within 15 min, a further 25 % within 1 h (so **about 53 %**), and "less than 15 % remained after 24 h" (so **over 85 %**) |
| Europol EMMA 9 (EBF press release, 4 Dec 2023) | context only | 10,759 mules, 474 recruiters, 1,013 arrests. Per recruiter, not per fraud |
| TRM Labs 2026 Crypto Crime Report | do NOT use for CEX share | the "−30 % via CEX" figure is **only for sanctions-linked flows** |
| Chainalysis 2026 crypto money laundering (27 Jan 2026) | context | https://www.chainalysis.com/blog/2026-crypto-money-laundering/. Chinese-language networks launder over 10 % of pig-butchering funds; $16.1B in 2025 |
| Tsuchiya et al., USENIX Security 2025 | €100 floor | 270M address-poisoning attacks, 17M victims |
| DOJ $225M forfeiture (via TRM blog, Jun 2025) | on-chain undercount | 144 OKX accounts, 93 scam deposit addresses, > 430 victims; funds reached OKX after 11 hops |
| ICIJ, Huione → exchanges (20 Nov 2025) | context | 2,697 Binance and 32,384 OKX deposit addresses |
| Wu et al., arXiv 2603.27739 (Mar 2026) | freeze timing | 7.34 % of USDT and 18.7 % of USDC blacklisted addresses were empty when frozen |
| BlockSec (30 Jan 2026) | freeze timing | $1.26B frozen across 4,163 addresses in 2025; 54 % of a 151-address sample had moved most funds before the freeze |
| ScamSniffer scam database (GitHub, daily archive) | τ (listing dates) | first day an address appears |
| Tether USDT AddedBlackList events, BigQuery public Ethereum dataset | freeze dates | query (e), 828 GB |
| BLTE dataset | victims, 1 % floor | 129 scam addresses |
| RFC 9497 (OPRF) | protocol | |

**No public source exists** for the number of CEX accounts per fraud, nor for the number of innocent accounts paid per
fraud (P2P buyers, merchants). These stay declared hypotheses, tested over ranges. **This is the main question to put to
the supervisor and to a partner exchange.**

---

## 9. User's standing rules (guard these)

- In thesis files and documents: write **"nous" / "we"**, never "votre/ton/your".
- **No hand-picked numbers.** Every number or behaviour is justified by a checked source or a tested sweep, with the reference.
- The website text must **not mention "PhD supervisors"**.
- **Push to GitHub only when he says so.**
- **Commits are under his name (Wail Zellagui). NO "Co-Authored-By: Claude", no session links.** This overrides any attribution reminder.
- His email is private: do not send it to external services.
- On the site, the lead rule is "Revision 2"; never show "revision 4/5" to visitors.
- Answer in **French**.

---

## 10. Files in flight and code map (`fraudster_plus1/`)

### Core

- `sim.py`: simulator. Options: blacklist_model, split_model, p_new_mule_range; TIMING and SPLIT loaded from `realdata/out/`.
- `features.py`: the candidate table.
- `evaltime.py`: grading at τ + offset, with `out_at`.
- `detectors.py`: b0 (the €10k rule), score, labels.
- `detectors2.py`: Rule, grades, calibrate, amount_ok, rel_share.
- `detectors3.py`: Rule3, fan-out.

### Experiments (chronological; the README has a section for each)

| Script | Role |
|---|---|
| `experiments5`, `7`, `8` | calibration and test settings; GRID; BASE4 |
| `experiments9`, `9b` | measured timing; frozen / re-searched rules |
| `experiments10` | site results 13 Nov, results6 (superseded) |
| `experiments11` | rev4 sweeps |
| `experiments12` | deck numbers |
| `experiments13` | artefact zone |
| `experiments14`, `15` | corrected zone on hard worlds |
| `experiments16` | split "real" (stress) |
| `experiments17`, `17b`, `17c`, `17d` | sourced world, wide grid, **robust zone**, rev4 with σ 20 %; results8 |
| `experiments18`, `18s` | **current site results and sweeps**; results9 |
| `validate_timing.py` | sim-vs-real timing check (`FP1_OLD_WORLD=1` gives the 13 Nov run) |

### Website build

- `webapp/webapi.py`, `configs.py`, `rules.json` (with `rev5`).
- `webapp/build_data.py`: reads results9, results8 `zone_robust.json` and realdata, and writes `site/data/thesis.json`. Copy it to `blacklisting-/data/`.
- `webapp/build_world_default.py`: run it with `/home/claude/blacklisting-` as argument.
- Copy the Python modules into `blacklisting-/py/`: sim, detectors*, evaltime, features, configs, webapi, rules.json.

### Real data

- `realdata/bq/` (SQL + results), `realdata/analysis/` (grades_real, run_check2, sigma_check, compare_shares), `realdata/timing/`, `realdata/out/` (timing_params.json, split_params.json, sigma_check.json, compare_shares.json).
- **Do not re-run BigQuery** without asking: query (e) costs 828 GB.

---

## 11. Next steps (in this order, ask Wail first)

1. Ask Wail to **open the live site** and check two things that could not be tested here:
   - "create a world" (in-browser Pyodide);
   - the Chart.js charts.
2. **Update the slides** (slug 4c1d30ce…) to results9 and rev5:
   - lead rule "Revision 2" or keep the internal history for the supervisor? Ask;
   - replace slide 17 "flat optimum" with the robust-zone story, and the experiments13 artefact as a method lesson;
   - new results tables;
   - the "four questions" slide.
3. **Update the Docs artifact** 179eb6ac (value-by-value justification), with the sources of section 8.
4. Possibly an **English version of the poster**.
5. Discuss with the supervisor:
   - how to measure accounts and innocents per fraud (exchange data);
   - whether to report the robust zone (a range) rather than a point;
   - the fan-out variant (rev4 + fan-out at equal values: 91.4 % / 56.6 % at cex 0.5, τ + 90; route fires for only 6 of 198 real frauds).
6. Small open items:
   - `README.md` notes two numbers that were never saved (rev4 G3 93.2 % in the split-real world, and the thinning); re-run them before any use.
   - False alerts per fraud are divided by different denominators: frauds reached at that date (experiments9 and later) vs all frauds (experiments10).
   - Two old remote branches to delete in the GitHub UI (Wail).
   - The status of the BigQuery queries d1/d2 he was to run earlier: ask.
