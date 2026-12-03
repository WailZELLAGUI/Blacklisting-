"""Experiments 6 (splitting), 10 (robustness) and 11b (framing budget).

Uses the thresholds frozen by experiments.py (results/params.pkl).
"""
from __future__ import annotations

import pickle
import sys
import time

import numpy as np
import pandas as pd

from detectors import b0, b1, grades, labels, score
from experiments import HELD_CFG, OUT
from features import world_tables
from sim import Config

params = pickle.load(open(f"{OUT}/params.pkl", "rb"))


def detect(df):
    return {
        "B0": b0(df), "B1": b1(df),
        "P1 V1": grades(df, params["V1"], "V1") >= 2,
        "P1 V3": grades(df, params["V3"], "V3") >= 2,
        "P1 V1 G3": grades(df, params["V1"], "V1") >= 3,
        "P1 V3 G3": grades(df, params["V3"], "V3") >= 3,
    }


def exp6():
    rows = []
    base = Config(n_seeds=25)
    for typ in ("T2", "T3", "T4", "T5"):
        for F in (5_000, 20_000, 100_000):
            for k in (1, 2, 5, 10, 20):
                cfg = base.with_(typologies=(typ,), F_fixed=float(F), k_fixed=k)
                seeds = [hash((typ, F, k, i)) % 2**31 for i in range(3)]
                df = world_tables(cfg, seeds)
                pos, _ = labels(df)
                for name, f in detect(df).items():
                    rows.append(dict(typology=typ, F=F, k=k, detector=name,
                                     recall=float(f[pos].mean()),
                                     value_recall=float(df.X[f & pos].sum() / df.X[pos].sum()),
                                     precision=score(df, f)["precision"]))
        print("exp6", typ, "done", flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(f"{OUT}/exp6_splitting.csv", index=False)
    return out


def exp10():
    rows = []
    for p_doc in (0.0, 0.2, 0.5):
        cfg = HELD_CFG.with_(p_doc=p_doc, typologies=("T3",), n_seeds=30)
        df = world_tables(cfg, [4000 + i for i in range(4)])
        pos, _ = labels(df)
        for name, f in detect(df).items():
            rows.append(dict(factor="p_doc", value=p_doc, detector=name, recall=float(f[pos].mean()),
                             precision=score(df, f)["precision"]))
    for pm in (0.0, 0.3, 0.6):
        cfg = HELD_CFG.with_(p_cluster_miss=pm, typologies=("T6",), n_seeds=30)
        df = world_tables(cfg, [5000 + i for i in range(4)])
        pos, _ = labels(df)
        for name, f in detect(df).items():
            rows.append(dict(factor="p_cluster_miss", value=pm, detector=name, recall=float(f[pos].mean()),
                             precision=score(df, f)["precision"]))
    for scale in (1.0, 2.0, 4.0):           # busier legitimate customers dilute concentration
        cfg = HELD_CFG.with_(legit_rate_scale=1.5 * scale, n_seeds=30)
        df = world_tables(cfg, [6000 + i for i in range(4)])
        pos, _ = labels(df)
        for name, f in detect(df).items():
            s = score(df, f)
            rows.append(dict(factor="legit_activity_x", value=scale, detector=name, recall=s["recall"],
                             precision=s["precision"]))
    out = pd.DataFrame(rows)
    out.to_csv(f"{OUT}/exp10_robustness.csv", index=False)
    return out


def exp11b():
    rows = []
    for share in (0.02, 0.05, 0.15, 0.30):
        cfg = HELD_CFG.with_(p_framing=1.0, framing_share=(share, share), n_seeds=30)
        df = world_tables(cfg, [7000 + i for i in range(4)])
        m = df.role == "FRAMED"
        for name, f in detect(df).items():
            rows.append(dict(framing_share=share, detector=name, framed_flag_rate=float(f[m].mean()),
                             n_framed=int(m.sum())))
    out = pd.DataFrame(rows)
    out.to_csv(f"{OUT}/exp11b_framing.csv", index=False)
    return out


if __name__ == "__main__":
    t0 = time.time()
    which = sys.argv[1:] or ["6", "10", "11b"]
    if "6" in which:
        r = exp6()
        print(r[r.F == 20_000].pivot_table(index=["typology", "k"], columns="detector", values="recall").round(3).to_string())
    if "10" in which:
        r = exp10()
        print(r.pivot_table(index=["factor", "value"], columns="detector", values="recall").round(3).to_string())
        print(r.pivot_table(index=["factor", "value"], columns="detector", values="precision").round(3).to_string())
    if "11b" in which:
        r = exp11b()
        print(r.pivot_table(index="framing_share", columns="detector", values="framed_flag_rate").round(3).to_string())
    print(f"done in {time.time()-t0:.0f}s")
