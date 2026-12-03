"""Pilot experiments for the Fraudster +1 chapter.

Run:  python3 experiments.py            (all experiments, about 10 minutes)
Outputs go to results/ (CSV) and figures/ (PNG, PDF).
"""
from __future__ import annotations

import json
import os
import pickle
import sys
import time
from dataclasses import asdict

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from detectors import TierParams, b0, b1, b2, calibrate, grades, labels, score
from features import world_tables
from sim import Config, NEGATIVE_ROLES

OUT = "results"
os.makedirs(OUT, exist_ok=True)
TARGET_PRECISION = 0.90          # provisional; to be agreed with the supervisors
REGIMES = ("V1", "V2", "V3", "V4")

CAL_CFG = Config()                                            # typologies T1-T5
HELD_CFG = Config(typologies=("T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8"),
                  F_median=30_000, legit_rate_scale=1.5, legit_amount_scale=1.5,
                  p_framing=0.3, p_ramp=0.35, p_p2p=0.5, p_new_mule_account=0.5)
CAL_SEEDS = list(range(1000, 1020))
HELD_SEEDS = list(range(3000, 3020))   # held-out B; held-out A (2000-2019) was used once to diagnose revision 1


def cached(name, fn):
    path = os.path.join(OUT, f"{name}.pkl")
    if os.path.exists(path):
        return pickle.load(open(path, "rb"))
    obj = fn()
    pickle.dump(obj, open(path, "wb"))
    return obj


def boot_ci(df, flagged, n=500, seed=0):
    """95% intervals for precision and recall, resampling whole worlds."""
    rng = np.random.default_rng(seed)
    pos, neg = labels(df)
    w = df.world.values
    worlds = np.unique(w)
    tp = pd.Series((flagged & pos).values).groupby(w).sum()
    fp = pd.Series((flagged & neg).values).groupby(w).sum()
    npos = pd.Series(pos.values).groupby(w).sum()
    P, R = [], []
    for _ in range(n):
        smp = rng.choice(worlds, len(worlds))
        t, f, p = tp[smp].sum(), fp[smp].sum(), npos[smp].sum()
        P.append(t / (t + f) if t + f else np.nan)
        R.append(t / p)
    return np.nanpercentile(P, [2.5, 97.5]), np.nanpercentile(R, [2.5, 97.5])


FEATS = ["lX", "sigma_v", "kappa", "pi_1", "pi_24", "pi_168", "v", "lage", "ms2", "pidx", "conv", "fiat_share"]


def ml_frame(df, vis="V3"):
    return pd.DataFrame(dict(
        lX=np.log1p(df[f"X_{vis}"]), sigma_v=df[f"X_{vis}"] / df.out, kappa=df.kappa,
        pi_1=df.pi_1, pi_24=df.pi_24, pi_168=df.pi_168, v=df.v,
        lage=np.log1p(df.age_days.clip(lower=0)), ms2=(df.ms_count >= 2).astype(int),
        pidx=(df[f"nex_{vis}"] >= 2).astype(int), conv=df[f"conv_{vis}"], fiat_share=df.fiat_share))


def threshold_at_precision(y, s, target):
    order = np.argsort(-s)
    ys, ss = y[order], s[order]
    tp = np.cumsum(ys)
    prec = tp / np.arange(1, len(ys) + 1)
    ok = np.where(prec >= target)[0]
    if len(ok) == 0:
        return np.inf
    return ss[ok.max()]


