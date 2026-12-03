"""Revision 3: fan-out route. Calibration on new calibration worlds, one test on fresh worlds E,
then robustness sweeps over the simulator settings that have no quantitative source.

Run:  python3 experiments5.py            (all stages; tables are cached in results3/*.pkl)
"""
from __future__ import annotations

import json
import os
import pickle
import sys
import time
from dataclasses import asdict
from multiprocessing import Pool

import numpy as np
import pandas as pd

import detectors2 as D2
import detectors3 as D3
import experiments3 as E3
from detectors import b0, b1, labels, score
from experiments import boot_ci
from features import candidate_table
from sim import generate_world

OUT = "results3"
os.makedirs(OUT, exist_ok=True)
TARGET = 0.90
REGIMES = ["V1", "V2", "V3", "V4"]

# Simulator: how one fraud's money is split between handlers has no quantitative source, so every
# calibration and test world draws, per fraud, the spread of amounts U(0, 0.8) and the payment window
# (mule window 1 h - 7 days, log-uniform). Pilot value was spread 0.2 and 24 h for every fraud.
CAL3_CFG = E3.CAL_CFG.with_(split_random=True)
TEST3_CFG = E3.TEST_CFG.with_(split_random=True)
CAL3_SEEDS = list(range(10000, 10020))
TESTE_SEEDS = list(range(9000, 9020))          # never used before this run
BASE = D3.Rule3(sigma_g1=0.01, g3_rep=False)
GRID = {**D2.GRID, "sigma": [0.01, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3]}   # same search as revision 2


def _one(args):
    cfg, sd, timeline = args
    w = generate_world(cfg, np.random.default_rng(sd))
    df = candidate_table(w, world_id=sd, keep_timeline=timeline)
    sp = pd.DataFrame([dict(world=sd, seed=s, split_spread=v.get("split_spread", cfg.split_spread),
                            send_window_scale=v.get("send_window_scale", cfg.send_window_scale), typ=v["typology"])
                       for s, v in w.seeds.items()])
    return df, sp


def tables(cfg, seeds):
    with Pool(2) as pool:
        res = pool.map(_one, [(cfg, s, False) for s in seeds])
    df = pd.concat([r[0] for r in res], ignore_index=True)
    sp = pd.concat([r[1] for r in res], ignore_index=True)
    return D2.add_ms_columns(df), sp


def cached(name, fn):
    path = os.path.join(OUT, f"{name}.pkl")
    if os.path.exists(path):
        return pickle.load(open(path, "rb"))
    obj = fn()
    pickle.dump(obj, open(path, "wb"))
    return obj


def evaluate(df, flags):
    rows = []
    for name, f in flags.items():
        s = score(df, f)
        (plo, phi), (rlo, rhi) = boot_ci(df, f)
        rows.append(dict(detector=name, **s, prec_lo=plo, prec_hi=phi, rec_lo=rlo, rec_hi=rhi))
    return pd.DataFrame(rows)


def by_role(df, flags):
    groups = {"own account (SELF)": df.role == "SELF",
              "own account, without T9": (df.role == "SELF") & (df.typology != "T9"),
              "mule": df.role == "MULE",
              "mule, without T7": (df.role == "MULE") & (df.typology != "T7"),
              "facilitator": df.role == "FACILITATOR",
              "all involved": df.role.isin(["SELF", "MULE", "FACILITATOR"]),
              "paid accomplice (secondary)": df.role == "ACCOMPLICE"}
    rows = []
    for g, m in groups.items():
        r = dict(group=g, n=int(m.sum()))
        for name, f in flags.items():
            r[name] = float(f[m].mean()) if m.any() else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def by_pattern(df, flags):
    pos, _ = labels(df)
    out = {}
    for name, f in flags.items():
        out[name] = df[pos].groupby("typology").apply(lambda d: float(f[d.index].mean()))
    return pd.DataFrame(out)


