"""Collector miss rate: replace the unsourced 0.3 by the rate measured on our real data (BigQuery, query a-c).

Measured (realdata/bq/results/collector_stop_per_seed.csv): among the 293 phishing seeds that send >= 90 % of their
money to one forwarding wallet, the trace stops at that wallet for 26 seeds (8.9 %, bootstrap 95 % CI 5.8-12.3 %):
8 wallets are 'busy' (> 1,000 transfers, not followed) and 18 collectors pass nothing on within 180 days.

A. frozen rules (results3/rules.pkl, calibrated with 0.3) on the same test worlds E, only the miss rate changes:
   0.3 (check: must reproduce results3/main_results_E.csv), 0.089 (measured), 0.058 and 0.123 (CI bounds).
   Plus p_collector 0.354 (BigQuery: 35.4 % of 1,448 phishing seeds send >= 90 % to one address; BLTE gave 0.67).
B. revision 3 recalibrated on the calibration worlds with the measured rate, then tested on E with the measured rate.
"""
from __future__ import annotations

import json
import os
import pickle
import time
from dataclasses import asdict

import numpy as np
import pandas as pd

import detectors2 as D2
import detectors3 as D3
import experiments5 as E5
from detectors import b0, b1

OUT = "results4"
os.makedirs(OUT, exist_ok=True)
MEASURED, LO, HI = 0.089, 0.058, 0.123
P_COLLECTOR_BQ = 0.354


def cached(name, fn):
    path = f"{OUT}/{name}.pkl"
    if os.path.exists(path):
        return pickle.load(open(path, "rb"))
    r = fn()
    pickle.dump(r, open(path, "wb"))
    return r


def flagset(df, rules2, rules3):
    f = {"B0 10k per exchange": b0(df), "B1 10k identity shared": b1(df)}
    for vis in ("V1", "V3"):
        f[f"Rev2 frozen {vis} G2+"] = D2.grades(df, rules2[vis], vis) >= 2
        g3 = D3.grades(df, rules3[vis], vis)
        f[f"Rev3 {vis} G2+"] = g3 >= 2
        f[f"Rev3 {vis} G3"] = g3 >= 3
    return f


def main():
    t0 = time.time()
    R = pickle.load(open("results3/rules.pkl", "rb"))
    rules2, rules3 = R["rev2"], R["rev3"]
    rows = []
    runs = [("miss 0.3 (old value)", dict(p_cluster_miss=0.3)),
            ("miss 0.089 (measured)", dict(p_cluster_miss=MEASURED)),
            ("miss 0.058 (CI low)", dict(p_cluster_miss=LO)),
            ("miss 0.123 (CI high)", dict(p_cluster_miss=HI)),
            ("miss 0.089, collector 0.354", dict(p_cluster_miss=MEASURED, p_collector=P_COLLECTOR_BQ))]
    for name, kw in runs:
        cfg = E5.TEST3_CFG.with_(**kw)
        test, _ = cached("testE_" + "_".join(f"{k}{v}" for k, v in kw.items()), lambda: E5.tables(cfg, E5.TESTE_SEEDS))
        res = E5.evaluate(test, flagset(test, rules2, rules3))
        res.insert(0, "run", name)
        res["n_traced_seeds"] = int(test.drop_duplicates(["world", "seed"]).coll_found.sum())
        rows.append(res)
        print(f"{name}: done ({time.time()-t0:.0f}s)", flush=True)
    A = pd.concat(rows, ignore_index=True)
    A.to_csv(f"{OUT}/frozen_rules_by_miss_rate.csv", index=False)

    # check against the published table
    old = pd.read_csv("results3/main_results_E.csv").set_index("detector")
    chk = A[A.run == "miss 0.3 (old value)"].set_index("detector")
    common = [d for d in chk.index if d in old.index]
    diff = float((chk.loc[common, ["precision", "recall"]] - old.loc[common, ["precision", "recall"]]).abs().max().max())
    print("check vs results3/main_results_E.csv, max abs difference:", diff, flush=True)

    # B. recalibrate revision 3 with the measured rate
    calcfg = E5.CAL3_CFG.with_(p_cluster_miss=MEASURED)
    cal, _ = cached("cal3_measured", lambda: E5.tables(calcfg, E5.CAL3_SEEDS))
    rules3m = {}
    for vis in ("V1", "V3"):
        p, s = D3.calibrate(cal, vis, E5.TARGET, E5.BASE, grid=E5.GRID)
        p, _ = D3.choose_ms_floor(cal, p, vis)
        rules3m[vis] = p
        print(f"recalibrated rev3 {vis}: {p} ({time.time()-t0:.0f}s)", flush=True)
    test, _ = cached(f"testE_p_cluster_miss{MEASURED}", lambda: None)
    fl = {"Rev3 recalibrated V1 G2+": D3.grades(test, rules3m["V1"], "V1") >= 2,
          "Rev3 recalibrated V3 G2+": D3.grades(test, rules3m["V3"], "V3") >= 2,
          "Rev3 recalibrated V3 G3": D3.grades(test, rules3m["V3"], "V3") >= 3}
    B = E5.evaluate(test, fl)
    B.to_csv(f"{OUT}/recalibrated_measured.csv", index=False)
    changed = {v: {k: (getattr(rules3[v], k), getattr(rules3m[v], k))
                   for k in asdict(rules3m[v]) if getattr(rules3[v], k) != getattr(rules3m[v], k)} for v in rules3m}
    json.dump(dict(check_max_abs_diff=diff, changed_parameters=changed, minutes=round((time.time() - t0) / 60, 1)),
              open(f"{OUT}/log.json", "w"), indent=2, default=str)
    cols = ["run", "detector", "precision", "prec_lo", "prec_hi", "recall", "rec_lo", "rec_hi", "n_traced_seeds"]
    print(A[cols].round(3).to_string())
    print(B[["detector", "precision", "prec_lo", "prec_hi", "recall", "rec_lo", "rec_hi"]].round(3).to_string())
    print("changed rule parameters:", changed)


if __name__ == "__main__":
    main()
