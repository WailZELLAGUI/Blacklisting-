"""Results for the website under the measured blacklisting timing (13 Nov 2026).

Headline: early-warning list ("alert", ScamSniffer timing), each fraud graded 90 days after blacklisting.
Why 90 days: in the alert worlds, 90% of the exchange accounts a fraud will ever pay have received money by
then (results6/results_by_blacklist_speed.csv, column visible); earlier dates are shown in the curve.
Rules frozen (results3/rules.pkl): revision 2, revision 3 (fan-out route), revision 4 (= revision 2 values
without the whole-fraud branch). found = of ALL accounts that will ever get the fraud's money (end of horizon):
a pair not yet paid at the date counts as not found; an innocent account not yet paid is not an alert.
Inputs: results6/test_<model>_<date>.pkl (experiments9.py). Outputs: results6/site_*.csv.
"""
from __future__ import annotations

import pickle
from dataclasses import replace

import numpy as np
import pandas as pd

import detectors2 as D2
import detectors3 as D3
import experiments5 as E5
from detectors import b0

OUT = "results6"
DATES = {"tau7": 7, "tau30": 30, "tau90": 90, "end": None}
HEADLINE = ("alert", "tau90")
KEY = ["world", "seed", "aid"]


def load(model, date):
    return pickle.load(open(f"{OUT}/test_{model}_{date}.pkl", "rb"))


def flagset(df, R):
    f = {"B0 10k per exchange": b0(df)}
    for vis in ("V1", "V3"):
        g2 = D2.grades(df, R["rev2"][vis], vis)
        g4 = D2.grades(df, replace(R["rev2"][vis], whole_fraud=False), vis)
        g3 = D3.grades(df, R["rev3"][vis], vis)
        f[f"Rev2 frozen {vis} G2+"], f[f"Rev2 frozen {vis} G3"] = g2 >= 2, g2 >= 3
        f[f"Rev3 {vis} G2+"], f[f"Rev3 {vis} G3"] = g3 >= 2, g3 >= 3
        f[f"Rev4 {vis} G2+"], f[f"Rev4 {vis} G3"] = g4 >= 2, g4 >= 3
    return f


def on_end(end, df, flags):
    """Carry flags computed at a date onto the end-of-horizon table (unpaid pairs = not flagged)."""
    idx = pd.MultiIndex.from_frame(end[KEY])
    out = {}
    for name, fl in flags.items():
        s = pd.Series(np.asarray(fl, bool), index=pd.MultiIndex.from_frame(df[KEY]))
        s = s[~s.index.duplicated()]
        out[name] = pd.Series(s.reindex(idx, fill_value=False).values, index=end.index)
    return out


def main():
    R = pickle.load(open("results3/rules.pkl", "rb"))
    rows = []
    for model in ("old", "alert", "freeze"):
        end = load(model, "end")
        for date in DATES:
            df = end if date == "end" else load(model, date)
            fl = on_end(end, df, flagset(df, R))
            if (model, date) == HEADLINE:
                E5.evaluate(end, fl).to_csv(f"{OUT}/site_main.csv", index=False)
                keyf = {k: fl[k] for k in ["B0 10k per exchange", "Rev2 frozen V3 G2+", "Rev3 V3 G2+", "Rev4 V3 G2+"]}
                E5.by_role(end, keyf).to_csv(f"{OUT}/site_by_role.csv", index=False)
                E5.by_pattern(end, keyf).to_csv(f"{OUT}/site_by_pattern.csv")
            for name in ["B0 10k per exchange", "Rev2 frozen V3 G2+", "Rev3 V3 G2+", "Rev4 V3 G2+", "Rev4 V3 G3"]:
                from detectors import score
                s = score(end, fl[name])
                rows.append(dict(blacklist=model, date=date, detector=name, precision=s["precision"], recall=s["recall"],
                                 fp_per_seed=s["fp_per_seed"]))
            print(model, date, flush=True)
    cur = pd.DataFrame(rows)
    cur.to_csv(f"{OUT}/site_curve.csv", index=False)
    print(pd.read_csv(f"{OUT}/site_main.csv")[["detector", "precision", "prec_lo", "prec_hi", "recall", "rec_lo", "rec_hi",
                                                   "value_recall", "fp_per_seed"]].round(3).to_string())
    print(cur[cur.blacklist == "alert"].round(3).to_string())


if __name__ == "__main__":
    main()