def main():
    t0 = time.time()
    log = {}
    cal, cal_sp = cached("cal3", lambda: tables(CAL3_CFG, CAL3_SEEDS))
    print(f"calibration worlds: {len(cal)} rows ({time.time()-t0:.0f}s)", flush=True)

    # ---------------------------------------------- 1. calibration (calibration worlds only)
    rules3, rules2r = {}, {}
    for vis in REGIMES:
        p, s = D3.calibrate(cal, vis, TARGET, BASE, grid=GRID)
        p, info = D3.choose_ms_floor(cal, p, vis)
        rules3[vis] = p
        log.setdefault("ms_floor_rev3", {})[vis] = info
        print(f"rev3 {vis}: {p} | cal precision {s['precision']:.3f} recall {s['recall']:.3f} ({time.time()-t0:.0f}s)", flush=True)
        r2 = D2.calibrate(cal, vis, TARGET, D2.Rule(sigma_g1=0.01, g3_rep=False), grid=GRID)
        q, _ = D2.choose_ms_floor(cal, r2[0], vis)
        rules2r[vis] = q
        print(f"rev2 recalibrated {vis}: cal precision {r2[1]['precision']:.3f} recall {r2[1]['recall']:.3f}", flush=True)
    rules2 = pickle.load(open("results2/D/rules.pkl", "rb"))      # frozen revision 2 (from calibration worlds D)
    log["rules_rev3"] = {v: asdict(p) for v, p in rules3.items()}
    log["rules_rev2_recalibrated"] = {v: asdict(p) for v, p in rules2r.items()}
    json.dump(asdict(rules3["V3"]), open(f"{OUT}/rule3.json", "w"), indent=2)
    pickle.dump(dict(rev3=rules3, rev2_recal=rules2r, rev2=rules2), open(f"{OUT}/rules.pkl", "wb"))

    # ---------------------------------------------- 2. one test on fresh worlds E
    test, test_sp = cached("testE", lambda: tables(TEST3_CFG, TESTE_SEEDS))
    print(f"test worlds E: {len(test)} rows ({time.time()-t0:.0f}s)", flush=True)

    def flagset(df):
        f = {"B0 10k per exchange": b0(df), "B1 10k identity shared": b1(df)}
        for vis in REGIMES:
            g2 = D2.grades(df, rules2[vis], vis)
            g3 = D3.grades(df, rules3[vis], vis)
            f[f"Rev2 frozen {vis} G2+"] = g2 >= 2
            f[f"Rev2 frozen {vis} G3"] = g2 >= 3
            f[f"Rev3 {vis} G2+"] = g3 >= 2
            f[f"Rev3 {vis} G3"] = g3 >= 3
        f["Rev2 recalibrated V3 G2+"] = D2.grades(df, rules2r["V3"], "V3") >= 2
        return f

    flags = flagset(test)
    res = evaluate(test, flags)
    res.to_csv(f"{OUT}/main_results_E.csv", index=False)
    print(res[["detector", "precision", "prec_lo", "prec_hi", "recall", "rec_lo", "rec_hi", "value_recall",
               "fp_per_seed"]].round(3).to_string(), flush=True)
    keyf = {k: flags[k] for k in ["B0 10k per exchange", "Rev2 frozen V3 G2+", "Rev3 V1 G2+", "Rev3 V3 G2+", "Rev3 V3 G3"]}
    br = by_role(test, keyf); br.to_csv(f"{OUT}/recall_by_role_E.csv", index=False)
    print(br.round(3).to_string(), flush=True)
    bp = by_pattern(test, keyf); bp.to_csv(f"{OUT}/recall_by_pattern_E.csv")
    print(bp.round(3).to_string(), flush=True)
    neg = [c for c in res.columns if c.startswith("fpr_")]
    print(res[["detector"] + neg].round(3).to_string(), flush=True)
    # fan-out route alone: which accounts it adds, and how they split
    fan = D3.parts(test, rules3["V3"], "V3")[3].get("fan_route", np.zeros(len(test), bool))
    g2old = (D2.grades(test, rules2["V3"], "V3") >= 2).values
    added = fan & ~g2old
    log["fan_route_E"] = dict(added=int(added.sum()), added_by_role=test[added].role.value_counts().to_dict())
    print("fan-out route adds:", log["fan_route_E"], flush=True)

    # ---------------------------------------------- 3. robustness: the pilot split for every fraud
    test0, _ = cached("testE0", lambda: tables(E3.TEST_CFG, TESTE_SEEDS))
    r0 = evaluate(test0, {k: v for k, v in flagset(test0).items() if k.startswith(("B0", "Rev2 frozen V3", "Rev3 V3", "Rev3 V1"))})
    r0.to_csv(f"{OUT}/results_E0_pilot_split.csv", index=False)
    print("E0 (pilot split for every fraud):\n", r0[["detector", "precision", "recall", "value_recall"]].round(3).to_string(), flush=True)

    # ---------------------------------------------- 4. robustness: fixed split settings, and number of mules
    rows = []
    settings = [(s, w) for s in (0.0, 0.2, 0.5, 0.8) for w in (1 / 24, 1.0, 3.0, 7.0)]
    for i, (spread, wsc) in enumerate(settings):
        cfg = E3.TEST_CFG.with_(split_spread=spread, send_window_scale=wsc)
        seeds = list(range(20000 + 100 * i, 20000 + 100 * i + 10))
        df, _ = cached(f"sweep_s{spread}_w{wsc:.3f}", lambda: tables(cfg, seeds))
        for name, f in [("Rev2 frozen V3 G2+", D2.grades(df, rules2["V3"], "V3") >= 2),
                        ("Rev3 V3 G2+", D3.grades(df, rules3["V3"], "V3") >= 2),
                        ("Rev3 V1 G2+", D3.grades(df, rules3["V1"], "V1") >= 2)]:
            s = score(df, f)
            rows.append(dict(setting="split", spread=spread, mule_window_h=24 * wsc, detector=name,
                             precision=s["precision"], recall=s["recall"], fp_per_seed=s["fp_per_seed"]))
        print(f"  sweep spread {spread} window {24*wsc:.0f} h done ({time.time()-t0:.0f}s)", flush=True)
    for j, k in enumerate((2, 3, 5, 10)):
        cfg = TEST3_CFG.with_(k_fixed=k)
        seeds = list(range(30000 + 100 * j, 30000 + 100 * j + 10))
        df, _ = cached(f"sweep_k{k}", lambda: tables(cfg, seeds))
        for name, f in [("Rev2 frozen V3 G2+", D2.grades(df, rules2["V3"], "V3") >= 2),
                        ("Rev3 V3 G2+", D3.grades(df, rules3["V3"], "V3") >= 2),
                        ("Rev3 V1 G2+", D3.grades(df, rules3["V1"], "V1") >= 2)]:
            s = score(df, f)
            rows.append(dict(setting="handlers per fraud", k=k, detector=name,
                             precision=s["precision"], recall=s["recall"], fp_per_seed=s["fp_per_seed"]))
        print(f"  sweep k={k} done ({time.time()-t0:.0f}s)", flush=True)
    sw = pd.DataFrame(rows); sw.to_csv(f"{OUT}/sweeps.csv", index=False)
    print(sw.round(3).to_string(), flush=True)
    log["minutes"] = round((time.time() - t0) / 60, 1)
    json.dump(log, open(f"{OUT}/log.json", "w"), indent=2, default=str)


if __name__ == "__main__":
    main()
