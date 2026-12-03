"""Stable zone on hard calibration worlds (14 Nov 2026).
experiments13/14 searched on the calibration worlds of revision 2 (CAL3_CFG): 5 fraud patterns, 10 % framing, no bait,
no salaries, smaller frauds. The test worlds are harder on purpose (TEST3_CFG: 8 patterns incl. 3 never seen, 30 %
framing, 20 % bait, salaries, more P2P). On the easy worlds a share of 20 % alone already gives 90.9 % precision, so the
search drops the behaviour test; on the hard worlds that rule falls to 88.1 %.
Here: 20 NEW worlds generated with the test settings (seeds 11000-11019, never used), early-warning timing, graded at
tau + 90 d; same grid, bootstrap margin and 2-point zone as experiments14; then tested once on the test worlds E."""
import json, pickle
from dataclasses import replace
import numpy as np
import experiments7 as E7, experiments9 as E9, experiments14 as E14
from evaltime import tables_at
from detectors import labels
from sim import DAY

SEEDS = list(range(11000, 11020))


def main():
    cfg = E7.TEST3_CFG.with_(blacklist_model="alert", horizon_days=E9.H)
    cal = E9.cached("calhard_alert_tau90", lambda: tables_at(cfg, SEEDS, 90 * DAY, procs=4))
    C, TP, FP, NP = E14.scan_by_world(cal)
    W = E14.rng.multinomial(TP.shape[1], np.ones(TP.shape[1]) / TP.shape[1], size=1000).T
    tpb, fpb = TP @ W, FP @ W
    with np.errstate(invalid="ignore", divide="ignore"):
        C["prec_lo5"] = np.nanpercentile(tpb / (tpb + fpb), 5, axis=1)
    C["precision"] = TP.sum(1) / np.maximum(TP.sum(1) + FP.sum(1), 1)
    C["recall"] = TP.sum(1) / NP.sum()
    rev4 = replace(pickle.load(open("results3/rules.pkl", "rb"))["rev2"]["V3"], whole_fraud=False)
    is4 = np.all([C[k] == getattr(rev4, k) for k in E14.KEYS], axis=0)
    out = {}
    for crit, ok in (("point estimate >= 90 %", C[C.precision >= 0.9]), ("bootstrap 5 % bound >= 90 %", C[C.prec_lo5 >= 0.9])):
        Z = ok[ok.recall >= ok.recall.max() - 0.02]
        ends = E9.table("alert", None); n_all = int(labels(ends)[0].sum())
        t = E9.table("alert", 90); _, TPt, FPt, _ = E14.scan_by_world(t)
        tp, fp = TPt.sum(1)[Z.index], FPt.sum(1)[Z.index]
        out[crit] = dict(passing=len(ok), zone_size=len(Z), best_recall_cal=round(float(ok.recall.max()), 4),
                         rev4_in_zone=bool(Z.index.isin(C[is4].index).any()),
                         zone_values={k: sorted(set(Z[k].tolist()), key=str) for k in E14.KEYS},
                         zone_share={k: {str(v): round(float((Z[k] == v).mean()), 3) for v in E14.GRID[k]} for k in ("sigma", "kappa", "pi", "delta", "mode")},
                         test_tau90=dict(precision=[round(float(x), 4) for x in np.percentile(tp / (tp + fp), [0, 50, 100])],
                                         found=[round(float(x), 4) for x in np.percentile(tp / n_all, [0, 50, 100])],
                                         share_precision_ge_90=round(float(np.mean(tp / (tp + fp) >= 0.9)), 3)))
        Z.to_csv(f"results6/zone_hard_{'lo5' if 'bootstrap' in crit else 'point'}.csv", index=False)
    out["rev4_on_hard_cal"] = C[is4][["precision", "recall", "prec_lo5"]].round(4).to_dict("records")[0]
    json.dump(out, open("results6/zone_hard.json", "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
