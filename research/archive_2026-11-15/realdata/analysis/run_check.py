import pickle, pandas as pd, numpy as np
from grades_real import *
D = build()
pickle.dump(D, open('/tmp/D.pkl', 'wb'))
rc = rolling_check(D)
rc.to_csv(BQ + 'results/real_rolling_check.csv', index=False)
sm = summarise(rc)
sm.to_csv(BQ + 'results/real_rolling_summary.csv', index=False)
pd.set_option('display.width', 200)
print(sm.round(3).to_string())
print(rc.groupby('cutoff').agg(n=('da', 'size'), g1=('grade', lambda g: (g >= 1).sum()), g2=('grade', lambda g: (g >= 2).sum()), g3=('grade', lambda g: (g >= 3).sum()), r10=('rule10k', 'sum'), new=('new', 'sum')))
