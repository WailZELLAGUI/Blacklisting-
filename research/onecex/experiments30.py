"""experiments30.py (30 Nov 2026): do the grades work when every fraud launders through ONE exchange only?
Question of the supervisor. Descriptive run, no rule is changed: the frozen lead rule (rev5) is applied as is.
Worlds 45000-45019 (never used). Generator as in the final test (TEST3_CFG, alert timing, budget_cap="all").
Four configurations:
  single-ref : schemes T1, T2, T4, T8, T9 only (all the fraud's accounts at one exchange), fraud sizes as world 1
  single-real: same schemes, fraud sizes from the real sample (as world 4)
  mixed-ref  : all eight schemes (T3, T5, T7 spread over several exchanges), as world 1
  mixed-real : all eight schemes, as world 4
Rules at tau+90: EUR 10k per exchange; rev5 V1 (one exchange alone) G1/G2/G3; rev5 V3 (with the protocol) G1/G2/G3.
Usage: python3 experiments30.py PY_DIR OUT_DIR [procs]   (FP1_DRY=1 for a 2-world dry run on 99300-99301)
"""
import sys, os, json, time
PY_DIR, OUT_DIR = sys.argv[1], sys.argv[2]
PROCS = int(sys.argv[3]) if len(sys.argv) > 3 else 3
sys.path.insert(0, PY_DIR)
import numpy as np, pandas as pd
import sim, detectors3 as D3
from detectors import labels
from configs import TEST3_CFG
from evaltime import candidate_table_at
from sim import DAY, POSITIVE_ROLES, NEGATIVE_ROLES

BASE = TEST3_CFG.with_(blacklist_model="alert", horizon_days=365.0, budget_cap="all")
SINGLE = ("T1", "T2", "T4", "T8", "T9")
CONFIGS = {
    "single-ref": dict(typologies=SINGLE),
    "single-real": dict(typologies=SINGLE, F_source="real"),
    "mixed-ref": dict(),
    "mixed-real": dict(F_source="real"),
}
WORLDS = range(99300, 99302) if os.environ.get("FP1_DRY") else range(45000, 45020)
RULES = json.load(open(f"{PY_DIR}/rules.json"))
R = {"V1": {**RULES["rev5"]["V1"], "fan_k": 0}, "V3": {**RULES["rev5"]["V3"], "fan_k": 0}}


def n_traced(w):
    return sum(1 for (s, a), v in w.truth.items() if v in POSITIVE_ROLES and
               any(e[3] == "in_seed" and e[5][0] == s and e[5][1] for e in w.events.get(a, [])))


def one(args):
    name, sd = args
    w = sim.generate_world(BASE.with_(**CONFIGS[name]), np.random.default_rng(sd))
    df = candidate_table_at(w, 90 * DAY, world_id=sd)
    typ = {s: v["typology"] for s, v in w.seeds.items()}
    df["typology"] = df.seed.map(typ)
    return name, sd, n_traced(w), len(w.seeds), df


def metrics(df, f, pos, neg, p2p, n_pos, n_fr):
    w = pd.factorize(df.world)[0]; nw = w.max() + 1
    tp = np.bincount(w[f & pos], minlength=nw); fp = np.bincount(w[f & neg], minlength=nw)
    fpc = np.bincount(w[f & neg & ~p2p], minlength=nw)
    Wb = np.random.default_rng(0).multinomial(nw, np.ones(nw) / nw, size=4000).T
    def bs(t, q):
        b = (t @ Wb) / np.maximum((t + q) @ Wb, 1)
        return [round(float(x), 4) for x in np.percentile(b, [2.5, 5, 97.5])]
    return dict(tp=int(tp.sum()), fp=int(fp.sum()), precision=round(tp.sum() / max(tp.sum() + fp.sum(), 1), 4),
                precision_ci=bs(tp, fp), precision_p2p_to_check=round(tp.sum() / max(tp.sum() + fpc.sum(), 1), 4),
                found=round(tp.sum() / n_pos, 4), false_alerts_per_fraud=round(fp.sum() / n_fr, 4),
                false_alerts_by_role={r: int((f & neg & (df.role == r).values).sum()) for r in NEGATIVE_ROLES})


def main():
    from multiprocessing import Pool
    t0 = time.time()
    jobs = [(n, sd) for n in CONFIGS for sd in WORLDS]
    with Pool(PROCS) as p:
        res = p.map(one, jobs, chunksize=1)
    out = dict(worlds=f"{WORLDS.start}-{WORLDS.stop - 1}", configs={k: {kk: list(vv) if isinstance(vv, tuple) else vv
               for kk, vv in v.items()} for k, v in CONFIGS.items()}, rules=R, results={})
    for name in CONFIGS:
        part = [r for r in res if r[0] == name]
        df = pd.concat([r[4] for r in part], ignore_index=True)
        n_pos = sum(r[2] for r in part); n_fr = sum(r[3] for r in part)
        pos, neg = (m.values for m in labels(df)); p2p = (df.role == "P2P").values
        r = {"n_pos": n_pos, "n_frauds": n_fr, "10k": metrics(df, (df.X >= 10_000).values, pos, neg, p2p, n_pos, n_fr)}
        for vis in ("V1", "V3"):
            g1, g2, g3, ch = D3.parts(df, D3.Rule3(**R[vis]), vis)
            for gn, f in (("G1", g1), ("G2", g2), ("G3", g3)):
                r[f"{vis} {gn}"] = metrics(df, f, pos, neg, p2p, n_pos, n_fr)
            r[f"{vis} G3 channels"] = {k: int((g3 & v & pos).sum()) for k, v in ch.items()}
        # found by scheme (involved accounts only)
        by = {}
        for t in sorted(df.typology.dropna().unique()):
            m = (df.typology == t).values
            npos_t = int((pos & m).sum())
            by[t] = dict(n_involved_traced_rows=npos_t,
                         **{k: round(int((f & pos & m).sum()) / max(npos_t, 1), 4) for k, f in
                            (("10k", (df.X >= 10_000).values),
                             ("V1 G2", D3.parts(df, D3.Rule3(**R["V1"]), "V1")[1]),
                             ("V3 G2", D3.parts(df, D3.Rule3(**R["V3"]), "V3")[1]))})
        r["found_by_scheme_rows"] = by
        out["results"][name] = r
        print(f"{name}: done ({time.time() - t0:.0f} s)", flush=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    json.dump(out, open(f"{OUT_DIR}/onecex.json", "w"), indent=1)
    print("saved", flush=True)


if __name__ == "__main__":
    main()
