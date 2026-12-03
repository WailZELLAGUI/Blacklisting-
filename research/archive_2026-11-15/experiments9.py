"""Blacklisting speed (13 Nov 2026): the frozen rule under measured blacklist timing.

Three timing models (sim.Config.blacklist_model), same worlds otherwise (test worlds E, measured settings):
  old    : hand-set timing used until now (tau 2-20 days after the first money, payouts in one burst)
  alert  : ScamSniffer, early-warning list (realdata/timing): tau median 6 days after the first money,
           payouts spread over weeks, most of them after tau
  freeze : Tether USDT blacklist, late freeze: tau median 20 days after the first money, payouts done before tau
Horizon 365 days (measured delays and lags reach several months). Each fraud is graded at tau + 1/7/30/90 days
with the data available then (evaltime.py), and at the end of the horizon.
Rule: revision 4 = revision 2 values without the whole-fraud branch, frozen (not re-searched).
found = accounts flagged / ALL accounts that will ever get the fraud's money (end of horizon), so it can rise
with time; precision = share of flagged accounts at that date that are real handlers.
Outputs: results6/.
"""
from __future__ import annotations

import os
import pickle
import time
from dataclasses import replace

import pandas as pd

import detectors2 as D2
import experiments5 as E5
import experiments7 as E7
from detectors import b0, labels
from evaltime import tables_at
from sim import DAY

OUT = "results6"
os.makedirs(OUT, exist_ok=True)
H = 365.0
MODELS = ("old", "alert", "freeze")
OFFSETS = {"tau + 1 d": 1, "tau + 7 d": 7, "tau + 30 d": 30, "tau + 90 d": 90, "end (365 d)": None}


def cached(name, fn):
    path = f"{OUT}/{name}.pkl"
    if os.path.exists(path):
        return pickle.load(open(path, "rb"))
    r = fn()
    pickle.dump(r, open(path, "wb"))
    return r


def table(model, off):
    cfg = E7.TEST3_CFG.with_(blacklist_model=model, horizon_days=H)
    if off is None:
        return cached(f"test_{model}_end", lambda: E5.tables(cfg, E5.TESTE_SEEDS)[0])
    return cached(f"test_{model}_tau{off}", lambda: tables_at(cfg, E5.TESTE_SEEDS, off * DAY, procs=4))


def score_vs_all(df, flagged, n_all):
    pos, neg = labels(df)
    tp, fp = int((flagged & pos).sum()), int((flagged & neg).sum())
    return dict(precision=tp / (tp + fp) if tp + fp else float("nan"), found=tp / n_all,
                false_alerts_per_fraud=fp / df.groupby(["world", "seed"]).ngroups)


def main():
    t0 = time.time()
    rev4 = replace(pickle.load(open("results3/rules.pkl", "rb"))["rev2"]["V3"], whole_fraud=False)
    rows = []
    for model in MODELS:
        end = table(model, None)
        n_all = int(labels(end)[0].sum())
        for label, off in OFFSETS.items():
            df = table(model, off)
            vis = int(labels(df)[0].sum())
            base = dict(blacklist=model, date=label, involved=n_all, visible=round(vis / n_all, 3))
            rows.append(dict(base, rule="10k rule", grade="flag", **score_vs_all(df, b0(df), n_all)))
            g = D2.grades(df, rev4, "V3")
            for k in (1, 2, 3):
                rows.append(dict(base, rule="rev4 (frozen)", grade=f"G{k}+", **score_vs_all(df, g >= k, n_all)))
            print(f"{model} {label}: {time.time() - t0:.0f}s", flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(f"{OUT}/results_by_blacklist_speed.csv", index=False)
    print(res.round(3).to_string())


if __name__ == "__main__":
    main()
