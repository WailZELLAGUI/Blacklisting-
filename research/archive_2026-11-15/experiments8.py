"""Supervisor review (12 Nov 2026): two changes, measured.

1. Revision 4 = revision 2 without "or the whole fraud" in the amount branch (X >= 10k only).
   Re-searched on calibration worlds with the same grid and goal (most involved accounts found
   with >= 90% precision), then tested once on the test worlds E.
2. Evaluation date. Until now every account was graded at the end of the 180-day horizon. Here each
   fraud is graded at t_e = tau + 7 days and tau + 30 days (tau = blacklisting date), with only the
   data available then (evaltime.py). The rule is searched again at each date on calibration worlds
   graded at that same date, then tested on the test worlds graded at that date.

Settings: the measured collector settings of experiments7.py. Outputs: results5/.
"""
from __future__ import annotations

import json
import os
import pickle
import time
from dataclasses import asdict, replace

import pandas as pd

import detectors2 as D2
import experiments5 as E5
import experiments7 as E7
from detectors import b0, score
from evaltime import tables_at
from sim import DAY

OUT = "results5"
os.makedirs(OUT, exist_ok=True)
CAL_CFG = E5.CAL3_CFG.with_(**E7.MEASURED)
TEST_CFG = E7.TEST3_CFG
OFFSETS = {"end of horizon (180 days)": None, "tau + 30 days": 30 * DAY, "tau + 7 days": 7 * DAY}
BASE4 = D2.Rule(sigma_g1=0.01, g3_rep=False, whole_fraud=False)


def cached(name, fn):
    path = f"{OUT}/{name}.pkl"
    if os.path.exists(path):
        return pickle.load(open(path, "rb"))
    r = fn()
    pickle.dump(r, open(path, "wb"))
    return r


def table(cfg, seeds, off, tag):
    if off is None:
        return cached(f"{tag}_end", lambda: E5.tables(cfg, seeds)[0])
    return cached(f"{tag}_tau{int(off / DAY)}", lambda: tables_at(cfg, seeds, off, procs=2))


def search(cal):
    r, _ = D2.calibrate(cal, "V3", E5.TARGET, BASE4, grid=E5.GRID)
    return D2.choose_ms_floor(cal, r, "V3")[0]


def main():
    t0 = time.time()
    R = pickle.load(open("results3/rules.pkl", "rb"))
    rev2 = R["rev2"]["V3"]
    rows, rules = [], {}
    for label, off in OFFSETS.items():
        cal = table(CAL_CFG, E5.CAL3_SEEDS, off, "cal")
        test = table(TEST_CFG, E5.TESTE_SEEDS, off, "test")
        r4 = search(cal)
        rules[label] = asdict(r4)
        cand = {"10k rule": None, "rev2 (frozen)": rev2, "rev2 without whole fraud (same values)": replace(rev2, whole_fraud=False),
                "rev4 (re-searched at this date)": r4}
        for name, r in cand.items():
            if r is None:
                s = score(test, b0(test))
                rows.append(dict(date=label, rule=name, grade="flag", precision=s["precision"], found=s["recall"],
                                 false_alerts_per_fraud=s["fp_per_seed"]))
                continue
            g = D2.grades(test, r, "V3")
            for k in (1, 2, 3):
                s = score(test, g >= k)
                rows.append(dict(date=label, rule=name, grade=f"G{k}+", precision=s["precision"], found=s["recall"],
                                 false_alerts_per_fraud=s["fp_per_seed"]))
        print(f"{label}: done ({time.time() - t0:.0f}s) rule {r4}", flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(f"{OUT}/results_by_date.csv", index=False)
    json.dump(dict(rules=rules, minutes=round((time.time() - t0) / 60, 1)), open(f"{OUT}/rules_rev4.json", "w"),
              indent=2, default=str)
    print(res.round(3).to_string())


if __name__ == "__main__":
    main()
