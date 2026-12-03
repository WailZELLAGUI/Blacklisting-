"""What if the fraudster sends only a small share of his loot to his own account?"""
import pickle, pandas as pd
from detectors import b0, b1, grades
from features import world_tables
from sim import Config
params = pickle.load(open("results/params.pkl", "rb"))
rows = []
for busy in (False, True):
    for F in (20_000, 200_000):
        for share in (0.5, 0.2, 0.1, 0.05, 0.02, 0.01, 0.005):
            cfg = Config(typologies=("T1",), n_seeds=25, F_fixed=float(F), self_share=share, self_busy=busy)
            df = world_tables(cfg, [hash((busy, F, share, i)) % 2**31 for i in range(2)])
            m = df.role == "SELF"
            g = grades(df, params["V3"], "V3")
            rows.append(dict(account="busy" if busy else "quiet", F=F, share=share, amount=F*share,
                             tiers_G2=float((g[m] >= 2).mean()), rule_10k=float(b1(df)[m].mean()),
                             kappa_median=float(df.kappa[m].median())))
out = pd.DataFrame(rows)
out.to_csv("results/exp_self_share.csv", index=False)
print(out.round(3).to_string())
