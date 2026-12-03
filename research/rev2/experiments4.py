"""Second test, part 2: sweeps and attack scenarios with the frozen rule of revision 2.

Run after `python3 experiments3.py D`.   Outputs: results2/D/sweeps.csv, results2/D/scenarios_*.csv
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict

import numpy as np
import pandas as pd

import detectors2 as D2
from detectors import b0, labels, score
from experiments3 import TEST_CFG, tables, outcome, plus2_eval

OUT = "results2/D"
RULE = D2.Rule(**json.load(open(f"{OUT}/rule.json")))
SWEEP_SEEDS = list(range(6000, 6010))
SCEN_SEEDS = list(range(6100, 6105))


def run(cfg, seeds, timeline=False):
    df, p2 = tables(cfg, seeds, timeline)
    return D2.add_ms_columns(df), p2


def summary(df):
    o = outcome(df, RULE, "V3")
    s0 = score(df, b0(df))
    return dict(precision=o["precision"], recall=o["recall"], value_recall=o["value_recall"],
                g3_precision=o["g3_precision"], g3_recall=o["g3_recall"], unmask_g2=o["unmask_g2"],
                helpers_g2=o["helpers_g2"], b0_precision=s0["precision"], b0_recall=s0["recall"])


def sweeps():
    plan = [
        ("mule_tail_max_h", [168.0, 720.0], 168.0),
        ("p_self_busy", [0.0, 0.5, 1.0], 0.5),
        ("p_new_mule_account", [0.1, 0.25, 0.5], 0.25),
        ("p_inducement", [0.1, 0.17, 0.3, 0.5], 0.17),
        ("cex_share", [0.15, 0.3, 0.5, 0.8], 0.3),
        ("p_second_key_match", [0.5, 0.8, 0.95], 0.95),
        ("F_median", [5_000.0, 15_000.0, 30_000.0, 50_000.0, 150_000.0], 30_000.0),
        ("p_cluster_miss", [0.0, 0.3, 0.6], 0.3),
        ("p_mule_crypto_exit", [0.25, 0.5, 0.75], 0.5),
        ("legit_rate_scale", [1.5, 3.0, 6.0], 1.5),
        ("p_victim_pays_from_account", [0.3, 0.7, 1.0], 0.7),
        ("p_doc", [0.0, 0.2, 0.5], 0.2),
    ]
    rows = []
    for field, vals, main_val in plan:
        for v in vals:
            df, _ = run(TEST_CFG.with_(**{field: v}), SWEEP_SEEDS)
            rows.append(dict(parameter=field, value=v, is_main=(v == main_val), **summary(df)))
            print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(f"{OUT}/sweeps.csv", index=False)


def rates(df, role, rule=RULE):
    g = D2.grades(df, rule, "V3")
    m = df.role == role
    if not m.any():
        return {}
    rep_g3 = (g >= 2) & (df.n_months >= 2)
    rep_route = D2.grades(df, D2.Rule(**{**asdict(rule), "rep_route": True}), "V3") >= 2
    return dict(n=int(m.sum()), G1=float((g[m] >= 1).mean()), G2=float((g[m] >= 2).mean()),
                G3=float((g[m] >= 3).mean()), rule_10k=float(b0(df)[m].mean()),
                if_repetition_were_G3_clue=float(rep_g3[m].mean()),
                if_repetition_opened_G2=float(rep_route[m].mean()))


def scenarios():
    base = TEST_CFG.with_(p_bait=0.0, p_landlord=0.0, p_salary=0.0, p_plus2=0.0, p_framing=0.0)
    out = []
    # framing: share of the loot sent to an innocent account
    for share in (0.02, 0.05, 0.15, 0.30):
        df, _ = run(base.with_(p_framing=1.0, framing_share=(share, share)), SCEN_SEEDS)
        out.append(dict(scenario="framing", setting=share, **rates(df, "FRAMED")))
    # bait payments to innocents, rent to a landlord, salaries to paid helpers
    df, _ = run(base.with_(p_bait=1.0), SCEN_SEEDS)
    out.append(dict(scenario="bait (EUR 100-300 a month)", setting=1.0, **rates(df, "BAIT")))
    df, _ = run(base.with_(p_landlord=1.0), SCEN_SEEDS)
    out.append(dict(scenario="landlord (EUR 500-1,500 a month)", setting=1.0, **rates(df, "LANDLORD")))
    df, _ = run(base.with_(p_salary=1.0), SCEN_SEEDS)
    out.append(dict(scenario="paid helpers (EUR 200-800 a month)", setting=1.0, **rates(df, "ACCOMPLICE")))
    # T9: slow monthly payments to the fraudster's own busy account
    for amt in (100.0, 400.0, 1000.0):
        df, _ = run(base.with_(typologies=("T9",), drip_amount=(amt, amt)), SCEN_SEEDS)
        out.append(dict(scenario="T9 monthly payments to own busy account", setting=amt, **rates(df, "SELF")))
    pd.DataFrame(out).to_csv(f"{OUT}/scenarios_roles.csv", index=False)
    print(pd.DataFrame(out).round(3).to_string(), flush=True)

    # second step (+2) from the fraudster's own accounts
    df, p2 = run(base.with_(typologies=("T1", "T2", "T3", "T9"), p_plus2=1.0), SCEN_SEEDS)
    p2rows = []
    for msg in (False, True):
        r = plus2_eval(df, p2, RULE, msg)
        g = D2.grades(df, RULE, "V3")
        key = df.assign(g=g.values)[["world", "seed", "aid", "g", "X"]]
        m = p2.merge(key, left_on=["world", "seed", "src"], right_on=["world", "seed", "aid"], how="left")
        flag = (m.g.fillna(0) >= 2) & (m.same_ex | msg) & (m.amount >= 100) & (m.amount / m.X.fillna(np.inf) >= 0.01)
        acc, inn = int((flag & (m.role == "ACC2")).sum()), int((flag & (m.role == "SPEND2")).sum())
        p2rows.append(dict(message=msg, **r, accomplices_flagged=acc, innocents_flagged=inn,
                           list_precision=acc / max(acc + inn, 1)))
    pd.DataFrame(p2rows).to_csv(f"{OUT}/scenarios_plus2.csv", index=False)
    print(pd.DataFrame(p2rows).round(3).to_string(), flush=True)

    # a small share sent to the fraudster's own account, quiet or busy
    rows = []
    for busy in (False, True):
        for F in (20_000.0, 200_000.0):
            for share in (0.02, 0.05, 0.10, 0.20, 0.50):
                cfg = base.with_(typologies=("T1",), F_fixed=F, self_share=share, self_busy=busy,
                                 cex_share=1.0, p_collector=0.0, n_seeds=50)
                df, _ = run(cfg, [6200, 6201])
                own = df.role == "SELF"
                g = D2.grades(df, RULE, "V3")
                rows.append(dict(account="busy" if busy else "quiet", F=F, share=share, amount=F * share,
                                 grades_G2=float((g[own] >= 2).mean()), rule_10k=float(b0(df)[own].mean())))
    pd.DataFrame(rows).to_csv(f"{OUT}/scenarios_small_share.csv", index=False)
    print(pd.DataFrame(rows).round(3).to_string(), flush=True)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "scenarios"):
        scenarios()
    if which in ("all", "sweeps"):
        sweeps()
