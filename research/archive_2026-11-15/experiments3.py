"""Second test of the Fraudster +1 grades, with realistic parameters.

What changed since the pilot is listed in README.md (section "Second test").
Run:  python3 experiments3.py          (about 20 minutes on 2 cores)
Outputs: results2/*.csv, results2/rule.json, results2/log.json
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
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import detectors as D1
import detectors2 as D2
from detectors import b0, b1, labels, score
from experiments import boot_ci, threshold_at_precision
from features import candidate_table
from sim import Config, generate_world

STAGE = sys.argv[1] if (__name__ == "__main__" and len(sys.argv) > 1) else "D"
ROOT = "results2"
OUT = os.path.join(ROOT, STAGE)
os.makedirs(OUT, exist_ok=True)
TARGET = 0.90
REGIMES = ("V1", "V2", "V3", "V4")
POS = ("SELF", "MULE", "FACILITATOR")

# realistic behaviour, shared by calibration and test worlds (sources in README.md)
REAL = dict(
    horizon_days=180.0,
    mule_exit_model="rusi",        # RUSI/Lloyds mule speed
    self_exit_model="blte",        # holding times of 129 real scam addresses
    p_self_busy=0.5,               # no source; swept 0 / 0.5 / 1
    p_new_mule_account=0.25,       # RUSI: most mule accounts older than one year; swept
    refund_model="blte", p_inducement=0.17,   # real refund rate and sizes
    cex_share=0.30,                # Global Ledger 15% .. Chainalysis >50%; swept
    p_collector=0.67,              # real data: 67% send >= 90% to one address
)
CAL_CFG = Config(**REAL)                                         # patterns T1-T5
TEST_CFG = Config(**REAL, typologies=("T1", "T2", "T3", "T4", "T5", "T7", "T8", "T9"),
                  F_median=30_000, legit_rate_scale=1.5, legit_amount_scale=1.5,
                  p_framing=0.3, p_ramp=0.35, p_p2p=0.5,
                  p_salary=0.3, p_bait=0.2, p_landlord=0.2, p_plus2=0.5)
CAL_SEEDS = list(range(4000, 4020))
TEST_SEEDS = list(range(5000, 5020))      # test worlds C: first realistic test
GRID = D2.GRID
BASE = D2.Rule()
if STAGE == "D":
    # Revision 2, declared after reading the results on worlds C (see README):
    #  - G1 keeps a fixed 1% seed-share floor; the search sets a separate, higher share for G2
    #  - repetition is dropped as a G3 clue (9.5% precision on worlds C: landlords, paid helpers)
    #  - the second-seed floor is chosen on calibration worlds (1% let shops through)
    #  - calibration worlds also contain landlords, a known innocent behaviour
    CAL_CFG = CAL_CFG.with_(p_landlord=0.2)
    CAL_SEEDS = list(range(7000, 7020))
    TEST_SEEDS = list(range(8000, 8020))  # test worlds D: never used for tuning
    BASE = D2.Rule(sigma_g1=0.01, g3_rep=False)
    GRID = {**D2.GRID, "sigma": [0.01, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3]}


# ------------------------------------------------------------------ world tables
def _one(args):
    cfg, sd, timeline = args
    w = generate_world(cfg, np.random.default_rng(sd))
    df = candidate_table(w, world_id=sd, keep_timeline=timeline)
    p2 = pd.DataFrame(w.plus2)
    if len(p2):
        p2["world"] = sd
    return df, p2


def tables(cfg, seeds, timeline=False):
    with Pool(2) as pool:
        res = pool.map(_one, [(cfg, s, timeline) for s in seeds])
    df = pd.concat([r[0] for r in res], ignore_index=True)
    p2 = [r[1] for r in res if len(r[1])]
    return df, (pd.concat(p2, ignore_index=True) if p2 else pd.DataFrame())


def cached(name, fn):
    path = os.path.join(ROOT, f"{name}.pkl")
    if os.path.exists(path):
        return pickle.load(open(path, "rb"))
    obj = fn()
    pickle.dump(obj, open(path, "wb"))
    return obj


# ------------------------------------------------------------------ metrics
def outcome(df, rule, vis="V3"):
    """Main scores plus 'unmasking the fraudster' and 'finding helpers'."""
    g = D2.grades(df, rule, vis)
    s2 = score(df, g >= 2)
    s3 = score(df, g >= 3)
    own = df.role == "SELF"
    seeds_own = df[own].groupby(["world", "seed"]).ngroups
    unm2 = df[own & (g >= 2)].groupby(["world", "seed"]).ngroups / max(seeds_own, 1)
    unm3 = df[own & (g >= 3)].groupby(["world", "seed"]).ngroups / max(seeds_own, 1)
    helpers = df.role.isin(("MULE", "FACILITATOR"))
    acc = df.role == "ACCOMPLICE"
    return dict(precision=s2["precision"], recall=s2["recall"], value_recall=s2["value_recall"],
                fp_per_seed=s2["fp_per_seed"], g3_precision=s3["precision"], g3_recall=s3["recall"],
                unmask_g2=unm2, unmask_g3=unm3,
                helpers_g2=float((g[helpers] >= 2).mean()) if helpers.any() else np.nan,
                paid_acc_g1=float((g[acc] >= 1).mean()) if acc.any() else np.nan,
                paid_acc_g2=float((g[acc] >= 2).mean()) if acc.any() else np.nan,
                **{k: v for k, v in s2.items() if k.startswith("fpr_")})


def plus2_eval(df, p2, rule, message, vis="V3"):
    """Second step: payments from accounts at G2 or G3 to other customers."""
    if p2.empty:
        return {}
    g = D2.grades(df, rule, vis)
    key = df.assign(g=g.values)[["world", "seed", "aid", "g", "X"]]
    m = p2.merge(key, left_on=["world", "seed", "src"], right_on=["world", "seed", "aid"], how="left")
    m["src_flagged"] = m.g.fillna(0) >= 2
    m["visible"] = m.same_ex | message
    m["flag"] = m.src_flagged & m.visible & (m.amount >= 100) & (m.amount / m.X.fillna(np.inf) >= 0.01)
    out = {}
    for role in ("ACC2", "SPEND2"):
        r = m[m.role == role]
        out[f"{role}_found"] = float(r.flag.mean()) if len(r) else np.nan
        out[f"{role}_reachable"] = float(r.src_flagged.mean()) if len(r) else np.nan
    return out


def pattern_recall(df, flags):
    pos, _ = labels(df)
    rows = []
    for name, f in flags.items():
        for typ, idx in df[pos].groupby("typology").groups.items():
            rows.append(dict(detector=name, typology=typ, recall=float(f[idx].mean()), n=len(idx)))
    return pd.DataFrame(rows).pivot(index="typology", columns="detector", values="recall")


ML_FEATS = ["lX", "sigma", "kappa2", "pi_1", "pi_24", "pi_168", "pi_720", "v", "lage", "ms1", "pidx", "conv",
            "fiat_share", "n_months"]


def ml_frame(df, vis="V3"):
    return pd.DataFrame(dict(
        lX=np.log1p(df[f"X_{vis}"]), sigma=df[f"X_{vis}"] / df.out2, kappa2=df.kappa2,
        pi_1=df.pi_1, pi_24=df.pi_24, pi_168=df.pi_168, pi_720=df.pi_720, v=df.v,
        lage=np.log1p(df.age_days.clip(lower=0)), ms1=(df.ms_count1 >= 2).astype(int),
        pidx=(df[f"nex_{vis}"] >= 2).astype(int), conv=df[f"conv_{vis}"], fiat_share=df.fiat_share,
        n_months=df.n_months))


# ------------------------------------------------------------------ main
def main():
    t0 = time.time()
    log = {}
    cal, _ = cached("cal" if STAGE == "C" else f"cal{STAGE}", lambda: tables(CAL_CFG, CAL_SEEDS))
    test, p2_test = cached(f"test{STAGE}", lambda: tables(TEST_CFG, TEST_SEEDS, timeline=True))
    cal, test = D2.add_ms_columns(cal), D2.add_ms_columns(test)
    print(f"tables: cal {len(cal)} rows, test {len(test)} rows ({time.time()-t0:.0f}s)", flush=True)

    # ---------------------------------------------- 1. calibration
    rules = {}
    for vis in REGIMES:
        r = D2.calibrate(cal, vis, TARGET, BASE, grid=GRID)
        p, s = r
        if STAGE == "C":
            p = D2.calibrate_g3(cal, p, vis)
        else:
            p, info = D2.choose_ms_floor(cal, p, vis)
            log.setdefault("ms_floor_choice", {})[vis] = info
        rules[vis] = p
        print(f"calibrated {vis}: {p} | cal precision {s['precision']:.3f} recall {s['recall']:.3f}", flush=True)
    rule = rules["V3"]
    alt_targets = {}
    for tgt in (0.80, 0.95):
        r = D2.calibrate(cal, "V3", tgt, BASE, grid=GRID)
        if r is None:
            alt_targets[tgt] = None
        elif STAGE == "C":
            alt_targets[tgt] = D2.calibrate_g3(cal, r[0], "V3")
        else:
            alt_targets[tgt] = D2.Rule(**{**asdict(r[0]), "ms_floor": rule.ms_floor})
    log["rules"] = {v: asdict(p) for v, p in rules.items()}
    log["rules_other_targets"] = {str(k): (asdict(v) if v else None) for k, v in alt_targets.items()}
    json.dump(asdict(rule), open(f"{OUT}/rule.json", "w"), indent=2)

    # ---------------------------------------------- 2. main test (worlds C)
    pilot_params = pickle.load(open("results/params.pkl", "rb"))
    flags = {"B0 10k per exchange": b0(test), "B1 10k identity shared": b1(test),
             "Pilot rule (old numbers) G2+": D1.grades(test, pilot_params["V3"], "V3") >= 2}
    for vis in REGIMES:
        g = D2.grades(test, rules[vis], vis)
        flags[f"Grades {vis} G2+"] = g >= 2
        flags[f"Grades {vis} G3"] = g >= 3
    for tgt, p in alt_targets.items():
        if p is not None:
            flags[f"Grades V3 G2+ target {int(tgt*100)}%"] = D2.grades(test, p, "V3") >= 2
    # learned comparisons
    y = lambda d: d.role.isin(POS).values.astype(int)
    kc, kt = (cal.role != "ACCOMPLICE").values, (test.role != "ACCOMPLICE").values
    Xc, Xt = ml_frame(cal), ml_frame(test)
    models = {"Learned scorecard": make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, class_weight="balanced")),
              "Gradient boosting": HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, random_state=0)}
    for name, m in models.items():
        m.fit(Xc[kc], y(cal)[kc])
        thr = threshold_at_precision(y(cal)[kc], m.predict_proba(Xc[kc])[:, 1], TARGET)
        flags[name] = pd.Series(m.predict_proba(Xt)[:, 1] >= thr, index=test.index)
    rows = []
    for name, f in flags.items():
        s = score(test, f)
        (plo, phi), (rlo, rhi) = boot_ci(test, f)
        rows.append(dict(detector=name, **s, prec_lo=plo, prec_hi=phi, rec_lo=rlo, rec_hi=rhi))
    res = pd.DataFrame(rows)
    res.to_csv(f"{OUT}/main_results.csv", index=False)
    print(res[["detector", "precision", "prec_lo", "prec_hi", "recall", "rec_lo", "rec_hi", "value_recall",
               "fp_per_seed", "accomplice_rate"]].round(3).to_string(), flush=True)
    print(res[["detector"] + [c for c in res.columns if c.startswith("fpr_")]].round(3).to_string(), flush=True)

    pat = pattern_recall(test, {k: flags[k] for k in ["B0 10k per exchange", "B1 10k identity shared",
                                                      "Grades V1 G2+", "Grades V3 G2+", "Grades V3 G3"]})
    pat.to_csv(f"{OUT}/recall_by_pattern.csv")
    print(pat.round(3).to_string(), flush=True)

    # grade funnel and G3 channels
    g = D2.grades(test, rule, "V3")
    pos, neg = labels(test)
    n_seeds = test.groupby(["world", "seed"]).ngroups
    total_pos = pos.sum()
    fun = []
    for lvl, mask in [("G0", test.X > 0), ("G1", g >= 1), ("G2", g >= 2), ("G3", g == 3)]:
        m = mask & (pos | neg)
        fun.append(dict(grade=lvl, per_seed=m.sum() / n_seeds, involved=float(pos[m].mean()),
                        involved_per_seed=(m & pos).sum() / n_seeds))
    pd.DataFrame(fun).to_csv(f"{OUT}/funnel.csv", index=False)
    ch = D2.g3_channels(test, rule, "V3")
    if STAGE != "C":   # report what repetition would have added, without using it
        ch["repetition (not used)"] = (g >= 2).values & (test.n_months.values >= 2)
    chrows = []
    for k, v in ch.items():
        only = v & ~np.logical_or.reduce([w for kk, w in ch.items() if kk != k and "not used" not in kk])
        chrows.append(dict(channel=k, n=int(v.sum()), precision=float(pos[v].mean()) if v.sum() else np.nan,
                           n_only=int(only.sum())))
    pd.DataFrame(chrows).to_csv(f"{OUT}/g3_channels.csv", index=False)
    print(pd.DataFrame(fun).round(3).to_string(), "\n", pd.DataFrame(chrows).round(3).to_string(), flush=True)

    # unmasking vs helpers, and the second step
    oc = {vis: outcome(test, rules[vis], vis) for vis in REGIMES}
    oc_tab = pd.DataFrame(oc).T
    oc_tab.to_csv(f"{OUT}/unmasking_vs_helpers.csv")
    p2rows = [dict(message=msg, **plus2_eval(test, p2_test, rule, msg)) for msg in (False, True)]
    pd.DataFrame(p2rows).to_csv(f"{OUT}/plus2_test_worlds.csv", index=False)
    print(oc_tab[["unmask_g2", "unmask_g3", "helpers_g2", "paid_acc_g1", "paid_acc_g2"]].round(3).to_string())
    print(pd.DataFrame(p2rows).round(3).to_string(), flush=True)

    # disclosure per seed
    seeds_n = test.groupby(["world", "seed"]).ngroups
    log["disclosure_per_seed"] = dict(
        all_exposed_identities=test.groupby(["world", "seed"]).pid.nunique().sum() / seeds_n,
        threshold_reveal=test[b1(test)].groupby(["world", "seed"]).pid.nunique().sum() / seeds_n,
        g3_identities=test[g >= 3].groupby(["world", "seed"]).g_V3.nunique().sum() / seeds_n)

    # strength of each characteristic alone (accounts above EUR 100)
    from sklearn.metrics import average_precision_score as ap
    m = (pos | neg) & (test.X >= 100)
    d, yy = test[m], pos[m].astype(int)
    feats = {"seed share": d.X_V3 / d.out2, "concentration (fixed period)": d.kappa2, "concentration (pilot)": d.kappa,
             "amount": d.X, "pass-through 7 days": d.pi_168, "pass-through 30 days": d.pi_720,
             "not a victim": 1 - d.v, "new account": -d.age_days, "common destination": d.conv_V3,
             "same person other exchange": (d.nex_V3 >= 2).astype(int), "second seed": (d.ms_count1 >= 2).astype(int),
             "repetition (months)": d.n_months, "share cashed out to bank": d.fiat_share}
    strength = pd.DataFrame([dict(characteristic=k, pr_auc=ap(yy, v.fillna(0))) for k, v in feats.items()])
    strength["chance"] = yy.mean()
    strength.to_csv(f"{OUT}/strength_alone.csv", index=False)
    print(strength.round(3).to_string(), flush=True)

    # ---------------------------------------------- 3. ablations (each recalibrated on calibration worlds)
    variants = {
        "full rule": ({}, []),
        "no seed share": (dict(use_sigma=False), ["sigma"]),
        "no concentration": (dict(use_kappa=False), ["kappa", "mode"]),
        "pilot concentration (period mismatch)": ("pilot_kappa", []),
        "no pass-through": (dict(use_pi=False), ["pi", "delta", "mode"]),
        "no victim signature": (dict(use_v=False), []),
        "no dominant route": (dict(use_dom=False), ["sigma_dom"]),
        "no common destination at G1": (dict(conv_entry=False), []),
        "no amount route": (dict(amount_route=False), ["amount_route"]),
        "amount route forced on": (dict(amount_route=True), ["amount_route"]),
        "repetition also opens G2": (dict(rep_route=True), []),
    }
    abl = []
    for name, (kw, keep) in variants.items():
        c, t = cal, test
        if kw == "pilot_kappa":
            c, t = cal.assign(kappa2=cal.kappa), test.assign(kappa2=test.kappa)
            kw = {}
        base = D2.Rule(**{**asdict(BASE), **kw})
        r = D2.calibrate(c, "V3", TARGET, base, grid=GRID, keep=keep)
        if r is None:
            abl.append(dict(variant=name, note="no setting reaches 90% precision"))
            continue
        p = D2.Rule(**{**asdict(r[0]), "rep_months": rule.rep_months, "ms_floor": rule.ms_floor})
        s = score(t, D2.grades(t, p, "V3") >= 2)
        abl.append(dict(variant=name, precision=s["precision"], recall=s["recall"], value_recall=s["value_recall"],
                        fp_per_seed=s["fp_per_seed"], fpr_BAIT=s.get("fpr_BAIT"), fpr_LANDLORD=s.get("fpr_LANDLORD"),
                        chosen=json.dumps({k: v for k, v in asdict(p).items() if k in D2.GRID})))
    abl = pd.DataFrame(abl)
    abl.to_csv(f"{OUT}/ablation.csv", index=False)
    print(abl.drop(columns=["chosen"]).round(3).to_string(), flush=True)

    # one grid step either way on each chosen threshold
    stab = []
    for field in ("sigma", "kappa", "pi", "delta", "sigma_dom"):
        vals = GRID[field]
        i = vals.index(getattr(rule, field))
        for j in (i - 1, i + 1):
            if 0 <= j < len(vals):
                p = D2.Rule(**{**asdict(rule), field: vals[j]})
                s = score(test, D2.grades(test, p, "V3") >= 2)
                stab.append(dict(field=field, value=vals[j], precision=s["precision"], recall=s["recall"]))
    pd.DataFrame(stab).to_csv(f"{OUT}/stability.csv", index=False)
    print(pd.DataFrame(stab).round(3).to_string(), flush=True)

    # threshold sweep of the 10k rule
    sens = []
    for th in [1000, 2500, 5000, 10000, 15000, 25000]:
        s = score(test, b0(test, th))
        sens.append(dict(theta=th, precision=s["precision"], recall=s["recall"], fp_per_seed=s["fp_per_seed"]))
    pd.DataFrame(sens).to_csv(f"{OUT}/theta_sweep.csv", index=False)

    # ---------------------------------------------- 4. blacklist delay (value already gone)
    tl = test[pos.values & test.timeline_ex.notna()]
    drows = []
    for delay_d in (0, 2, 7, 30):
        for grp, sub in [("all involved", tl), ("fraudster's own", tl[tl.role == "SELF"]),
                         ("mules", tl[tl.role == "MULE"])]:
            gone = sum(sum(v for (t, v) in ex if t <= td + delay_d * 24.0) for ex, td in zip(sub.timeline_ex, sub.t_dist))
            drows.append(dict(delay_days=delay_d, group=grp, share_gone=gone / sub.X.sum()))
    pd.DataFrame(drows).to_csv(f"{OUT}/blacklist_delay.csv", index=False)
    print(pd.DataFrame(drows).pivot(index="delay_days", columns="group", values="share_gone").round(3).to_string(), flush=True)

    log["rows"] = dict(cal=len(cal), test=len(test))
    json.dump(log, open(f"{OUT}/log.json", "w"), indent=2, default=float)
    pickle.dump(rules, open(f"{OUT}/rules.pkl", "wb"))
    print(f"main done in {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
