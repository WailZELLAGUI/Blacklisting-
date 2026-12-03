"""Revision 4 with sigma_2 = 20 % (the only value outside the robust zone of experiments17c), on the test worlds of experiments17/17c."""
import pandas as pd, pickle, json
from dataclasses import replace
import detectors2 as D2, experiments17 as E17
from detectors import labels, b0
Z = pd.read_csv("results8/zone_robust.csv")
m = Z[(Z.sigma == 0.2) & (Z.kappa == 0.5) & (Z.pi == 0.9) & (Z.delta == 24) & (Z["mode"] == "OR") & (Z.sigma_dom == 0.1) & (~Z.amount_route)]
print("rev4 with sigma_2 = 20 % in robust zone:", len(m) == 1)
rev4 = replace(pickle.load(open("results3/rules.pkl", "rb"))["rev2"]["V3"], whole_fraud=False)
r20 = replace(rev4, sigma=0.2)
out = {}
for cs in (0.30, 0.50, 0.86):
    c = E17.CFG.with_(cex_share=cs); tg = "test" if cs == 0.5 else f"test_cex{cs}"
    te = E17.table(c, E17.TEST, None, tg); n_all = int(labels(te)[0].sum())
    for lab, off in (("tau+7", 7), ("tau+30", 30), ("tau+90", 90), ("end", None)):
        if cs != 0.5 and off not in (90, None): continue
        t = E17.table(c, E17.TEST, off, tg)
        for nm, rr in (("rev4 (sigma 15 %)", rev4), ("rev4, sigma 20 %", r20)):
            g = D2.grades(t, rr, "V3")
            for k, gg in (("G2+", g >= 2), ("G3", g >= 3)):
                out[f"cex {cs} | {lab} | {nm} | {k}"] = {m_: round(v, 4) for m_, v in E17.score(t, gg, n_all).items()}
        out[f"cex {cs} | {lab} | 10k rule"] = {m_: round(v, 4) for m_, v in E17.score(t, b0(t), n_all).items()}
json.dump(out, open("results8/rev4_sigma20.json", "w"), indent=1)
for k, v in out.items(): print(k, v["precision"], v["found"], v["false_alerts_per_fraud"])
