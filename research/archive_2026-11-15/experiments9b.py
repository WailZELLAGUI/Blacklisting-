"""Follow-up of experiments9: the frozen revision-4 values fall below 90% precision when grading early.
Re-search the values on calibration worlds graded at the same date and blacklist model (same grid and goal as
experiments8: most involved accounts found with >= 90% precision), then test once on the test worlds E.
found = of ALL accounts that will ever get the fraud's money (end of horizon). Outputs: results6/."""
from __future__ import annotations

import json
import os
import pickle
from dataclasses import asdict, replace

import pandas as pd

import detectors2 as D2
import experiments5 as E5
import experiments7 as E7
import experiments8 as E8
import experiments9 as E9
from detectors import labels
from evaltime import tables_at
from sim import DAY

CASES = [("alert", 7), ("alert", 30), ("alert", 90), ("freeze", 7), ("old", 7)]


def cal_table(model, off):
    cfg = E5.CAL3_CFG.with_(**E7.MEASURED, blacklist_model=model, horizon_days=E9.H)
    return E9.cached(f"cal_{model}_tau{off}", lambda: tables_at(cfg, E5.CAL3_SEEDS, off * DAY, procs=4))


def main():
    frozen = replace(pickle.load(open("results3/rules.pkl", "rb"))["rev2"]["V3"], whole_fraud=False)
    rows, rules = [], {}
    for model, off in CASES:
        r = E8.search(cal_table(model, off))
        rules[f"{model} tau+{off}d"] = asdict(r)
        test = E9.table(model, off)
        n_all = int(labels(E9.table(model, None))[0].sum())
        for name, rule in (("rev4 frozen", frozen), ("re-searched at this date", r)):
            g = D2.grades(test, rule, "V3")
            for k in (1, 2, 3):
                rows.append(dict(blacklist=model, date=f"tau + {off} d", rule=name, grade=f"G{k}+",
                                 **E9.score_vs_all(test, g >= k, n_all)))
        print(model, off, r, flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(f"{E9.OUT}/research_by_blacklist_speed.csv", index=False)
    json.dump(rules, open(f"{E9.OUT}/rules_by_blacklist_speed.json", "w"), indent=2, default=str)
    print(res.round(3).to_string())


if __name__ == "__main__":
    main()
