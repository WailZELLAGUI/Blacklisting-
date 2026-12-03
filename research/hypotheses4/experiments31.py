"""experiments31.py (3 Dec 2026): four settings set by hand, each varied alone, as written in
preregistration_hypotheses4.md before the first run. Generator of the final test (experiments26.BASE, setting 1),
streams="paired", worlds 46000-46019, tau + 90 days, frozen rules rev5 V1 and V3. Descriptive: no threshold changes.

Standalone version: the first version imported experiments26 from the full research folder, which was lost with the
working environment on 3 Dec 2026. This one copies the functions it used (budget_ok, n_traced, one, tables, metrics)
from research/optionB/scripts/experiments26.py without change and imports only the modules of py/, so it runs from
the repository alone. The worlds are deterministic, so it must give the same numbers as the first run.

Usage, from the repository root:  python3 research/hypotheses4/experiments31.py [procs]
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "py"))
import numpy as np, pandas as pd
import sim, detectors3 as D3
from detectors import labels
from configs import TEST3_CFG
from evaltime import candidate_table_at
from sim import DAY, POSITIVE_ROLES, NEGATIVE_ROLES

PROCS = int(sys.argv[1]) if len(sys.argv) > 1 else 2
WORLDS = range(46000, 46020)
OFFSET = 90
BASE = TEST3_CFG.with_(blacklist_model="alert", horizon_days=365.0, budget_cap="all", streams="paired")
VARY = {"p_self_busy": (0.0, 0.5, 1.0), "p_doc": (0.0, 0.2, 0.5),
        "p_second_key_match": (0.5, 0.8, 0.95), "p_victim_pays_from_account": (0.3, 0.7, 1.0)}
REF = {"p_self_busy": 0.5, "p_doc": 0.2, "p_second_key_match": 0.95, "p_victim_pays_from_account": 0.7}
for k, v in REF.items():
    assert getattr(BASE, k) == v, (k, getattr(BASE, k))
CONF = {"reference": {}}
for k, vals in VARY.items():
    for v in vals:
        if v != REF[k]:
            CONF[f"{k}={v}"] = {k: v}
R = json.load(open(os.path.join(ROOT, "py", "rules.json")))
RULES = {"V1": {**R["rev5"]["V1"], "fan_k": 0}, "V3": {**R["rev5"]["V3"], "fan_k": 0}}


def budget_ok(w):
    for s, v in w.seeds.items():
        tot = sum(a for _, a in v.get("out_ev", [])) + v.get("out_lump", 0.0)
        if abs(tot - v["out"]) > 1e-6 * max(1.0, v["out"]) or v["out"] > v["F"] * (1 + 1e-9):
            return False
    return True


def n_traced(w):
    return sum(1 for (s, a), v in w.truth.items() if v in POSITIVE_ROLES and
               any(e[3] == "in_seed" and e[5][0] == s and e[5][1] for e in w.events.get(a, [])))


def one(args):
    k, sd = args
    w = sim.generate_world(BASE.with_(**CONF[k]), np.random.default_rng(sd))
    assert budget_ok(w), f"budget check failed: {k}, world {sd}"
    df = candidate_table_at(w, OFFSET * DAY, world_id=sd)
    df["setting"] = k
    return k, sd, n_traced(w), len(w.seeds), df


def tables():
    from multiprocessing import Pool
    with Pool(PROCS) as p:
        res = p.map(one, [(k, sd) for k in CONF for sd in WORLDS], chunksize=1)
    T = {k: [] for k in CONF}; n_pos = {k: 0 for k in CONF}; n_fr = {k: 0 for k in CONF}
    for k, sd, npos, nfr, df in res:
        n_pos[k] += npos; n_fr[k] += nfr; T[k].append(df)
    return {k: pd.concat(v, ignore_index=True) for k, v in T.items()}, n_pos, n_fr


def metrics(df, f, pos, neg, p2p, n_pos, n_fr):
    w = pd.factorize(df.world)[0]; nw = w.max() + 1
    tp = np.bincount(w[f & pos], minlength=nw); fp = np.bincount(w[f & neg], minlength=nw)
    fpc = np.bincount(w[f & neg & ~p2p], minlength=nw)
    Wb = np.random.default_rng(0).multinomial(nw, np.ones(nw) / nw, size=4000).T
    def bs(t, q):
        b = (t @ Wb) / np.maximum((t + q) @ Wb, 1)
        return [round(float(x), 4) for x in np.percentile(b, [2.5, 5, 97.5])]
    X = df.X.values
    return dict(tp=int(tp.sum()), fp=int(fp.sum()), precision=round(tp.sum() / max(tp.sum() + fp.sum(), 1), 4),
                precision_ci_lo5_hi=bs(tp, fp), precision_complementary=round(tp.sum() / max(tp.sum() + fpc.sum(), 1), 4),
                precision_complementary_ci_lo5_hi=bs(tp, fpc), found=round(tp.sum() / n_pos, 4),
                money_covered=round(float(X[f & pos].sum() / max(X[pos].sum(), 1e-9)), 4),
                false_alerts_per_fraud=round(fp.sum() / n_fr, 4), p2p_flagged_per_fraud=round(int((f & p2p).sum()) / n_fr, 4),
                false_alerts_by_role={r: int((f & neg & (df.role == r).values).sum()) for r in NEGATIVE_ROLES})


if __name__ == "__main__":
    T, n_pos, n_fr = tables()
    out = dict(plan="preregistration_hypotheses4.md", worlds="46000-46019", streams="paired", offset_days=OFFSET,
               n_pos=n_pos, n_frauds=n_fr, budget_check="passed", results={})
    rows = []
    for c in CONF:
        df = T[c]; pos, neg = (m.values for m in labels(df)); p2p = (df.role == "P2P").values
        r = {"10k": metrics(df, (df.X >= 10_000).values, pos, neg, p2p, n_pos[c], n_fr[c])}
        for view, rule in RULES.items():
            g1, g2, g3, _ = D3.parts(df, D3.Rule3(**rule), view)
            for gn, f in (("G1", g1), ("G2+", g2), ("G3", g3)):
                r[f"{view} {gn}"] = metrics(df, np.asarray(f), pos, neg, p2p, n_pos[c], n_fr[c])
        out["results"][c] = r
        for name, m in r.items():
            rows.append(dict(config=c, rule=name, **{a: b for a, b in m.items() if not isinstance(b, (list, dict))},
                             prec_lo=m["precision_ci_lo5_hi"][0], prec_lo5=m["precision_ci_lo5_hi"][1],
                             prec_hi=m["precision_ci_lo5_hi"][2]))
    # control fixed in advance: view V1 identical for the identity settings
    for k in ("p_doc", "p_second_key_match"):
        for c in CONF:
            if c.startswith(k + "="):
                for g in ("V1 G1", "V1 G2+", "V1 G3"):
                    a, b = out["results"][c][g], out["results"]["reference"][g]
                    assert (a["tp"], a["fp"]) == (b["tp"], b["fp"]), ("control failed", c, g)
    assert len(set(n_fr.values())) == 1 and len(set(n_pos.values())) == 1, ("pairing", n_pos, n_fr)
    out["control_V1_identical"] = "passed"
    json.dump(out, open(os.path.join(HERE, "hypotheses4.json"), "w"), indent=1)
    pd.DataFrame(rows).to_csv(os.path.join(HERE, "hypotheses4.csv"), index=False)
    for c in CONF:
        r = out["results"][c]
        print(c, *(f"{g}: {100*r[g]['precision']:.1f}/{100*r[g]['found']:.1f}" for g in ("10k", "V1 G2+", "V3 G2+", "V3 G3")))
