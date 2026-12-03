"""Stable zone of the searched values (supervisor discussion, 13 Nov 2026).

The search of revision 4 returns one point. Its optimum is flat (experiments9b: very different values at other dates
give almost the same result). Here we keep every combination of the searched values instead of the best one:
  zone(d) = { theta : precision_cal >= 90 %  and  recall_cal >= best recall_cal - 2 points }
on the calibration worlds graded at tau + d days (early-warning timing, as in experiments9b). Same grid and same fixed
values as the search of revision 4 (experiments8.BASE4, experiments5.GRID). Then:
  1. the range of each searched value inside the zone (tau + 90 d), and the zone at 1 point;
  2. every zone member tested once on the 20 test worlds E at tau + 7 / 30 / 90 d and at the end (found = of all
     accounts the fraud will ever pay), to see how much the result moves inside the zone;
  3. which members are in the zone at every calibration date (7, 30, 90 d);
  4. the fan-out route of revision 3 added to revision 4 with the SAME values (fan_k=2, fan_dt=6 h, fan_ratio=2.0),
     to measure what the route alone brings.
Outputs: results6/zone_members.csv, results6/zone_summary.json."""
import itertools, json, pickle
from dataclasses import asdict, replace

import numpy as np
import pandas as pd

import detectors2 as D2
import detectors3 as D3
import experiments5 as E5
import experiments8 as E8
import experiments9 as E9
from detectors import labels

GRID = E5.GRID
KEYS = list(GRID)
BASE = E8.BASE4
OUT = "results6"


def scan(df, vis="V3", n_all=None):
    """G2-or-higher flags of every combination of GRID (same vectorised logic as detectors2.calibrate)."""
    pos_all, neg_all = (m.values for m in labels(df))
    npos = n_all if n_all is not None else pos_all.sum()
    Xv = df[f"X_{vis}"].values
    sig = Xv / df.out2.values
    theta = D2.amount_ok(Xv, df, BASE)
    conv = (df[f"conv_{vis}"].values == 1) & BASE.conv_entry
    nv = df.v.values == 0
    live = (df.X.values >= BASE.x_min) & nv
    kap = df.kappa2.values
    pis = {dl: df[f"pi_{dl}"].values for dl in GRID["delta"]}
    nseed = df.groupby(["world", "seed"]).ngroups
    rows = []
    for vals in itertools.product(*(GRID[k] for k in KEYS)):
        p = dict(zip(KEYS, vals))
        s_eff = max(p["sigma"], BASE.sigma_g1)
        g1 = (sig >= s_eff) | theta | conv
        pi_ok = pis[p["delta"]] >= p["pi"]
        k_ok = kap >= p["kappa"]
        beh = (k_ok & pi_ok) if p["mode"] == "AND" else (k_ok | pi_ok)
        f = beh | ((sig >= p["sigma_dom"]) & pi_ok)
        if p["amount_route"]:
            f = f | (theta & pi_ok)
        f = live & g1 & f
        tp, fp = int((f & pos_all).sum()), int((f & neg_all).sum())
        rows.append(dict(**p, tp=tp, fp=fp, precision=tp / (tp + fp) if tp + fp else np.nan, recall=tp / npos,
                         fp_per_fraud=fp / nseed))
    return pd.DataFrame(rows)


def zone(sc, width):
    ok = sc[sc.precision >= E5.TARGET]
    return ok[ok.recall >= ok.recall.max() - width]


