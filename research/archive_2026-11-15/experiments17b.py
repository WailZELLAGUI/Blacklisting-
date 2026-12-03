"""experiments17 with a wider grid (review of 14 Nov: the zone sat at the top of the grid, sigma_2 = 30 %).
sigma_2 up to 60 %, kappa up to 90 %. Same cached worlds as experiments17 (results8/)."""
import json
import numpy as np
from dataclasses import replace
import pickle
import experiments16 as E16, experiments17 as E17
from detectors import labels

GRID = {**E16.GRID_ABS, "sigma": [0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6], "kappa": [0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.8, 0.9]}


def main():
    rev4 = replace(pickle.load(open("results3/rules.pkl", "rb"))["rev2"]["V3"], whole_fraud=False)
    cal = E17.table(E17.CFG, E17.CAL, 90, "cal")
    C = E16.scan(cal, GRID, False)
    ok = C[C.prec_lo5 >= 0.90]
    out = {}
    for width in (0.02, 0.01):
        Z = ok[ok.recall >= ok.recall.max() - width]
        keys = list(GRID)
        r = dict(size=len(Z), best_recall_cal=round(float(ok.recall.max()), 4),
                 values={k: sorted(set(Z[k].tolist()), key=str) for k in keys},
                 share={k: {str(v): round(float((Z[k] == v).mean()), 3) for v in GRID[k]} for k in ("sigma", "kappa", "pi", "delta", "mode")})
        tests = {lab: E17.table(E17.CFG, E17.TEST, off, "test") for lab, off in (("tau+7", 7), ("tau+30", 30), ("tau+90", 90), ("end", None))}
        n_all = int(labels(tests["end"])[0].sum())
        r["test"] = {}
        for lab, t in tests.items():
            Ct = E16.scan(t, GRID, False, n_all=n_all).loc[Z.index]
            r["test"][lab] = {m: [round(float(x), 4) for x in np.percentile(Ct[m], [0, 50, 100])] for m in ("precision", "recall", "fp_per_fraud")}
        out[f"zone within {int(width*100)} points"] = r
    is4 = np.all([C[k] == getattr(rev4, k) for k in GRID], axis=0)
    out["passing"] = len(ok); out["rev4_cal"] = C[is4][["precision", "recall", "prec_lo5"]].round(4).to_dict("records")
    json.dump(out, open(f"{E17.OUT}/zone_wide.json", "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
