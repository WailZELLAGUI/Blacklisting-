"""Sourced simulator settings (14 Nov 2026), main world = pilot split (2-10 handler payments per fraud).
Changes against experiments9/15 (everything else identical: test settings, measured collectors, ScamSniffer timing):
  - cex_share 0.30 -> 0.50: Chainalysis (Money Laundering and Cryptocurrency, 2024): over 50 % of illicit funds end at
    centralized exchanges; sensitivity 0.30 (old value) and 0.86 (Griffin & Mei: $4.3B of > $5B traced to exchanges).
  - p_new_mule_account 0.25 -> drawn per world in [0.25, 0.50]: RUSI (most mule accounts older than one year) and FCA
    multi-firm review 2026 (47.1 % of offboarded mule accounts closed within their first year).
Same method as experiments15: 20 new hard calibration worlds (seeds 14000-14019) graded at tau + 90 d, precision
constraint on the 5 % bootstrap bound, zone = recall within 2 points of the best; then 20 new test worlds
(seeds 15000-15019) at tau + 7 / 30 / 90 d and end. Outputs: results8/."""
import json, os, pickle
from dataclasses import replace
import numpy as np, pandas as pd
import detectors2 as D2, detectors3 as D3, experiments5 as E5, experiments7 as E7, experiments9 as E9, experiments16 as E16
from detectors import labels, b0
from evaltime import tables_at
from sim import DAY

OUT = "results8"; os.makedirs(OUT, exist_ok=True)
CFG = E7.TEST3_CFG.with_(blacklist_model="alert", horizon_days=365.0, cex_share=0.50, p_new_mule_range=(0.25, 0.50))
CAL, TEST = list(range(14000, 14020)), list(range(15000, 15020))


def cached(name, fn):
    p = f"{OUT}/{name}.pkl"
    if os.path.exists(p):
        return pickle.load(open(p, "rb"))
    r = fn(); pickle.dump(r, open(p, "wb")); return r


def table(cfg, seeds, off, tag):
    if off is None:
        return cached(f"{tag}_end", lambda: E5.tables(cfg, seeds)[0])
    return cached(f"{tag}_tau{off}", lambda: tables_at(cfg, seeds, off * DAY, procs=4))


def score(t, flag, n_all):
    pos, neg = labels(t)
    tp, fp = int((flag & pos).sum()), int((flag & neg).sum())
    nf = t.groupby(["world", "seed"]).ngroups
    return dict(precision=round(tp / (tp + fp), 4) if tp + fp else None, found=round(tp / n_all, 4),
                false_alerts_per_fraud=round(fp / nf, 4), flagged_per_fraud=round((tp + fp) / nf, 3))


def rules():
    R = pickle.load(open("results3/rules.pkl", "rb"))
    rev4 = replace(R["rev2"]["V3"], whole_fraud=False)
    return dict(rev4=rev4, rev3=R["rev3"]["V3"],
                rev4_fan=D3.Rule3(**{**D2.asdict(rev4), "fan_k": 2, "fan_dt": 6, "fan_ratio": 2.0}) if hasattr(D2, "asdict") else None)


def main():
    from dataclasses import asdict
    R = pickle.load(open("results3/rules.pkl", "rb"))
    rev4 = replace(R["rev2"]["V3"], whole_fraud=False)
    rev3 = R["rev3"]["V3"]
    fan = D3.Rule3(**{**asdict(rev4), "fan_k": 2, "fan_dt": 6, "fan_ratio": 2.0})
    nobeh = replace(rev4, sigma=0.2, use_kappa=False, use_pi=False, use_dom=False)
    out = dict(config=dict(cex_share=0.5, p_new_mule_range=[0.25, 0.5], blacklist_model="alert", split_model="pilot"))
    # ---- zone on hard calibration worlds
    cal = table(CFG, CAL, 90, "cal")
    C = E16.scan(cal, E16.GRID_ABS, False)
    ok = C[C.prec_lo5 >= 0.90]
    Z = ok[ok.recall >= ok.recall.max() - 0.02]
    keys = list(E16.GRID_ABS)
    is4 = np.all([C[k] == getattr(rev4, k) for k in keys], axis=0)
    out["zone"] = dict(passing=len(ok), size=len(Z), best_recall_cal=round(float(ok.recall.max()), 4),
                       rev4_in_zone=bool(Z.index.isin(C[is4].index).any()),
                       rev4_cal=C[is4][["precision", "recall", "prec_lo5"]].round(4).to_dict("records")[0],
                       values={k: sorted(set(Z[k].tolist()), key=str) for k in keys},
                       share={k: {str(v): round(float((Z[k] == v).mean()), 3) for v in E16.GRID_ABS[k]} for k in ("sigma", "kappa", "pi", "delta", "mode")})
    Z.to_csv(f"{OUT}/zone.csv", index=False)
    # ---- test worlds
    tests = {lab: table(CFG, TEST, off, "test") for lab, off in (("tau+7", 7), ("tau+30", 30), ("tau+90", 90), ("end", None))}
    n_all = int(labels(tests["end"])[0].sum())
    out["test"] = {}
    for lab, t in tests.items():
        g4 = D2.grades(t, rev4, "V3"); g4v1 = D2.grades(t, rev4, "V1")
        Ct = E16.scan(t, E16.GRID_ABS, False, n_all=n_all).loc[Z.index]
        out["test"][lab] = {
            "10k rule": score(t, b0(t), n_all),
            "rev4 G1+": score(t, g4 >= 1, n_all), "rev4 G2+": score(t, g4 >= 2, n_all), "rev4 G3": score(t, g4 >= 3, n_all),
            "rev4 G2+ one exchange alone (V1)": score(t, g4v1 >= 2, n_all),
            "rev4 + fan-out, same values": score(t, D3.grades(t, fan, "V3") >= 2, n_all),
            "rev3 G2+": score(t, D3.grades(t, rev3, "V3") >= 2, n_all),
            "share 20 %, no behaviour test": score(t, D2.grades(t, nobeh, "V3") >= 2, n_all),
            "zone G2+ (min / median / max)": {m: [round(float(x), 4) for x in np.percentile(Ct[m], [0, 50, 100])] for m in ("precision", "recall", "fp_per_fraud")},
        }
    # ---- sensitivity to the share of money reaching our exchanges
    out["cex_share_sensitivity_tau90"] = {}
    for cs in (0.30, 0.86):
        cfg = CFG.with_(cex_share=cs)
        te, t9 = table(cfg, TEST, None, f"test_cex{cs}"), table(cfg, TEST, 90, f"test_cex{cs}")
        na = int(labels(te)[0].sum())
        out["cex_share_sensitivity_tau90"][str(cs)] = {"10k rule": score(t9, b0(t9), na), "rev4 G2+": score(t9, D2.grades(t9, rev4, "V3") >= 2, na),
                                                       "rev4 G3": score(t9, D2.grades(t9, rev4, "V3") >= 3, na)}
    json.dump(out, open(f"{OUT}/results.json", "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
