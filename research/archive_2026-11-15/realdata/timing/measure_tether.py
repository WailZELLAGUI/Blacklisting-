"""Query (e) result: Tether USDT blacklist on Ethereum, events 2023-01-01 to 2023-12-31, transfers 2022-07-01 to 2024-06-30."""
import pandas as pd, numpy as np
d = pd.read_csv("e_tether_blacklist.csv")
print("blacklisted addresses:", len(d), "| with USDT received in the window:", d.first_in.notna().sum())
r = d[d.first_in.notna() & (d.cut_left == False)].copy()
print("used (first inflow not cut at window start):", len(r))
print("delay first inflow -> blacklist (days) quantiles 10/25/50/75/90:",
      r.delay_days.quantile([.1, .25, .5, .75, .9]).round(1).tolist())
bins = [-1e9, 0, 7, 30, 180, 1e9]; lab = ["before first inflow", "0-7 d", "8-30 d", "31-180 d", ">180 d"]
print(pd.cut(r.delay_days, bins, labels=lab).value_counts(normalize=True).reindex(lab).round(3).to_string())
print("addresses still receiving USDT after blacklist:", round((r.n_in_after > 0).mean(), 3),
      "| share of USDT received after:", round(r.in_after_usd.sum() / r.in_usd.sum(), 4))
x = r[r.in_before_usd > 0]
gone = (x.out_before_usd.fillna(0) / x.in_before_usd).clip(0, 1)
print("share already sent out before blacklist, per address: median", round(gone.median(), 3),
      "| weighted by amount:", round(x.out_before_usd.fillna(0).clip(upper=x.in_before_usd).sum() / x.in_before_usd.sum(), 3))
print("addresses that had sent nothing before blacklist:", round((x.out_before_usd.fillna(0) == 0).mean(), 3))
