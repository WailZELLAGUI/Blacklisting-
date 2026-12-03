"""Fraudster +1 on real Ethereum data: candidates (exchange deposit addresses), on-chain grades, €10k rule,
and a check over time. The frozen rule of the second test (results2/D/rule.json) is used as is; the parts an
exchange sees only inside its own books (pass-through in 24 h, same person at another exchange, common
destination of withdrawals, victim status) cannot be observed on-chain and are left out."""
import json, collections
import pandas as pd, numpy as np
from common import *
from hop import load, classify_hop1

import os
# frozen rule: results2/D/rule.json (revision 2) by default; FP1_RULE=results9/rule_rev5.json for revision 5 (14 Nov 2026)
RULE = json.load(open(os.environ.get('FP1_RULE', '/home/claude/fraudster_plus1/results2/D/rule.json')))
T0 = int(pd.Timestamp('2023-03-01').timestamp())          # end of the seed window: grades use receipts before T0
T_CHECK = int(pd.Timestamp('2023-03-15').timestamp())     # check over time: events from T_CHECK to 2024-02-29
DAY = 86400; W = 15 * DAY

def classify(out_rows, comb, allseeds, hack):
    bo = out_rows.copy()
    bo['cat'] = bo.counterparty.map(lambda x: label_cat(x, comb, allseeds | hack))
    g = bo.pivot_table(index='addr', columns='cat', values='eur', aggfunc='sum', fill_value=0)
    g['out_eur'] = g.sum(axis=1)
    ex = g['exchange'] if 'exchange' in g else 0
    share = ex / g.out_eur.where(g.out_eur > 0)
    nrows = bo.groupby('addr').n_rows.first()
    exn = bo[bo.cat == 'exchange'].assign(x=lambda d: d.counterparty.map(lambda c: exchange_name(c, comb))) \
            .groupby(['addr', 'x']).eur.sum().reset_index().sort_values('eur').drop_duplicates('addr', keep='last').set_index('addr').x
    role = pd.Series('forwarder', index=g.index)
    role[share >= 0.5] = 'deposit'
    role[nrows.reindex(g.index).fillna(0) > 1000] = 'busy'
    return role, exn

def build():
    comb, s, hack, bad, allseeds, a, b = load()
    role1 = pd.read_csv(BQ + 'results/hop1_roles.csv', index_col=0).role
    _, _, exn1 = classify_hop1(b, comb, allseeds, hack)
    tr = pd.read_csv(BQ + 'results/trace_collectors.csv')
    c = pd.read_csv(BQ + 'results/c_second_receivers.csv', low_memory=False); c['eur'] = to_eur(c)
    r2 = set(pd.read_csv(BQ + 'hop2_recipients.csv').address)
    role2, exn2 = classify(c[(c.kind == 'out') & c.addr.isin(r2)], comb, allseeds, hack)
    role2 = role2.reindex(sorted(r2)).fillna('holder')
    da1 = set(role1.index[role1 == 'deposit']); da2 = set(role2.index[role2 == 'deposit'])
    DA = da1 | da2
    exn = pd.concat([exn1.reindex(sorted(da1)), exn2.reindex(sorted(da2))])
    # fraud receipts at deposit addresses: direct from a seed (query a) or traced through forwarders (FIFO)
    o = a[a.kind == 'out']
    d1 = o[o.counterparty.isin(DA)].rename(columns={'counterparty': 'da'})[['seed', 'da', 'eur', 't']].assign(path='direct')
    d2 = tr[tr.receiver.isin(DA)].rename(columns={'receiver': 'da'})[['seed', 'da', 'eur', 't', 'collector']].rename(columns={'collector': 'path'})
    rec = pd.concat([d1, d2], ignore_index=True)
    # seed totals (known fraud total F = max(money sent, money received))
    seed_out = o.groupby('seed').eur.sum()
    seed_in = a[a.kind == 'in_total'].groupby('seed').eur.sum()
    F = pd.concat([seed_out, seed_in], axis=1).fillna(0).max(axis=1)
    inc = c[(c.kind == 'in_day') & c.addr.isin(DA)].groupby(['addr', 't']).eur.sum()
    ins = c[c.kind == 'in_seed'].copy()
    return dict(comb=comb, s=s, role1=role1, role2=role2, da1=da1, da2=da2, exn=exn, rec=rec, F=F,
                seed_out=seed_out, inc=inc, ins=ins, a=a, c=c)