def main():
    rev4 = replace(pickle.load(open("results3/rules.pkl", "rb"))["rev2"]["V3"], whole_fraud=False)
    key4 = tuple(getattr(rev4, k) for k in KEYS)
    cal = {d: E9.cached(f"cal_alert_tau{d}", None) for d in (7, 30, 90)}
    sc_cal = {d: scan(c) for d, c in cal.items()}
    # check: the vectorised scan reproduces detectors2.grades for revision 4
    g = D2.grades(cal[90], rev4, "V3") >= 2
    pos, neg = labels(cal[90])
    r = sc_cal[90].set_index(KEYS).loc[key4]
    assert int((g & pos).sum()) == r.tp and int((g & neg).sum()) == r.fp, "scan differs from grades()"
    Z2, Z1 = zone(sc_cal[90], 0.02), zone(sc_cal[90], 0.01)
    # test worlds
    ends = E9.table("alert", None); n_all = int(labels(ends)[0].sum())
    tests = {"tau+7": E9.table("alert", 7), "tau+30": E9.table("alert", 30), "tau+90": E9.table("alert", 90), "end": ends}
    sc_test = {k: scan(t, n_all=n_all).set_index(KEYS) for k, t in tests.items()}
    mem = Z2.set_index(KEYS)[["precision", "recall"]].rename(columns=lambda c: "cal90_" + c)
    for k, s in sc_test.items():
        mem[f"test_{k}_precision"] = s.loc[mem.index, "precision"]
        mem[f"test_{k}_found"] = s.loc[mem.index, "recall"]
        mem[f"test_{k}_fp_per_fraud"] = s.loc[mem.index, "fp_per_fraud"]
    for d in (7, 30):
        zd = zone(sc_cal[d], 0.02).set_index(KEYS).index
        mem[f"in_zone_cal{d}"] = mem.index.isin(zd)
    mem["in_zone_1pt"] = mem.index.isin(Z1.set_index(KEYS).index)
    mem["is_rev4"] = mem.index == key4
    mem.reset_index().to_csv(f"{OUT}/zone_members.csv", index=False)

    def rng(col):
        return dict(min=round(float(mem[col].min()), 4), median=round(float(mem[col].median()), 4), max=round(float(mem[col].max()), 4))

    summ = dict(
        grid_size=len(sc_cal[90]), passing_90pct_cal90=int((sc_cal[90].precision >= E5.TARGET).sum()),
        best_recall_cal90=round(float(sc_cal[90][sc_cal[90].precision >= E5.TARGET].recall.max()), 4),
        zone_2pt_size=len(Z2), zone_1pt_size=len(Z1), rev4_in_zone_2pt=bool(key4 in mem.index),
        rev4_in_zone_1pt=bool(mem.loc[key4, "in_zone_1pt"]) if key4 in mem.index else False,
        values_in_zone_2pt={k: sorted(set(Z2[k].tolist()), key=str) for k in KEYS},
        values_in_zone_1pt={k: sorted(set(Z1[k].tolist()), key=str) for k in KEYS},
        share_of_zone_by_value={k: {str(v): round(float((Z2[k] == v).mean()), 3) for v in GRID[k]} for k in KEYS},
        test={k: dict(precision=rng(f"test_{k}_precision"), found=rng(f"test_{k}_found"),
                      fp_per_fraud=rng(f"test_{k}_fp_per_fraud"),
                      share_precision_ge_90=round(float((mem[f"test_{k}_precision"] >= 0.9).mean()), 3)) for k in tests},
        in_zone_at_all_cal_dates=int((mem.in_zone_cal7 & mem.in_zone_cal30).sum()),
        zone_sizes_cal={d: len(zone(sc_cal[d], 0.02)) for d in (7, 30, 90)},
    )
    # what the fan-out route adds at equal values
    fan = D3.Rule3(**{**asdict(rev4), "fan_k": 2, "fan_dt": 6, "fan_ratio": 2.0})
    rev3 = pickle.load(open("results3/rules.pkl", "rb"))["rev3"]["V3"]
    fanrows = {}
    for k, t in tests.items():
        for name, rule, mod in (("rev4", rev4, D2), ("rev4 + fan-out, same values", fan, D3), ("rev3", rev3, D3)):
            fl = mod.grades(t, rule, "V3") >= 2
            fanrows.setdefault(name, {})[k] = {m: round(v, 4) for m, v in E9.score_vs_all(t, fl, n_all).items()}
    summ["fan_out_at_equal_values"] = fanrows
    # the share sigma_2 with and without the behaviour test (kappa / pi), to read the zone
    sw = {}
    for s_ in (0.1, 0.15, 0.2, 0.3):
        for name, r_ in (("with behaviour (rev4 k, p, delta)", replace(rev4, sigma=s_)),
                         ("no behaviour test", replace(rev4, sigma=s_, use_kappa=False, use_pi=False, use_dom=False))):
            row = {}
            for k, t in (("cal90", cal[90]),) + tuple(tests.items()):
                fl = D2.grades(t, r_, "V3") >= 2
                row[k] = {m: round(v, 4) for m, v in E9.score_vs_all(t, fl, n_all if k != "cal90" else int(labels(t)[0].sum())).items()}
            sw[f"sigma2={s_}, {name}"] = row
    summ["sigma2_with_without_behaviour"] = sw
    json.dump(summ, open(f"{OUT}/zone_summary.json", "w"), indent=1, default=str)
    print(json.dumps(summ, indent=1, default=str))


if __name__ == "__main__":
    main()
