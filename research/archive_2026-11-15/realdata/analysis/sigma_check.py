"""Where does the G2 share threshold (sigma_2 = 15 % or 20 %) cut on real data? (14 Nov 2026)
Real pairs (seed, deposit address) of query (c), on-chain only (results/real_candidates.csv): seed share
sigma2 = X / money sent by the seed. Compared with the simulator's involved and innocent accounts (test worlds,
early-warning timing, end of horizon). No labels on real data: the 'paid again' proxy of the rolling check is used."""
import sys, json
import numpy as np, pandas as pd
sys.path.insert(0, ".")
R = "realdata/bq/results"
cd = pd.read_csv(f"{R}/real_candidates.csv")
out = {}
s = cd.sigma2
out["real_pairs"] = len(cd)
bins = [0, 0.01, 0.05, 0.10, 0.15, 0.20, 0.30, 0.50, 1.01]
lab = ["<1%", "1-5%", "5-10%", "10-15%", "15-20%", "20-30%", "30-50%", ">=50%"]
cut = pd.cut(s, bins, right=False, labels=lab)
out["real_share_of_pairs"] = (cut.value_counts(normalize=True).reindex(lab).round(3)).to_dict()
out["real_pairs_ge15"], out["real_pairs_ge20"] = int((s >= .15).sum()), int((s >= .20).sum())
out["real_pairs_15_20"] = int(((s >= .15) & (s < .20)).sum())
# accounts per seed and the share of the largest account
per = cd.groupby("seed").agg(n=("da", "nunique"), top=("sigma2", "max"), tot=("sigma2", "sum"))
out["real_deposit_accounts_per_seed"] = {"median": float(per.n.median()), "p75": float(per.n.quantile(.75)), "p90": float(per.n.quantile(.9)),
                                         "share_of_seeds_with_1": round(float((per.n == 1).mean()), 3)}
out["real_share_of_all_seed_money_reaching_deposits_median"] = round(float(per.tot.median()), 4)
# concentration inside each band
out["real_median_kappa_by_band"] = cd.groupby(cut, observed=False).kappa2.median().round(2).to_dict()
# proxy: paid again by a blacklisted seed in the next 90 days, by the account's best share
best = cd.groupby("da").sigma2.max()
rc = pd.read_csv(f"{R}/real_rolling_check2.csv")
rc["best_share"] = rc.da.map(best)
rc["band"] = pd.cut(rc.best_share, [0, 0.01, 0.05, 0.15, 0.20, 1.01], right=False, labels=["<1%", "1-5%", "5-15%", "15-20%", ">=20%"])
rng = np.random.default_rng(0)
def boot(x):
    x = x.values.astype(float)
    if len(x) == 0: return None
    b = [rng.choice(x, len(x)).mean() for _ in range(2000)]
    return [round(float(x.mean()), 3), round(float(np.percentile(b, 2.5)), 3), round(float(np.percentile(b, 97.5)), 3), int(len(x))]
out["real_paid_again_90d_by_share_band"] = {str(k): boot(g.either) for k, g in rc.groupby("band", observed=False)}
# simulator: same bands for involved / innocent accounts (test worlds, alert timing, end)
import experiments9 as E9
from detectors import labels
t = E9.table("alert", None); pos, neg = labels(t)
sig = t.X_V1 / t.out2           # one exchange's own view, as on-chain
sim = {}
for name, m in (("involved", pos), ("innocent", neg)):
    c = pd.cut(sig[m & (t.X >= 100)], bins, right=False, labels=lab)
    sim[name] = c.value_counts(normalize=True).reindex(lab).round(3).to_dict()
out["sim_share_bands_(X>=100)"] = sim
bandsim = pd.cut(sig, bins, right=False, labels=lab)
d = pd.DataFrame(dict(b=bandsim, pos=pos.values, neg=neg.values))[(t.X >= 100).values & (pos | neg).values]
out["sim_share_involved_by_band"] = d.groupby("b", observed=False).pos.mean().round(3).to_dict()
json.dump(out, open("realdata/out/sigma_check.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
