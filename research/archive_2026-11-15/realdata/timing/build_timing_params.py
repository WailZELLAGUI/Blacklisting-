"""Measured timing for the simulator (blacklist_model = "alert" / "freeze").

alert  : ScamSniffer seeds (measure_tau.py). For each seed with at least one traced deposit account:
         delay = listing day - first inflow (days); lags = first traced arrival at each of its deposit
         accounts - first inflow (days). Drawn together, so the link between how fast a seed is listed and
         how fast it pays out is kept.
freeze : Tether USDT blacklist (query e, measure_tether.py), addresses that had sent USDT before the freeze:
         delay = blacklist - first USDT inflow (days); out_span = last USDT sent before the freeze - first
         inflow (days). Deposit accounts are not traced for Tether, so the order of the pay-outs inside that
         window is taken from an alert seed (its lags rescaled to [0, out_span]).
         The other addresses (nothing sent before the freeze) kept their money: no pay-out to model.
"""
import json, pandas as pd
DAY = 86400
d = pd.read_csv("delay_per_seed.csv", index_col=0)
c = pd.read_csv("arrival_vs_tau.csv")
c = c.merge(d[["t_in0"]], left_on="seed", right_index=True)
c["lag_d"] = (c.t_first - c.t_in0) / DAY
alert = [dict(delay=round(float(d.loc[s, "delay_d"]), 3), lags=[round(float(x), 3) for x in g.lag_d.clip(lower=0)])
         for s, g in c.groupby("seed")]
t = pd.read_csv("e_tether_blacklist.csv")
t = t[t.first_in.notna() & (t.cut_left == False)]
t = t[t.out_before_usd.fillna(0) > 0]
span = ((pd.to_datetime(t.last_out_before) - pd.to_datetime(t.first_in)).dt.total_seconds() / DAY).clip(lower=0)
freeze = [dict(delay=round(float(a), 3), out_span=round(float(b), 3)) for a, b in zip(t.delay_days, span)]
out = dict(source="realdata/timing: ScamSniffer seeds 2022-07..2023-02 (alert), Tether USDT blacklist 2023 (freeze)",
           alert=alert, freeze=freeze)
json.dump(out, open("../out/timing_params.json", "w"))
print("alert seeds:", len(alert), "pairs:", sum(len(a["lags"]) for a in alert), "| freeze cases:", len(freeze))
print("freeze delay / out_span medians:", pd.Series([f["delay"] for f in freeze]).median(), pd.Series([f["out_span"] for f in freeze]).median())
print("lag quantiles (days):", c.lag_d.clip(lower=0).quantile([.1, .5, .9]).round(1).tolist())
