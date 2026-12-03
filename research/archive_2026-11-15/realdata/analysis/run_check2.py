import pickle, pandas as pd, numpy as np
from grades_real import *
D = pickle.load(open('/tmp/D.pkl', 'rb'))
rows = []
for c in ('2022-09-01', '2022-10-01', '2022-11-01', '2022-12-01'):
    t0 = int(pd.Timestamp(c).timestamp()); t1 = t0 + 90 * DAY
    cd = grade(candidates(D, t_end=t0))
    acc = cd.groupby('da').agg(grade=('grade', 'max'), rule10k=('rule10k', 'max'), X=('X', 'sum'))
    linked = cd.groupby('da').seed.apply(set)
    fut = D['rec'][(D['rec'].t >= t0) & (D['rec'].t < t1) & D['rec'].da.isin(acc.index)]
    same = np.array([s in linked.get(d, set()) for s, d in zip(fut.seed, fut.da)])
    gs = fut[same].groupby('da').eur.sum(); gn = fut[~same].groupby('da').eur.sum()
    acc['same'] = acc.index.map(gs).fillna(0) >= 100
    acc['new'] = acc.index.map(gn).fillna(0) >= 100
    acc['either'] = acc.same | acc.new
    acc['cutoff'] = c
    rows.append(acc.reset_index())
rc = pd.concat(rows, ignore_index=True)
rc.to_csv(BQ + 'results/real_rolling_check2.csv', index=False)
rng = np.random.default_rng(0)
das = rc.da.unique(); idx = {d: np.where(rc.da.values == d)[0] for d in das}
boots = [np.concatenate([idx[d] for d in rng.choice(das, len(das))]) for _ in range(2000)]
groups = {'all': rc.grade >= 0, 'grade 0': rc.grade == 0, 'G1': rc.grade >= 1, 'G2': rc.grade >= 2, 'G3': rc.grade >= 3,
          '10k rule': rc.rule10k, 'G2 not 10k': (rc.grade >= 2) & ~rc.rule10k}
out = []
for name, m in groups.items():
    r = dict(group=name, cases=int(m.sum()), accounts=rc[m].da.nunique())
    for y in ('same', 'new', 'either'):
        v = rc[y].values; mm = m.values
        r[y] = v[mm].mean()
        bs = [v[ii][mm[ii]].mean() if mm[ii].any() else np.nan for ii in boots]
        r[y + '_lo'], r[y + '_hi'] = np.nanpercentile(bs, [2.5, 97.5])
    out.append(r)
sm = pd.DataFrame(out); sm.to_csv(BQ + 'results/real_rolling_summary2.csv', index=False)
pd.set_option('display.width', 220)
print(sm.round(3).to_string())
