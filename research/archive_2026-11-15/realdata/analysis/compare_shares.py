"""Like-for-like comparison of how a fraud's money spreads over exchange accounts: real (BigQuery pairs) vs simulator.
Only pairs with X >= EUR 100. Per seed: number of accounts, largest share, sum of shares; per pair: share."""
import sys, json
import numpy as np, pandas as pd

def real_stats():
    cd = pd.read_csv("realdata/bq/results/real_candidates.csv")
    cd = cd[cd.X >= 100]
    return stats(cd.assign(fid=cd.seed, share=cd.sigma2))

def stats(d):
    per = d.groupby("fid").agg(n=("share", "size"), top=("share", "max"), tot=("share", "sum"))
    q = lambda x, ps=(.1, .25, .5, .75, .9): [round(float(v), 4) for v in np.quantile(x, ps)]
    return dict(seeds=int(len(per)), pairs=int(len(d)),
                accounts_per_seed_q=q(per.n), share_one_account=round(float((per.n == 1).mean()), 3),
                top_share_q=q(per.top), total_share_q=q(per.tot), pair_share_q=q(d.share),
                pair_share_ge30=round(float((d.share >= .3).mean()), 3), top_share_ge50=round(float((per.top >= .5).mean()), 3))

def sim_stats(t):
    d = t[t.X >= 100]
    return stats(d.assign(fid=list(zip(d.world, d.seed)), share=d.X_V1 / d.out2))

if __name__ == "__main__":
    import experiments9 as E9
    out = dict(real=real_stats(), sim_current=sim_stats(E9.table("alert", None)))
    json.dump(out, open("realdata/out/compare_shares.json", "w"), indent=1)
    print(json.dumps(out, indent=1))
