"""Simulator recalibrated on how real frauds spread over exchange accounts (14 Nov 2026).

sim.Config.split_model = "real": each fraud copies one real seed of the BigQuery data (realdata/out/split_params.json):
its number of deposit accounts (>= EUR 100) gives k, and the sum of their shares gives the part of the money that reaches
our exchanges (replaces the fixed cex_share = 30 %, which had no source). Everything else as in experiments15.

1. Stable zone with the share of ALL the seed's money (as today) and with the share of the seed's money that reaches
   our exchanges (rel_share), on 20 new hard calibration worlds (test settings, seeds 12000-12019), graded at tau + 90 d,
   precision constraint on the 5 % bootstrap bound, zone = recall within 2 points of the best.
2. Every zone member, revision 4 (shown as "Revision 2"), and "no behaviour test" tested once on 20 new test worlds
   (seeds 13000-13019) at tau + 7 / 30 / 90 d and at the end. Outputs: results7/."""
import itertools, json, os, pickle
from dataclasses import replace
import numpy as np, pandas as pd
import detectors2 as D2, experiments5 as E5, experiments7 as E7, experiments8 as E8, experiments9 as E9
from detectors import labels
from evaltime import tables_at
from sim import DAY

OUT = "results7"; os.makedirs(OUT, exist_ok=True)
CFG = E7.TEST3_CFG.with_(blacklist_model="alert", horizon_days=365.0, split_model="real")
CAL_SEEDS, TEST_SEEDS = list(range(12000, 12020)), list(range(13000, 13020))
GRID_ABS = E5.GRID
GRID_REL = {**E5.GRID, "sigma": [0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8]}
BASE = E8.BASE4
rng = np.random.default_rng(2026)


def cached(name, fn):
    p = f"{OUT}/{name}.pkl"
    if os.path.exists(p):
        return pickle.load(open(p, "rb"))
    r = fn(); pickle.dump(r, open(p, "wb")); return r


def table(seeds, off, tag):
    if off is None:
        return cached(f"{tag}_end", lambda: D2.add_rel_columns(E5.tables(CFG, seeds)[0]))
    return cached(f"{tag}_tau{off}", lambda: D2.add_rel_columns(tables_at(CFG, seeds, off * DAY, procs=4)))


def scan(df, grid, rel, n_all=None):
    pos, neg = (m.values for m in labels(df))
    w = pd.factorize(df.world)[0]; nw = w.max() + 1
    Xv = df.X_V3.values
    sig1 = Xv / df.out2.values
    sig = Xv / df.cex_V3.values if rel else sig1
    theta = D2.amount_ok(Xv, df, BASE); conv = df.conv_V3.values == 1
    live = (df.X.values >= BASE.x_min) & (df.v.values == 0) & ((sig1 >= BASE.sigma_g1) | theta | conv)
    kap = df.kappa2.values; pis = {d: df[f"pi_{d}"].values for d in grid["delta"]}
    keys = list(grid); C, TP, FP = [], [], []
    for vals in itertools.product(*(grid[k] for k in keys)):
        p = dict(zip(keys, vals))
        s_ok = (sig >= (p["sigma"] if rel else max(p["sigma"], BASE.sigma_g1))) | theta | conv
        pi_ok = pis[p["delta"]] >= p["pi"]; k_ok = kap >= p["kappa"]
        f = ((k_ok & pi_ok) if p["mode"] == "AND" else (k_ok | pi_ok)) | ((sig >= p["sigma_dom"]) & pi_ok)
        if p["amount_route"]:
            f = f | (theta & pi_ok)
        f = live & s_ok & f
        C.append(p); TP.append(np.bincount(w[f & pos], minlength=nw)); FP.append(np.bincount(w[f & neg], minlength=nw))
    C = pd.DataFrame(C); TP, FP = np.array(TP), np.array(FP)
    npos = n_all if n_all is not None else pos.sum()
    C["tp"], C["fp"] = TP.sum(1), FP.sum(1)
    C["precision"] = C.tp / np.maximum(C.tp + C.fp, 1); C["recall"] = C.tp / npos
    C["fp_per_fraud"] = C.fp / df.groupby(["world", "seed"]).ngroups
    Wb = rng.multinomial(nw, np.ones(nw) / nw, size=1000).T
    tpb, fpb = TP @ Wb, FP @ Wb
    with np.errstate(invalid="ignore", divide="ignore"):
        C["prec_lo5"] = np.nanpercentile(tpb / (tpb + fpb), 5, axis=1)
    return C


def main():
    rev4 = replace(pickle.load(open("results3/rules.pkl", "rb"))["rev2"]["V3"], whole_fraud=False)
    cal = table(CAL_SEEDS, 90, "cal")
    tests = {lab: table(TEST_SEEDS, off, "test") for lab, off in (("tau+7", 7), ("tau+30", 30), ("tau+90", 90), ("end", None))}
    n_all = int(labels(tests["end"])[0].sum())
    res = {}
    for name, grid, rel in (("share of all the seed's money", GRID_ABS, False), ("share of the seed's money reaching our exchanges", GRID_REL, True)):
        C = scan(cal, grid, rel)
        ok = C[C.prec_lo5 >= 0.90]
        Z = ok[ok.recall >= ok.recall.max() - 0.02]
        keys = list(grid)
        r = dict(passing=len(ok), zone_size=len(Z), best_recall_cal=round(float(ok.recall.max()), 4),
                 zone_values={k: sorted(set(Z[k].tolist()), key=str) for k in keys},
                 zone_share={k: {str(v): round(float((Z[k] == v).mean()), 3) for v in grid[k]} for k in ("sigma", "kappa", "pi", "delta", "mode")},
                 test={})
        for lab, t in tests.items():
            Ct = scan(t, grid, rel, n_all=n_all).loc[Z.index]
            r["test"][lab] = {m: [round(float(x), 4) for x in np.percentile(Ct[m], [0, 50, 100])] for m in ("precision", "recall", "fp_per_fraud")}
        Z.to_csv(f"{OUT}/zone_{'rel' if rel else 'abs'}.csv", index=False)
        res[name] = r
    # reference rules on the test worlds
    refs = {"revision 4 (shown as Revision 2)": rev4,
            "no behaviour test, share 20 %": replace(rev4, sigma=0.2, use_kappa=False, use_pi=False, use_dom=False)}
    res["reference_rules_on_test"] = {}
    for nm, rr in refs.items():
        res["reference_rules_on_test"][nm] = {lab: {m: round(v, 4) for m, v in E9.score_vs_all(t, D2.grades(t, rr, "V3") >= 2, n_all).items()} for lab, t in tests.items()}
    ten = {}
    from detectors import b0
    for lab, t in tests.items():
        ten[lab] = {m: round(v, 4) for m, v in E9.score_vs_all(t, b0(t), n_all).items()}
    res["reference_rules_on_test"]["10k rule"] = ten
    json.dump(res, open(f"{OUT}/zone_real_split.json", "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
