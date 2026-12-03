"""Real-data test, step 2: follow seed money through the first receivers that are ordinary wallets (FIFO).

For each first receiver classed 'wallet' (not an exchange deposit address, not a service):
  - seed money arrives as exact transfers (query a), tagged with the seed;
  - other money is known per day (query b); it is placed at the start of its day, so it leaves first
    (FIFO then gives the lowest possible traced amount: a conservative choice);
  - outgoing transfers (query b) take the oldest money first.
Output: traced euros per (seed, wallet, next receiver), and the list of next receivers for query (c).
"""
from __future__ import annotations

from collections import deque

import numpy as np
import pandas as pd

from real_common import DAY, HERE, hot_wallets, label_class, labels, load_a, load_b, price_table, seeds_table

OUT = f"{HERE}/results"
MIN_TRACED = 80.0   # EUR traced into a next receiver to keep it (our G1 floor is 100 EUR; small margin)


def fifo_wallet(seed_in, day_in, outs):
    """seed_in: rows (t, eur, seed); day_in: rows (t_day, eur_total); outs: rows (t, eur, cp). Returns list of (seed, cp, t, eur)."""
    ev = []
    seed_by_day = seed_in.groupby(seed_in.t // DAY * DAY).eur.sum() if len(seed_in) else pd.Series(dtype=float)
    for t, e, s in seed_in[["t", "eur", "seed"]].itertuples(index=False):
        ev.append((t, 0, e, s))
    for t, e in day_in[["t", "eur"]].itertuples(index=False):
        rest = e - seed_by_day.get(t, 0.0)
        if rest > 1e-9:
            ev.append((t, 0, rest, None))
    for t, e, cp in outs[["t", "eur", "counterparty"]].itertuples(index=False):
        ev.append((t, 1, e, cp))
    ev.sort(key=lambda x: (x[0], x[1]))
    lots, res = deque(), []
    for t, kind, e, x in ev:
        if kind == 0:
            lots.append([e, x])
            continue
        amt = e
        while amt > 1e-9 and lots:
            lot = lots[0]
            take = min(lot[0], amt)
            if lot[1] is not None:
                res.append((lot[1], x, t, take))
            lot[0] -= take
            amt -= take
            if lot[0] <= 1e-9:
                lots.popleft()
    return res


def main():
    prices = price_table()
    seeds = seeds_table()
    comb = labels()
    hot = hot_wallets(comb)
    phish = set(seeds.index[seeds.kind == "phishing"])
    a_out, _ = load_a(prices)
    a_out = a_out[a_out.seed.isin(phish)]
    b_out, b_in = load_b(prices)
    cls = pd.read_csv(f"{OUT}/hop1_classes.csv", index_col=0)
    wallets = set(cls.index[cls.cls == "wallet"])
    a_w = a_out[a_out.counterparty.isin(wallets)]
    rows = []
    bo = dict(tuple(b_out[b_out.addr.isin(wallets)].groupby("addr")))
    bi = dict(tuple(b_in[b_in.addr.isin(wallets)].groupby("addr")))
    for w, sin in a_w.groupby("counterparty"):
        if w not in bo:
            continue
        for s, cp, t, e in fifo_wallet(sin, bi.get(w, pd.DataFrame(columns=["t", "eur"])), bo[w]):
            rows.append((s, w, cp, t, e))
    tr = pd.DataFrame(rows, columns=["seed", "via", "cp", "t", "eur"])
    allseeds = set(seeds.index)
    tr["cls"] = [label_class(a, comb, allseeds, hot) for a in tr.cp]
    hop1 = cls.cls.to_dict()
    tr.loc[tr.cls.eq("unknown") & tr.cp.isin(hop1), "cls"] = "hop1-" + tr.cp.map(hop1)
    tr.to_csv(f"{OUT}/hop2_traced_edges.csv", index=False)

    # money flow summary, hop 1 and hop 2 (EUR)
    a_out["cls"] = [label_class(a, comb, allseeds, hot) for a in a_out.counterparty]
    a_out.loc[a_out.cls.eq("unknown") & a_out.counterparty.isin(hop1), "cls"] = "hop1-" + a_out.counterparty.map(hop1)
    s1 = a_out.groupby("cls").eur.sum().sort_values(ascending=False)
    s2 = tr.groupby("cls").eur.sum().sort_values(ascending=False)
    pd.DataFrame({"hop1_eur": s1, "hop2_eur_via_wallets": s2}).fillna(0).round(0).to_csv(f"{OUT}/money_by_destination.csv")
    print("hop 1 (EUR):\n", s1.round(0))
    print("hop 2 via wallets (EUR):\n", s2.round(0))

    nxt = tr[tr.cls == "unknown"].groupby("cp").agg(eur=("eur", "sum"), n_seeds=("seed", "nunique"), n_via=("via", "nunique"))
    keep = nxt[nxt.eur >= MIN_TRACED].sort_values("eur", ascending=False)
    keep.to_csv(f"{OUT}/hop2_candidates.csv")
    print("next receivers (unknown):", len(nxt), " with >= EUR", MIN_TRACED, ":", len(keep), " traced EUR:", round(keep.eur.sum()))
    return tr, keep


if __name__ == "__main__":
    main()
