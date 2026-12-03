"""Robust zone across plausible worlds (14 Nov 2026). The share of fraud money reaching our exchanges is only bounded by
sources (0.30 old value, 0.50 Chainalysis, 0.86 Griffin & Mei), and the zone moves with it (experiments15: 0.30 ->
sigma_2 20 %, 24 h behaviour needed; experiments17b: 0.50 -> sigma_2 20-30 %, behaviour free). Here a value set must keep
the 5 % bootstrap bound of precision >= 90 % on the hard calibration worlds of ALL three settings (same seeds
14000-14019); zone = summed recall within 2 points of the best. Tested once on the test worlds of the three settings."""
import json, pickle
from dataclasses import replace
import numpy as np, pandas as pd
import experiments16 as E16, experiments17 as E17, experiments17b as E17b
from detectors import labels

CS = (0.30, 0.50, 0.86)


def cfg(cs):
    return E17.CFG.with_(cex_share=cs)


def tag(cs, kind):
    return kind if cs == 0.50 else f"{kind}_cex{cs}"


def main():
    G = E17b.GRID; keys = list(G)
    rev4 = replace(pickle.load(open("results3/rules.pkl", "rb"))["rev2"]["V3"], whole_fraud=False)
    scans = {cs: E16.scan(E17.table(cfg(cs), E17.CAL, 90, tag(cs, "cal")), G, False) for cs in CS}
    ok = np.all([scans[cs].prec_lo5 >= 0.90 for cs in CS], axis=0)
    rec = sum(scans[cs].recall for cs in CS) / len(CS)
    C = scans[0.50][keys].copy(); C["mean_recall_cal"] = rec; C["ok_all"] = ok
    okC = C[C.ok_all]
    Z = okC[okC.mean_recall_cal >= okC.mean_recall_cal.max() - 0.02]
    is4 = np.all([C[k] == getattr(rev4, k) for k in keys], axis=0)
    out = dict(passing_all_three=int(ok.sum()), zone_size=len(Z), best_mean_recall_cal=round(float(okC.mean_recall_cal.max()), 4),
               rev4_passes_all_three=bool(C[is4].ok_all.iloc[0]), rev4_mean_recall_cal=round(float(C[is4].mean_recall_cal.iloc[0]), 4),
               rev4_in_zone=bool(Z.index.isin(C[is4].index).any()),
               rev4_cal_by_world={str(cs): scans[cs][is4][["precision", "recall", "prec_lo5"]].round(4).to_dict("records")[0] for cs in CS},
               values={k: sorted(set(Z[k].tolist()), key=str) for k in keys},
               share={k: {str(v): round(float((Z[k] == v).mean()), 3) for v in G[k]} for k in ("sigma", "kappa", "pi", "delta", "mode")},
               test_tau90={})
    for cs in CS:
        te = E17.table(cfg(cs), E17.TEST, None, tag(cs, "test")); t9 = E17.table(cfg(cs), E17.TEST, 90, tag(cs, "test"))
        n_all = int(labels(te)[0].sum())
        Ct = E16.scan(t9, G, False, n_all=n_all)
        z = Ct.loc[Z.index]; r4 = Ct[is4].iloc[0]
        out["test_tau90"][str(cs)] = dict(zone={m: [round(float(x), 4) for x in np.percentile(z[m], [0, 50, 100])] for m in ("precision", "recall", "fp_per_fraud")},
                                          rev4={m: round(float(r4[m]), 4) for m in ("precision", "recall", "fp_per_fraud")})
    Z.to_csv(f"{E17.OUT}/zone_robust.csv", index=False)
    json.dump(out, open(f"{E17.OUT}/zone_robust.json", "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
