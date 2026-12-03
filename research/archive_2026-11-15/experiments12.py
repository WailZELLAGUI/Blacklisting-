"""Numbers for the supervisor deck under the headline setting (early-warning timing, graded 90 days after
blacklisting, 20 test worlds, frozen rules). Uses results6/test_alert_{end,tau90}.pkl (experiments9.py) and the
same carry-over as experiments10.py. Output: results6/deck_numbers.json."""
import json, pickle
from dataclasses import replace
import numpy as np, pandas as pd
import detectors2 as D2
from detectors import b0, score, labels
from experiments10 import load, on_end

R = pickle.load(open("results3/rules.pkl", "rb"))
end, df = load("alert", "end"), load("alert", "tau90")
fl = {}
for vis in ("V1", "V3"):
    g = D2.grades(df, replace(R["rev2"][vis], whole_fraud=False), vis)
    fl[f"G1 {vis}"], fl[f"G2+ {vis}"], fl[f"G3 {vis}"] = g >= 1, g >= 2, g >= 3
for th in (1000, 2500, 5000, 10000, 15000, 25000):
    fl[f"10k@{th}"] = b0(df, th)
F = on_end(end, df, fl)
pos, neg = labels(end)
n_seed = end.groupby(["world", "seed"]).ngroups
out = dict(n_frauds=n_seed,
           accounts_per_fraud_end=round(len(end) / n_seed, 1),
           involved_per_fraud=round(pos.sum() / n_seed, 2),
           paid_by_tau90_per_fraud=round(len(df) / n_seed, 1),
           scores={k: {m: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v)
                       for m, v in score(end, s).items()} for k, s in F.items()},
           list_per_fraud={k: round(float(F[k].sum()) / n_seed, 2) for k in ("G1 V3", "G2+ V3", "G3 V3")})
roles = ["SELF", "MULE", "FACILITATOR", "VICTIM", "LANDLORD", "P2P", "FRAMED", "SERVICE", "ACCOMPLICE"]
out["by_role"] = {r: {k: round(float(F[k][end.role == r].mean()), 4) for k in ("10k@10000", "G1 V3", "G2+ V3", "G3 V3")}
                  for r in roles if (end.role == r).any()}
json.dump(out, open("results6/deck_numbers.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "scores"}, indent=1))
for k, s in out["scores"].items():
    print(k, s["recall"], s["precision"], s["value_recall"], round(s["fp_per_seed"], 3))
