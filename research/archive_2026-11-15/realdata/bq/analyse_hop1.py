"""Real-data test, step 1: exchange deposit addresses reached directly by phishing seeds (hop 1).

On-chain proxy of our rule (frozen rule of the second test, results2/D/rule.json):
  G1 = X >= 100 EUR AND (seed share >= 1% OR X >= min(10k, F))
  G2 = G1 AND (seed share >= 15% OR X >= min(10k, F)) AND concentration >= 0.5
       (pass-through inside the exchange, the dominant route and the victim test are not visible on-chain)
  G3 = G2 AND second seed (another seed paid >= 5% of its money and >= 100 EUR into the same account)
       (same person at another exchange and common destination are not visible on-chain)
  Baseline = X >= min(10k, F)  (our 10k rule)
Seed share = X / max(money the seed sent, money the seed received) over Jul 2022 - Feb 2023.
Concentration = seed money received within +-15 days of the first receipt / all money received in that window.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from real_common import DAY, HERE, hot_wallets, labels, load_a, load_b, price_table, seeds_table

RULE = dict(x_min=100.0, s_g1=0.01, s_g2=0.15, kappa=0.5, ms_floor=0.05, theta=10_000.0)
SERVICE_N = 1_000          # more than 1,000 transfers in or out in 12 months: a service, not a person
DEPOSIT_SHARE = 0.5        # at least half of what the address sent went to one exchange's hot wallets
OUT = f"{HERE}/results"


def classify_receivers(b_out, b_in, hot):
    o = b_out.copy()
    o["exch"] = o.counterparty.map(hot)
    tot = o.groupby("addr").eur.sum()
    by_ex = o[o.exch.notna()].groupby(["addr", "exch"]).eur.sum().reset_index()
    by_ex = by_ex.sort_values("eur", ascending=False).drop_duplicates("addr").set_index("addr")
    act = b_in.groupby("addr").n.sum().rename("n_in").to_frame()
    act = act.join(b_out.groupby("addr").n_rows.first().rename("out_rows"), how="outer").fillna(0)
    act = act.join(tot.rename("out_eur")).join(by_ex.rename(columns={"eur": "hot_eur"})).fillna({"out_eur": 0, "hot_eur": 0})
    act["hot_share"] = np.where(act.out_eur > 0, act.hot_eur / act.out_eur.where(act.out_eur > 0, 1), 0)
    act["cls"] = np.where(act.hot_share >= DEPOSIT_SHARE, "deposit",
                          np.where((act.n_in > SERVICE_N) | (act.out_rows > SERVICE_N), "service", "wallet"))
    act.loc[act.cls != "deposit", "exch"] = np.nan
    return act


def cases(a_out, b_in, seeds_tot, deposit_ids):
    """One row per (seed, deposit address)."""
    e = a_out[a_out.counterparty.isin(deposit_ids)]
    g = e.groupby(["seed", "counterparty"])
    c = g.agg(X=("eur", "sum"), t_first=("t", "min"), n_tx=("n", "sum")).reset_index().rename(columns={"counterparty": "aid"})
    # money received from the same seed within +-15 days of the first receipt
    e = e.merge(c[["seed", "aid", "t_first"]], left_on=["seed", "counterparty"], right_on=["seed", "aid"])
    win = e[(e.t - e.t_first).abs() <= 15 * DAY]
    c = c.merge(win.groupby(["seed", "aid"]).eur.sum().rename("x_win").reset_index(), on=["seed", "aid"], how="left")
    # all money received by the account in the same window (daily totals)
    bi = b_in[b_in.addr.isin(deposit_ids)][["addr", "t", "eur"]]
    inflow = []
    for aid, tf in zip(c.aid, c.t_first):
        d0 = (tf // DAY) * DAY
        sub = bi[(bi.addr == aid) & (bi.t >= d0 - 15 * DAY) & (bi.t <= d0 + 15 * DAY)]
        inflow.append(sub.eur.sum())
    c["inflow"] = inflow
    c["kappa"] = np.clip(c.x_win / np.maximum(c.inflow, c.x_win).clip(lower=1e-9), 0, 1)
    c = c.merge(seeds_tot, left_on="seed", right_index=True, how="left")
    c["sigma"] = c.X / c.out2
    return c


def grade(c, r=RULE):
    theta = np.minimum(r["theta"], c.F)
    big = c.X >= theta
    c["B0"] = big
    c["G1"] = (c.X >= r["x_min"]) & ((c.sigma >= r["s_g1"]) | big)
    c["G2"] = c.G1 & ((c.sigma >= r["s_g2"]) | big) & (c.kappa >= r["kappa"])
    q = c[(c.sigma >= r["ms_floor"]) & (c.X >= r["x_min"])]
    ms = q.groupby("aid").seed.nunique()
    c["ms"] = c.aid.map(ms).fillna(0).astype(int)
    c["G3"] = c.G2 & (c.ms >= 2)
    c["grade"] = c.G1.astype(int) + c.G2.astype(int) + c.G3.astype(int)
    return c


def main():
    prices = price_table()
    seeds = seeds_table()
    comb = labels()
    hot = hot_wallets(comb)
    a_out, a_in = load_a(prices)
    phish = set(seeds.index[seeds.kind == "phishing"])
    a_out = a_out[a_out.seed.isin(phish)]
    a_in = a_in[a_in.seed.isin(phish)]
    tot = pd.DataFrame({"out": a_out.groupby("seed").eur.sum(), "inn": a_in.groupby("seed").eur.sum()}).fillna(0)
    tot["out2"] = tot[["out", "inn"]].max(axis=1)
    tot["F"] = tot.out2                     # known fraud total: what the seed visibly handled
    b_out, b_in = load_b(prices)
    act = classify_receivers(b_out, b_in, hot)
    act.to_csv(f"{OUT}/hop1_classes.csv")
    dep = set(act.index[act.cls == "deposit"])
    c = grade(cases(a_out, b_in, tot[["out2", "F"]], dep))
    c["exch"] = c.aid.map(act.exch)
    c.to_csv(f"{OUT}/hop1_cases.csv", index=False)

    acc = c.groupby("aid").agg(exch=("exch", "first"), X=("X", "sum"), n_seeds=("seed", "nunique"),
                               grade=("grade", "max"), B0=("B0", "any"), kappa_max=("kappa", "max"),
                               sigma_max=("sigma", "max"), t0=("t_first", "min"))
    acc.to_csv(f"{OUT}/hop1_accounts.csv")

    # ---------- prospective check: grade at first sight vs. a different seed paying the account later
    first = c.sort_values("t_first").groupby("aid").head(1).set_index("aid")
    later = []
    for aid, row in first.iterrows():
        others = c[(c.aid == aid) & (c.seed != row.seed) & (c.X >= RULE["x_min"])]
        later.append(bool((others.t_first > row.t_first + 15 * DAY).any()))
    first["later_seed"] = later
    first["first_grade"] = np.where(first.G2, "G2", np.where(first.G1, "G1 only", "below G1"))
    first.to_csv(f"{OUT}/hop1_first_sight.csv")

    print("receiver classes:", act.cls.value_counts().to_dict())
    print("deposit accounts by exchange:", act[act.cls == "deposit"].exch.value_counts().to_dict())
    print("cases", len(c), "accounts", acc.shape[0])
    print("accounts by grade:", acc.grade.value_counts().sort_index().to_dict(), " B0:", int(acc.B0.sum()))
    print(pd.crosstab(acc.grade, acc.B0))
    print("money into deposit accounts (EUR):", round(acc.X.sum()), " in G2+ accounts:", round(acc[acc.grade >= 2].X.sum()),
          " in B0 accounts:", round(acc[acc.B0].X.sum()))
    print(first.groupby("first_grade").later_seed.agg(["size", "sum", "mean"]))
    print(first.groupby("B0").later_seed.agg(["size", "sum", "mean"]))
    return act, c, acc, first


if __name__ == "__main__":
    main()