def candidates(D, t_end=T0):
    rec = D['rec'][D['rec'].t < t_end]
    g = rec.groupby(['seed', 'da'])
    cd = g.agg(X=('eur', 'sum'), t_first=('t', 'min'), t_last=('t', 'max'), n_paths=('path', 'nunique')).reset_index()
    cd['F'] = cd.seed.map(D['F'])
    cd['sigma2'] = cd.X / cd.F
    cd['hop'] = np.where(cd.da.isin(D['da1']), 1, 2)
    cd['exchange'] = cd.da.map(D['exn'])
    # concentration: fraud money (all seeds) / all money received, same window [t_first - 15 d, t_last + 15 d]
    fr = rec.assign(day=rec.t // DAY * DAY).groupby(['da', 'day']).eur.sum()
    inc = D['inc']
    kap = []
    for r in cd.itertuples():
        lo = (r.t_first - W) // DAY * DAY; hi = (r.t_last + W) // DAY * DAY
        try: f = fr.loc[r.da].loc[lo:hi].sum()
        except KeyError: f = 0.0
        try: i = inc.loc[r.da].loc[lo:hi].sum()
        except KeyError: i = 0.0
        kap.append(min(f / i, 1.0) if i > 0 else np.nan)
    cd['kappa2'] = kap
    # second seed: other seeds that each paid >= 5 % of their money (and >= 100 EUR) to the same deposit address
    big = cd[(cd.sigma2 >= RULE['ms_floor']) & (cd.X >= RULE['x_min'])]
    cd['ms_5'] = cd.da.map(big.groupby('da').seed.nunique()).fillna(0).astype(int)
    return cd

def grade(cd):
    r = RULE
    theta = (cd.X >= np.minimum(10_000, cd.F)) if RULE.get('whole_fraud', True) else (cd.X >= 10_000)
    x_ok = cd.X >= r['x_min']
    g1 = x_ok & ((cd.sigma2 >= r['sigma_g1']) | theta)
    share2 = (cd.sigma2 >= r['sigma']) | theta
    beh = cd.kappa2.fillna(0) >= r['kappa']             # pass-through in 24 h: not visible on-chain
    g2 = g1 & share2 & beh
    g3 = g2 & (cd.ms_5 >= 2)                              # same person / common destination: not visible on-chain
    cd['grade'] = g1.astype(int) + g2.astype(int) + g3.astype(int)
    cd['rule10k'] = cd.X >= 10_000
    return cd

def check_over_time(D, cd):
    """For each deposit address: does a blacklisted address it was not linked to before T0 pay it directly
    between T_CHECK and 2024-02-29? (also: any blacklisted address, linked or not)."""
    ins = D['ins']
    later = ins[ins.t >= T_CHECK]
    linked = cd.groupby('da').seed.apply(set)
    new_seed = later.groupby('addr').counterparty.apply(set)
    acc = pd.DataFrame(index=sorted(set(cd.da)))
    acc['later_any'] = acc.index.isin(later.addr)
    acc['later_new'] = [len(new_seed.get(d, set()) - linked.get(d, set())) > 0 for d in acc.index]
    acc['later_new_eur'] = [later[(later.addr == d) & ~later.counterparty.isin(linked.get(d, set()))].eur.sum() for d in acc.index]
    return acc

if __name__ == '__main__':
    D = build()
    print('hop-2 roles', D['role2'].value_counts().to_dict())
    print('deposit addresses: hop1', len(D['da1']), 'hop2', len(D['da2']))
    cd = grade(candidates(D))
    cd.to_csv(BQ + 'results/real_candidates.csv', index=False)
    acc = cd.groupby('da').agg(grade=('grade', 'max'), rule10k=('rule10k', 'max'), X=('X', 'sum'), hop=('hop', 'min'),
                               exchange=('exchange', 'first'), nseeds=('seed', 'nunique'), kappa=('kappa2', 'max'))
    acc = acc.join(check_over_time(D, cd))
    acc.to_csv(BQ + 'results/real_accounts.csv')
    print(acc.grade.value_counts().sort_index(), acc.rule10k.sum())
    print(acc.groupby('grade')[['later_any', 'later_new']].mean().round(3), acc[['later_any', 'later_new']].mean().round(3))
    print(acc.groupby('rule10k')[['later_any', 'later_new']].mean().round(3))

def rolling_check(D, cutoffs=('2022-09-01', '2022-10-01', '2022-11-01', '2022-12-01'), follow_days=90):
    """Grade with what is known before each cutoff; then look at the next `follow_days`: does a blacklisted
    seed NOT linked to this deposit address before the cutoff send it money (directly or through forwarders)?"""
    rows = []
    for c in cutoffs:
        t0 = int(pd.Timestamp(c).timestamp()); t1 = t0 + follow_days * DAY
        cd = grade(candidates(D, t_end=t0))
        acc = cd.groupby('da').agg(grade=('grade', 'max'), rule10k=('rule10k', 'max'), X=('X', 'sum'),
                                   kappa=('kappa2', 'max'), hop=('hop', 'min'), exchange=('exchange', 'first'))
        linked = cd.groupby('da').seed.apply(set)
        fut = D['rec'][(D['rec'].t >= t0) & (D['rec'].t < t1)]
        fut = fut[fut.da.isin(acc.index)]
        fut = fut[[s not in linked.get(d, set()) for s, d in zip(fut.seed, fut.da)]]
        g = fut.groupby('da').agg(new_eur=('eur', 'sum'), new_seeds=('seed', 'nunique'))
        acc = acc.join(g).fillna({'new_eur': 0, 'new_seeds': 0})
        acc['new'] = (acc.new_eur >= 100)
        acc['cutoff'] = c
        rows.append(acc.reset_index())
    return pd.concat(rows, ignore_index=True)

def summarise(rc, n_boot=2000, seed=0):
    rng = np.random.default_rng(seed)
    groups = {'all deposit addresses': rc.grade >= 0, 'G1': rc.grade >= 1, 'G2': rc.grade >= 2, 'G3': rc.grade >= 3,
              'not G1 (grade 0)': rc.grade == 0, 'EUR 10k rule': rc.rule10k, 'G2 and not 10k': (rc.grade >= 2) & ~rc.rule10k}
    das = rc.da.unique(); idx = {d: np.where(rc.da.values == d)[0] for d in das}
    out = []
    for name, m in groups.items():
        sub = rc[m]
        k = int(sub.new.sum()); n = len(sub)
        rate = k / n if n else np.nan
        bs = []
        for _ in range(n_boot):
            pick = rng.choice(das, len(das))
            ii = np.concatenate([idx[d] for d in pick])
            mm = m.values[ii]; nn = mm.sum()
            bs.append(rc.new.values[ii][mm].sum() / nn if nn else np.nan)
        lo, hi = np.nanpercentile(bs, [2.5, 97.5])
        out.append(dict(group=name, cases=n, accounts=sub.da.nunique(), paid_by_new_seed=k, rate=rate, ci_lo=lo, ci_hi=hi))
    return pd.DataFrame(out)
