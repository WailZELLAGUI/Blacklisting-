"""Re-check of experiments13 (14 Nov 2026). experiments13 found a zone where the behaviour test (kappa, pi) is free.
But on every world set (old timing, measured timing, calibration and test) the behaviour test halves the false
alerts for about 15 % of the true accounts (chk: sigma_2 = 15 %, 98 vs 192 false alerts on the old test worlds).
The zone came from a knife-edge: sigma_2 = 20 % without behaviour reaches 90.9 % precision on the calibration worlds,
0.9 point above the target, and falls to 88.1 % on the test worlds.

Here the same grid is scored per world, and the precision constraint must hold with a margin for sampling noise:
the 5 % lower bound of a bootstrap over the 20 calibration worlds (1,000 resamples) must be >= 90 %.
zone = combinations passing that test with recall within 2 points of the best passing one."""
import itertools, json, pickle
from dataclasses import replace
import numpy as np, pandas as pd
import detectors2 as D2, experiments5 as E5, experiments8 as E8, experiments9 as E9
from detectors import labels

GRID, KEYS, BASE = E5.GRID, list(E5.GRID), E8.BASE4
rng = np.random.default_rng(2026)


def scan_by_world(df, vis="V3"):
    pos, neg = (m.values for m in labels(df))
    w = pd.factorize(df.world)[0]; nw = w.max() + 1
    Xv = df[f"X_{vis}"].values; sig = Xv / df.out2.values
    theta = D2.amount_ok(Xv, df, BASE); conv = df[f"conv_{vis}"].values == 1
    live = (df.X.values >= BASE.x_min) & (df.v.values == 0)
    kap = df.kappa2.values; pis = {d: df[f"pi_{d}"].values for d in GRID["delta"]}
    combos, TP, FP = [], [], []
    for vals in itertools.product(*(GRID[k] for k in KEYS)):
        p = dict(zip(KEYS, vals))
        g1 = (sig >= max(p["sigma"], BASE.sigma_g1)) | theta | conv
        pi_ok = pis[p["delta"]] >= p["pi"]; k_ok = kap >= p["kappa"]
        f = ((k_ok & pi_ok) if p["mode"] == "AND" else (k_ok | pi_ok)) | ((sig >= p["sigma_dom"]) & pi_ok)
        if p["amount_route"]:
            f = f | (theta & pi_ok)
        f = live & g1 & f
        combos.append(p); TP.append(np.bincount(w[f & pos], minlength=nw)); FP.append(np.bincount(w[f & neg], minlength=nw))
    npos = np.bincount(w[pos], minlength=nw)
    return pd.DataFrame(combos), np.array(TP), np.array(FP), npos


def main():
    cal = E9.cached("cal_alert_tau90", None)
    C, TP, FP, NP = scan_by_world(cal)
    W = rng.multinomial(TP.shape[1], np.ones(TP.shape[1]) / TP.shape[1], size=1000).T   # worlds x resamples
    tpb, fpb = TP @ W, FP @ W
    with np.errstate(invalid="ignore", divide="ignore"):
        precb = tpb / (tpb + fpb)
    C["precision"] = TP.sum(1) / np.maximum(TP.sum(1) + FP.sum(1), 1)
    C["recall"] = TP.sum(1) / NP.sum()
    C["prec_lo5"] = np.nanpercentile(precb, 5, axis=1)
    ok = C[C.prec_lo5 >= 0.90]
    Z = ok[ok.recall >= ok.recall.max() - 0.02]
    rev4 = replace(pickle.load(open("results3/rules.pkl", "rb"))["rev2"]["V3"], whole_fraud=False)
    is4 = np.all([C[k] == getattr(rev4, k) for k in KEYS], axis=0)
    # test worlds
    ends = E9.table("alert", None); n_all = int(labels(ends)[0].sum())
    out = dict(passing_with_margin=len(ok), best_recall=round(float(ok.recall.max()), 4), zone_size=len(Z),
               rev4_cal=C[is4][["precision", "recall", "prec_lo5"]].round(4).to_dict("records")[0],
               rev4_in_zone=bool(Z.index.isin(C[is4].index).any()),
               zone_values={k: sorted(set(Z[k].tolist()), key=str) for k in KEYS},
               zone_share={k: {str(v): round(float((Z[k] == v).mean()), 3) for v in GRID[k]} for k in KEYS})
    test = {}
    for lab, off in (("tau+7", 7), ("tau+30", 30), ("tau+90", 90), ("end", None)):
        t = E9.table("alert", off); Ct, TPt, FPt, _ = scan_by_world(t)
        tp, fp = TPt.sum(1)[Z.index], FPt.sum(1)[Z.index]
        pr, fo = tp / (tp + fp), tp / n_all
        fpf = fp / t.groupby(["world", "seed"]).ngroups
        test[lab] = dict(precision=[round(float(pr.min()), 4), round(float(np.median(pr)), 4), round(float(pr.max()), 4)],
                         found=[round(float(fo.min()), 4), round(float(np.median(fo)), 4), round(float(fo.max()), 4)],
                         fp_per_fraud=[round(float(fpf.min()), 3), round(float(np.median(fpf)), 3), round(float(fpf.max()), 3)])
    out["zone_on_test_min_median_max"] = test
    Z.to_csv("results6/zone_with_margin.csv", index=False)
    json.dump(out, open("results6/zone_with_margin.json", "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
