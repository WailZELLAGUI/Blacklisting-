"""Main test with the collector settings measured on our BigQuery data (frozen rules of results3/rules.pkl).

  p_cluster_miss = 0.089   trace stops at the collector: 26 of 293 phishing seeds (95% CI 5.8-12.3%);
                            7.1-9.3% for any collector cutoff from 50% to 99% (realdata/bq/README.md)
  p_collector ~ U(0.267, 0.712) per world   share of frauds with a collector: 26.7% (cutoff 99%) to 71.2% (cutoff 50%)
                            of 1,448 phishing seeds; no source fixes the cutoff, so each world draws its own value

Same stages as experiments5.py after calibration: test worlds E (seeds 9000-9019), recall by role and by pattern,
the pilot split (E0), split and handler sweeps. Rules are not recalibrated. Outputs: results4/*_measured.csv
"""
from __future__ import annotations

import json
import os
import pickle
import time

import numpy as np
import pandas as pd

import detectors2 as D2
import detectors3 as D3
import experiments3 as E3
import experiments5 as E5
from detectors import score

OUT = "results4"
os.makedirs(OUT, exist_ok=True)
MEASURED = dict(p_cluster_miss=0.089, p_collector_range=(0.267, 0.712))
TEST_CFG = E3.TEST_CFG.with_(**MEASURED)          # pilot split (E0)
TEST3_CFG = E5.TEST3_CFG.with_(**MEASURED)        # split drawn per fraud (E)


def cached(name, fn):
    path = f"{OUT}/{name}.pkl"
    if os.path.exists(path):
        return pickle.load(open(path, "rb"))
    r = fn()
    pickle.dump(r, open(path, "wb"))
    return r


def main():
    t0 = time.time()
    R = pickle.load(open("results3/rules.pkl", "rb"))
    rules2, rules3 = R["rev2"], R["rev3"]

    def flagset(df):
        from detectors import b0, b1
        f = {"B0 10k per exchange": b0(df), "B1 10k identity shared": b1(df)}
        for vis in E5.REGIMES:
            g2 = D2.grades(df, rules2[vis], vis)
            g3 = D3.grades(df, rules3[vis], vis)
            f[f"Rev2 frozen {vis} G2+"] = g2 >= 2
            f[f"Rev2 frozen {vis} G3"] = g2 >= 3
            f[f"Rev3 {vis} G2+"] = g3 >= 2
            f[f"Rev3 {vis} G3"] = g3 >= 3
        return f

    test, sp = cached("testE_measured", lambda: E5.tables(TEST3_CFG, E5.TESTE_SEEDS))
    flags = flagset(test)
    res = E5.evaluate(test, flags)
    res.to_csv(f"{OUT}/main_results_E_measured.csv", index=False)
    print(res[["detector", "precision", "prec_lo", "prec_hi", "recall", "rec_lo", "rec_hi", "value_recall",
               "fp_per_seed"]].round(3).to_string(), flush=True)
    keyf = {k: flags[k] for k in ["B0 10k per exchange", "Rev2 frozen V3 G2+", "Rev3 V1 G2+", "Rev3 V3 G2+", "Rev3 V3 G3"]}
    br = E5.by_role(test, keyf); br.to_csv(f"{OUT}/recall_by_role_E_measured.csv", index=False)
    print(br.round(3).to_string(), flush=True)
    bp = E5.by_pattern(test, keyf); bp.to_csv(f"{OUT}/recall_by_pattern_E_measured.csv")
    print(bp.round(3).to_string(), flush=True)
    # p_collector drawn in each test world
    # p_collector drawn in each test world (same child generator as sim.generate_world)
    pc = [float(np.random.default_rng(np.random.default_rng(sd).bit_generator.seed_seq.spawn(1)[0])
                .uniform(*MEASURED["p_collector_range"])) for sd in E5.TESTE_SEEDS]
    print("p_collector per world: min %.3f median %.3f max %.3f" % (min(pc), np.median(pc), max(pc)), flush=True)

    test0, _ = cached("testE0_measured", lambda: E5.tables(TEST_CFG, E5.TESTE_SEEDS))
    r0 = E5.evaluate(test0, {k: v for k, v in flagset(test0).items() if k.startswith(("B0", "Rev2 frozen V3", "Rev3 V3", "Rev3 V1"))})
    r0.to_csv(f"{OUT}/results_E0_pilot_split_measured.csv", index=False)
    print("E0:\n", r0[["detector", "precision", "recall", "value_recall"]].round(3).to_string(), flush=True)

    rows = []
    settings = [(s, w) for s in (0.0, 0.2, 0.5, 0.8) for w in (1 / 24, 1.0, 3.0, 7.0)]
    for i, (spread, wsc) in enumerate(settings):
        cfg = TEST_CFG.with_(split_spread=spread, send_window_scale=wsc)
        seeds = list(range(20000 + 100 * i, 20000 + 100 * i + 10))
        df, _ = cached(f"sweep_s{spread}_w{wsc:.3f}_measured", lambda: E5.tables(cfg, seeds))
        for name, f in [("Rev2 frozen V3 G2+", D2.grades(df, rules2["V3"], "V3") >= 2),
                        ("Rev3 V3 G2+", D3.grades(df, rules3["V3"], "V3") >= 2),
                        ("Rev3 V1 G2+", D3.grades(df, rules3["V1"], "V1") >= 2)]:
            s = score(df, f)
            rows.append(dict(setting="split", spread=spread, mule_window_h=24 * wsc, detector=name,
                             precision=s["precision"], recall=s["recall"], fp_per_seed=s["fp_per_seed"]))
        print(f"  sweep spread {spread} window {24*wsc:.0f} h ({time.time()-t0:.0f}s)", flush=True)
    for j, k in enumerate((2, 3, 5, 10)):
        cfg = TEST3_CFG.with_(k_fixed=k)
        seeds = list(range(30000 + 100 * j, 30000 + 100 * j + 10))
        df, _ = cached(f"sweep_k{k}_measured", lambda: E5.tables(cfg, seeds))
        for name, f in [("Rev2 frozen V3 G2+", D2.grades(df, rules2["V3"], "V3") >= 2),
                        ("Rev3 V3 G2+", D3.grades(df, rules3["V3"], "V3") >= 2),
                        ("Rev3 V1 G2+", D3.grades(df, rules3["V1"], "V1") >= 2)]:
            s = score(df, f)
            rows.append(dict(setting="handlers per fraud", k=k, detector=name,
                             precision=s["precision"], recall=s["recall"], fp_per_seed=s["fp_per_seed"]))
        print(f"  sweep k={k} ({time.time()-t0:.0f}s)", flush=True)
    sw = pd.DataFrame(rows); sw.to_csv(f"{OUT}/sweeps_measured.csv", index=False)
    print(sw.round(3).to_string(), flush=True)
    json.dump(dict(p_collector_worlds_E=pc, settings={k: list(v) if isinstance(v, tuple) else v for k, v in MEASURED.items()},
                   minutes=round((time.time() - t0) / 60, 1)), open(f"{OUT}/log_measured.json", "w"), indent=2)


if __name__ == "__main__":
    main()
