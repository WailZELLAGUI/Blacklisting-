"""Adds revision 4 (revision 2 thresholds, amount branch on the account's own amount only) to the two
sensitivity sweeps of experiments7 (mule speed x split spread; handlers per fraud). Same cached worlds,
same seeds; writes results4/sweeps_measured_rev4.csv (old rows + Rev4 rows)."""
import pickle
from dataclasses import replace

import pandas as pd

import detectors2 as D2
from detectors import score

R = pickle.load(open("results3/rules.pkl", "rb"))
rev4 = replace(R["rev2"]["V3"], whole_fraud=False)
sw = pd.read_csv("results4/sweeps_measured.csv")
rows = []
for spread in (0.0, 0.2, 0.5, 0.8):
    for wsc in (1 / 24, 1.0, 3.0, 7.0):
        df, _ = pickle.load(open(f"results4/sweep_s{spread}_w{wsc:.3f}_measured.pkl", "rb"))
        s = score(df, D2.grades(df, rev4, "V3") >= 2)
        rows.append(dict(setting="split", spread=spread, mule_window_h=24 * wsc, detector="Rev4 V3 G2+",
                         precision=s["precision"], recall=s["recall"], fp_per_seed=s["fp_per_seed"]))
for k in (2, 3, 5, 10):
    df, _ = pickle.load(open(f"results4/sweep_k{k}_measured.pkl", "rb"))
    s = score(df, D2.grades(df, rev4, "V3") >= 2)
    rows.append(dict(setting="handlers per fraud", k=k, detector="Rev4 V3 G2+",
                     precision=s["precision"], recall=s["recall"], fp_per_seed=s["fp_per_seed"]))
out = pd.concat([sw, pd.DataFrame(rows)], ignore_index=True)
out.to_csv("results4/sweeps_measured_rev4.csv", index=False)
c = out[out.detector.isin(["Rev2 frozen V3 G2+", "Rev4 V3 G2+"])]
print(c.groupby(["setting", "detector"])[["precision", "recall"]].mean().round(4))