def main(which=None):
    t0 = time.time()
    log = {}
    cal = cached("cal", lambda: world_tables(CAL_CFG, CAL_SEEDS))
    held = cached("heldB", lambda: world_tables(HELD_CFG, HELD_SEEDS))
    print(f"tables: cal {len(cal)} rows, held {len(held)} rows ({time.time()-t0:.0f}s)")

    # dust floor from imposed transfers seen in calibration
    x_min = float(5 * np.percentile(cal.X[cal.role == "DUST"], 99))
    x_min = float(np.round(x_min, -1))
    log["x_min"] = x_min
    base = TierParams(x_min=x_min)

    # ------------------------------------------------ calibration per regime
    params = {}
    for vis in REGIMES:
        p, s = calibrate(cal, vis, TARGET_PRECISION, base)
        params[vis] = p
        print(f"calibrated {vis}: {p}  cal recall={s['recall']:.3f} prec={s['precision']:.3f}")
    log["params"] = {v: asdict(p) for v, p in params.items()}

    # ------------------------------------------------ Exp 3 + 7 + 11: detectors on held-out worlds
    rows = []
    flags = {"B0 (10k, per exchange)": b0(held), "B1 (10k, PID shared)": b1(held), "B2 (any exposure)": b2(held)}
    for vis in REGIMES:
        g = grades(held, params[vis], vis)
        flags[f"P1 {vis} G2+"] = g >= 2
        flags[f"P1 {vis} G3"] = g >= 3
    # P2 / P3 on V3 features
    ycal = cal.role.isin(("SELF", "MULE", "FACILITATOR")).values.astype(int)
    keep_cal = cal.role != "ACCOMPLICE"
    Xc, Xh = ml_frame(cal), ml_frame(held)
    models = {
        "P2 scorecard (logistic)": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced")),
        "P3 gradient boosting": HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, random_state=0),
    }
    pr_auc = {}
    yheld = held.role.isin(("SELF", "MULE", "FACILITATOR")).values.astype(int)
    keep_h = (held.role != "ACCOMPLICE").values
    for name, m in models.items():
        m.fit(Xc[keep_cal.values], ycal[keep_cal.values])
        sc = m.predict_proba(Xc)[:, 1]
        thr = threshold_at_precision(ycal[keep_cal.values], sc[keep_cal.values], TARGET_PRECISION)
        sh = m.predict_proba(Xh)[:, 1]
        flags[name] = pd.Series(sh >= thr, index=held.index)
        pr_auc[name] = average_precision_score(yheld[keep_h], sh[keep_h])
        if name.startswith("P2"):
            coefs = dict(zip(FEATS, m[-1].coef_[0].round(3)))
            log["scorecard_coefficients"] = coefs
            print("scorecard coefficients:", coefs)
    for name, f in flags.items():
        s = score(held, f)
        (plo, phi), (rlo, rhi) = boot_ci(held, f)
        rows.append(dict(detector=name, **s, prec_lo=plo, prec_hi=phi, rec_lo=rlo, rec_hi=rhi,
                         pr_auc=pr_auc.get(name, np.nan)))
    res = pd.DataFrame(rows)
    res.to_csv(f"{OUT}/exp3_detectors_heldout.csv", index=False)
    print(res[["detector", "precision", "prec_lo", "prec_hi", "recall", "rec_lo", "rec_hi", "value_recall",
               "alerts_per_seed", "fp_per_seed", "accomplice_rate", "pr_auc"]].round(3).to_string())
    print(res[["detector"] + [c for c in res.columns if c.startswith("fpr_")]].round(3).to_string())

    # recall per typology (held-out)
    typ_rows = []
    for name in ["B0 (10k, per exchange)", "B1 (10k, PID shared)", "P1 V1 G2+", "P1 V3 G2+"]:
        pos, _ = labels(held)
        for typ, idx in held[pos].groupby("typology").groups.items():
            typ_rows.append(dict(detector=name, typology=typ, recall=float(flags[name][idx].mean()), n=len(idx)))
    typ = pd.DataFrame(typ_rows).pivot(index="typology", columns="detector", values="recall")
    typ.to_csv(f"{OUT}/exp3_recall_by_typology.csv")
    print(typ.round(3).to_string())

    # disclosure (Exp 7): identities revealed to other members per seed
    seeds_n = held.groupby(["world", "seed"]).ngroups
    disc = dict(
        paper_protocol_all_exposed_PIDs=held.groupby(["world", "seed"]).pid.nunique().sum() / seeds_n,
        threshold_reveal_PIDs_over_theta=held[b1(held)].groupby(["world", "seed"]).pid.nunique().sum() / seeds_n,
        proposed_G3_identities=held[grades(held, params["V3"], "V3") >= 3].groupby(["world", "seed"]).g_V3.nunique().sum() / seeds_n,
    )
    log["disclosure_per_seed"] = disc
    print("disclosure per seed:", {k: round(v, 2) for k, v in disc.items()})

    # ------------------------------------------------ Exp 4: ablation (V3), each variant recalibrated
    abl = []
    variants = {
        "full": {}, "no seed share": dict(use_sigma=False), "no concentration": dict(use_kappa=False),
        "no pass-through": dict(use_pi=False), "no victim signature": dict(use_v=False),
        "no convergence entry": dict(conv_entry=False),
        "no dominant-recipient route": dict(sigma_dom=1.01),
    }
    for name, kw in variants.items():
        b = TierParams(**{**asdict(base), **kw})
        keep = [k for k, on in [("sigma", kw.get("use_sigma", True)), ("kappa", kw.get("use_kappa", True)),
                                ("pi", kw.get("use_pi", True))] if not on]
        if "pi" in keep:
            keep.append("delta")
        if "sigma_dom" in kw:
            keep.append("sigma_dom")
        cal_res = calibrate(cal, "V3", TARGET_PRECISION, b, keep=keep)
        if cal_res is None:
            abl.append(dict(variant=name, precision=np.nan, recall=np.nan, value_recall=np.nan, note="no setting reaches the target"))
            continue
        p, _ = cal_res
        s = score(held, grades(held, p, "V3") >= 2)
        abl.append(dict(variant=name, precision=s["precision"], recall=s["recall"], value_recall=s["value_recall"],
                        fp_per_seed=s["fp_per_seed"], note=""))
    abl = pd.DataFrame(abl)
    abl.to_csv(f"{OUT}/exp4_ablation.csv", index=False)
    print(abl.round(3).to_string())

    # ------------------------------------------------ Exp 8: threshold sensitivity
    sens = []
    for th in [1000, 2500, 5000, 10000, 15000, 25000]:
        for nm, fn in [("B0", b0), ("B1", b1)]:
            s = score(held, fn(held, th))
            sens.append(dict(detector=nm, theta=th, precision=s["precision"], recall=s["recall"],
                             value_recall=s["value_recall"], fp_per_seed=s["fp_per_seed"]))
    sens = pd.DataFrame(sens)
    sens.to_csv(f"{OUT}/exp8_theta_sensitivity.csv", index=False)
    print(sens.round(3).to_string())
    # P1 stability: one grid step either way on each threshold
    from detectors import GRID
    p3 = params["V3"]
    stab = []
    for field in ("sigma", "kappa", "pi"):
        vals = GRID[field]
        i = vals.index(getattr(p3, field))
        for j in (i - 1, i + 1):
            if 0 <= j < len(vals):
                p = TierParams(**{**asdict(p3), field: vals[j]})
                s = score(held, grades(held, p, "V3") >= 2)
                stab.append(dict(field=field, value=vals[j], precision=s["precision"], recall=s["recall"]))
    stab = pd.DataFrame(stab)
    stab.to_csv(f"{OUT}/exp8_p1_stability.csv", index=False)
    print(stab.round(3).to_string())

    with open(f"{OUT}/log.json", "w") as fh:
        json.dump(log, fh, indent=2, default=float)
    pickle.dump(params, open(f"{OUT}/params.pkl", "wb"))
    print(f"done in {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
