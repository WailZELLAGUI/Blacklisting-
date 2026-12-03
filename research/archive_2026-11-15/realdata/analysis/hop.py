"""Hop-1 classification and FIFO tracing through collectors (real data).
Money is valued in EUR at the daily price; FIFO runs on EUR across the five assets."""
import pandas as pd, numpy as np, heapq, collections
from common import *

HORIZON = 180 * 86400

def load():
    comb = labels(); s, hack, bad = seeds(); allseeds = set(s.index) - hack - bad
    a = pd.read_csv(BQ + 'results/a_seed_flows.csv')
    a = a[~a.seed.isin(hack | bad)].copy(); a['eur'] = to_eur(a)
    b = pd.read_csv(BQ + 'results/b_first_receivers.csv', low_memory=False)
    b = b[b.kind.isin(['out', 'in_day'])].copy(); b['eur'] = to_eur(b)
    return comb, s, hack, bad, allseeds, a, b

def classify_hop1(b, comb, allseeds, hack):
    bo = b[b.kind == 'out'].copy()
    bo['cat'] = bo.counterparty.map(lambda x: label_cat(x, comb, allseeds | hack))
    g = bo.pivot_table(index='addr', columns='cat', values='eur', aggfunc='sum', fill_value=0)
    g['out_eur'] = g.sum(axis=1)
    g['ex_eur'] = g['exchange'] if 'exchange' in g else 0
    g['ex_share'] = g.ex_eur / g.out_eur.where(g.out_eur > 0)
    nrows = bo.groupby('addr').n_rows.first()
    exn = bo[bo.cat == 'exchange'].assign(x=lambda d: d.counterparty.map(lambda c: exchange_name(c, comb))) \
            .groupby(['addr', 'x']).eur.sum().reset_index().sort_values('eur').drop_duplicates('addr', keep='last').set_index('addr').x
    role = pd.Series('holder', index=sorted(set(b.addr)))       # received, never sent (in window)
    role[g.index] = 'collector'
    role[g.index[g.ex_share >= 0.5]] = 'deposit'
    role[nrows.index[nrows > 1000]] = 'busy'
    return role, g, exn

def fifo(addr_events):
    """addr_events: list of (t, order, kind, eur, tag) ; kind 'in' (tag=seed or None) / 'out' (tag=receiver).
    Returns list of (receiver, seed, eur_tainted, t_out, t_in)."""
    q = collections.deque(); res = []
    for t, _, kind, eur, tag in sorted(addr_events, key=lambda e: (e[0], e[1])):
        if kind == 'in':
            q.append([eur, tag, t])
        else:
            need = eur
            while need > 1e-9 and q:
                lot = q[0]
                take = min(lot[0], need)
                if lot[1] is not None and t - lot[2] <= HORIZON:
                    res.append((tag, lot[1], take, t, lot[2]))
                lot[0] -= take; need -= take
                if lot[0] <= 1e-9: q.popleft()
    return res

def trace_collectors(a, b, role, rounds=4):
    """FIFO at every collector. Tainted inflows: seed money (exact times, query a) plus money traced
    from other collectors (previous round). Other money: daily totals from query b minus the tainted part."""
    o = a[a.kind == 'out']
    cols = set(role.index[role == 'collector'])
    seed_in = o[o.counterparty.isin(cols)][['counterparty', 'seed', 't', 'asset', 'amount', 'eur']]
    day_in = b[(b.kind == 'in_day') & b.addr.isin(cols)]
    outs = b[(b.kind == 'out') & b.addr.isin(cols)]
    out_ev = collections.defaultdict(list)
    for r in outs.itertuples():
        out_ev[r.addr].append((r.t, 2, 'out', r.eur, r.counterparty))
    day_tot = day_in.groupby(['addr', 't']).eur.sum()          # EUR received per collector and day
    prev = pd.DataFrame(columns=['collector', 'receiver', 'seed', 'eur', 't', 't_in'])
    for it in range(rounds):
        # tainted inflows: direct from seeds + from collectors (previous round)
        cc = prev[prev.receiver.isin(cols)]
        tin = pd.concat([seed_in.rename(columns={'counterparty': 'node'})[['node', 'seed', 't', 'eur']],
                         cc.rename(columns={'receiver': 'node'})[['node', 'seed', 't', 'eur']]])
        ev = collections.defaultdict(list)
        for r in tin.itertuples():
            ev[r.node].append((r.t, 1, 'in', r.eur, r.seed))
        taint_day = tin.assign(day=tin.t // 86400 * 86400).groupby(['node', 'day']).eur.sum()
        for (addr, day), tot in day_tot.items():
            clean = tot - taint_day.get((addr, day), 0.0)
            if clean > 0.01:
                ev[addr].append((day, 0, 'in', clean, None))
        rows = []
        for c in cols:
            e = ev.get(c, []) + out_ev.get(c, [])
            for recv, seed, eur, t_out, t_in in fifo(e):
                rows.append((c, recv, seed, eur, t_out, t_in))
        cur = pd.DataFrame(rows, columns=['collector', 'receiver', 'seed', 'eur', 't', 't_in'])
        print('  round', it + 1, 'traced out of collectors: %.2f M EUR' % (cur.eur.sum() / 1e6))
        if len(prev) and abs(cur.eur.sum() - prev.eur.sum()) < 1e-3 * cur.eur.sum():
            prev = cur; break
        prev = cur
    return prev

if __name__ == '__main__':
    comb, s, hack, bad, allseeds, a, b = load()
    role, g, exn = classify_hop1(b, comb, allseeds, hack)
    print(role.value_counts())
    o = a[a.kind == 'out']
    direct = o[o.counterparty.isin(role.index)].assign(role=lambda d: d.counterparty.map(role))
    print(direct.groupby('role').eur.sum().div(1e6).round(2), 'M EUR received directly from seeds')
    print('deposit addresses by exchange:', exn.reindex(role.index[role == 'deposit']).value_counts().head(12).to_dict())
    tr = trace_collectors(a, b, role)
    tr.to_csv(BQ + 'results/trace_collectors.csv', index=False)
    tr['cat'] = tr.receiver.map(lambda x: label_cat(x, comb, allseeds | hack))
    tr.loc[tr.receiver.isin(role.index) & (tr.cat == 'unknown'), 'cat'] = 'hop1:' + tr.receiver.map(role)
    print(tr.groupby('cat').eur.sum().div(1e6).round(2).sort_values(ascending=False), 'M EUR forwarded by collectors (tainted, FIFO)')
    h2 = tr[tr.cat == 'unknown'].groupby('receiver').agg(eur=('eur', 'sum'), nseeds=('seed', 'nunique'), ncol=('collector', 'nunique'))
    print('hop-2 unknown receivers', len(h2), '>=100 EUR', (h2.eur >= 100).sum(), '>=1000', (h2.eur >= 1000).sum())
    role.to_csv(BQ + 'results/hop1_roles.csv', header=['role'])
