import sys, time, collections, numpy as np
sys.path.insert(0, '/home/user/Blacklisting-/py')
from configs import TEST3_CFG
from sim import generate_world
cfg = TEST3_CFG.with_(blacklist_model="alert", horizon_days=365.0, budget_cap="all", streams="paired")
rows=[]
for sd in range(int(sys.argv[1]), int(sys.argv[2])):
    t=time.time(); w = generate_world(cfg, np.random.default_rng(sd))
    kinds=collections.Counter(e[3] for evs in w.events.values() for e in evs)
    n_acc=len(w.accounts); n_pairs=len(w.truth)
    roles=collections.Counter(w.truth.values())
    rows.append((sd,n_acc,sum(kinds.values()),dict(kinds),n_pairs,dict(roles),round(time.time()-t,1)))
    print(rows[-1], flush=True)
