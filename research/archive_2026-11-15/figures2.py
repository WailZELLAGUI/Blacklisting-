"""Figures for the second test.

network_cases: two real cases from test worlds D, drawn as money networks.
Run after experiments3.py D.   Output: figures2/*.png and *.pdf
"""
from __future__ import annotations

import json
import os
import pickle

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch
import numpy as np

import detectors2 as D2
from detectors import b0
from experiments3 import TEST_CFG
from sim import generate_world

OUT = "figures2"
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})

GRADE_COL = {0: "#d9d9d9", 1: "#f6d58e", 2: "#ef8a3c", 3: "#b2182b"}
GRADE_NAME = {0: "G0 exposed only", 1: "G1 watch list", 2: "G2 laundering behaviour", 3: "G3 confirmed"}
SHAPE = {"SELF": "*", "MULE": "o", "FACILITATOR": "H", "ACCOMPLICE": "D", "VICTIM": "^", "P2P": "p",
         "SERVICE": "s", "FRAMED": "X", "LANDLORD": "s", "BAIT": "X", "ACC2": "D", "SPEND2": "s"}
ROLE_NAME = {"SELF": "fraudster's own account", "MULE": "mule", "FACILITATOR": "professional launderer",
             "ACCOMPLICE": "paid helper", "VICTIM": "victim (got money back)", "P2P": "P2P buyer",
             "SERVICE": "shop / service", "FRAMED": "innocent used as a decoy"}
ORDER = ["SELF", "MULE", "FACILITATOR", "ACCOMPLICE", "FRAMED", "P2P", "VICTIM", "SERVICE"]
SIZE = {"*": 260, "o": 120, "H": 140, "D": 90, "^": 110, "p": 120, "s": 90, "X": 110}
EXN = "ABCDE"


def load():
    test, p2 = pickle.load(open("results2/testD.pkl", "rb"))
    test = D2.add_ms_columns(test)
    rule = D2.Rule(**json.load(open("results2/D/rule.json")))
    test["g"] = D2.grades(test, rule, "V3").values
    test["b0"] = b0(test).values
    return test, p2, rule


def draw_case(ax, d, p2c, dst_exch, title, lines):
    ax.set_xlim(0, 12)
    ax.set_ylim(-0.6, 10.6)
    ax.axis("off")
    ax.text(0.0, 10.55, title, fontsize=12, fontweight="bold", va="top")
    for i, ln in enumerate(lines):
        ax.text(0.0, 9.95 - 0.42 * i, ln, fontsize=9.5, va="top", color="#333333")
    exch = sorted(d.exch.unique())
    n = len(exch)
    top, bot = 7.9, 0.0
    h = (top - bot) / n
    seed_xy, coll_xy = (0.55, (top + bot) / 2), (1.9, (top + bot) / 2)
    pos = {}
    bx0, bx1 = 3.0, 8.6
    for i, ex in enumerate(exch):
        y0 = top - (i + 1) * h + 0.12
        ax.add_patch(FancyBboxPatch((bx0, y0), bx1 - bx0, h - 0.24, boxstyle="round,pad=0.02,rounding_size=0.15",
                                    fc="#f7f7f7", ec="#bdbdbd", lw=0.8, zorder=0))
        ax.text(bx0 + 0.12, y0 + h - 0.38, f"Exchange {EXN[ex]}", fontsize=8.5, color="#666666", va="center")
        sub = d[d.exch == ex].copy()
        sub["o"] = sub.role.map(ORDER.index)
        sub = sub.sort_values(["o", "X"], ascending=[True, False])
        k = len(sub)
        xs = np.linspace(bx0 + 0.75, bx1 - 0.45, max(k, 2))[:k] if k > 1 else [bx0 + 0.75]
        for x, (_, r) in zip(xs, sub.iterrows()):
            pos[r.aid] = (x, y0 + (h - 0.24) / 2 - 0.08)
    # edges seed -> collector -> accounts
    ax.plot([seed_xy[0], coll_xy[0]], [seed_xy[1], coll_xy[1]], color="#555555", lw=3.0, zorder=1, solid_capstyle="round")
    for _, r in d.iterrows():
        x, y = pos[r.aid]
        ax.plot([coll_xy[0], x], [coll_xy[1], y], color="#9e9e9e", lw=0.4 + 2.2 * np.sqrt(r.X / d.X.max()),
                alpha=0.55, zorder=1)
    ax.scatter(*seed_xy, s=520, marker="o", c="#111111", zorder=3)
    ax.text(seed_xy[0], seed_xy[1] - 0.62, "Blacklisted\naddress", ha="center", va="top", fontsize=8.5, fontweight="bold")
    ax.scatter(*coll_xy, s=260, marker="o", c="#555555", zorder=3)
    ax.text(coll_xy[0], coll_xy[1] - 0.5, "Collector\nwallet\n(same owner)", ha="center", va="top", fontsize=8)
    for _, r in d.iterrows():
        x, y = pos[r.aid]
        m = SHAPE[r.role]
        ax.scatter(x, y, s=SIZE[m], marker=m, c=GRADE_COL[int(r.g)], edgecolors="#222222", linewidths=0.8, zorder=4)
        ax.text(x, y - 0.36, f"€{r.X:,.0f}", ha="center", va="top", fontsize=7, color="#444444")
    # second step (+2)
    if len(p2c):
        ax.text(10.35, top + 0.25, "Paid onward by the\nfraudster's account (+2)", ha="center", va="bottom", fontsize=8.5,
                color="#444444")
        rows = p2c.sort_values(["role", "same_ex"], ascending=[True, False]).reset_index(drop=True)
        ys = np.linspace(top - 0.4, bot + 0.4, len(rows))
        for (_, r), yy in zip(rows.iterrows(), ys):
            sx, sy = pos[r.src]
            flag = r.flag_msg
            col = GRADE_COL[1] if flag else GRADE_COL[0]
            ax.annotate("", xy=(9.95, yy), xytext=(sx, sy),
                        arrowprops=dict(arrowstyle="-|>", color="#8c8c8c", lw=0.9, ls="--", shrinkA=6, shrinkB=6,
                                        connectionstyle="arc3,rad=-0.15"), zorder=2)
            ax.scatter(10.1, yy, s=SIZE[SHAPE[r.role]], marker=SHAPE[r.role], c=col, edgecolors="#222222",
                       linewidths=0.8, zorder=4)
            note = "accomplice" if r.role == "ACC2" else "ordinary spending"
            where = (f"Exchange {EXN[dst_exch[r.dst]]} (same as the payer)" if r.same_ex
                     else f"Exchange {EXN[dst_exch[r.dst]]}")
            how = "" if not flag else (" · seen directly" if r.same_ex else " · seen via message")
            ax.text(10.35, yy, f"€{r.amount:,.0f} {note}\n{where}{how}", fontsize=7, va="center", color="#333333")


def network_cases(wide=False):
    test, p2, rule = load()
    cases = [(8013, 14, "Case A · one person, five accounts in his own name (fraud of €16,150)",
              ["The €10k rule flags none of the 18 exposed accounts: each own account got €541 to €1,437.",
               "The grades put all 5 own accounts at G3: the identity protocol finds the same person at 5 exchanges.",
               "Second step: his accounts pay 3 accomplices €124 each. The exchange that holds the payer sees",
               "1 directly; the other 2 are found only through the flagged-address message."]),
             (8008, 4, "Case B · nine mules at three exchanges (fraud of €28,604)",
              ["The €10k rule flags none of the 24 exposed accounts: each mule got €725 to €1,017.",
               "The grades put 7 of the 9 mules at G3: they all send the money on to the same outside address.",
               "Victims who got money back, P2P buyers and 2 paid helpers stay on the G1 watch list,",
               "where no action is taken without further evidence."])]
    if wide:
        fig, axes = plt.subplots(1, 2, figsize=(22, 9.8))
    else:
        fig, axes = plt.subplots(2, 1, figsize=(12, 18))
    for ax, (w, s, title, lines) in zip(axes, cases):
        d = test[(test.world == w) & (test.seed == s) & (test.X > 0)]
        p2c = p2[(p2.world == w) & (p2.seed == s)].copy() if len(p2) else p2
        dst_exch = {}
        if len(p2c):
            world = generate_world(TEST_CFG, np.random.default_rng(w))
            dst_exch = {a: world.accounts[a]["exch"] for a in p2c.dst}
            xsrc = d.set_index("aid").X
            gsrc = d.set_index("aid").g
            p2c["flag_msg"] = (p2c.src.map(gsrc) >= 2) & (p2c.amount >= 100) & (p2c.amount / p2c.src.map(xsrc) >= 0.01)
        draw_case(ax, d, p2c, dst_exch, title, lines)
    # legends
    gh = [Line2D([0], [0], marker="o", ls="", ms=10, mfc=GRADE_COL[k], mec="#222222", label=GRADE_NAME[k]) for k in range(4)]
    rh = [Line2D([0], [0], marker=SHAPE[r], ls="", ms=9 if SHAPE[r] != "*" else 13, mfc="white", mec="#222222",
                 label=ROLE_NAME[r]) for r in ORDER if r != "FACILITATOR"]
    if wide:
        fig.legend(handles=gh, loc="lower left", ncol=4, frameon=False, fontsize=9.5, title="Colour: grade given by our method",
                   title_fontsize=9.5, bbox_to_anchor=(0.02, 0.005), alignment="left")
        fig.legend(handles=rh, loc="lower right", ncol=4, frameon=False, fontsize=9.5, title="Shape: what the account really is",
                   title_fontsize=9.5, bbox_to_anchor=(0.98, 0.005), alignment="left")
        fig.subplots_adjust(left=0.01, right=0.99, top=0.97, bottom=0.17, wspace=0.04)
    else:
        fig.legend(handles=gh, loc="lower left", ncol=2, frameon=False, fontsize=9.5, title="Colour: grade given by our method",
                   title_fontsize=9.5, bbox_to_anchor=(0.04, 0.0), alignment="left")
        fig.legend(handles=rh, loc="lower right", ncol=2, frameon=False, fontsize=9.5, title="Shape: what the account really is",
                   title_fontsize=9.5, bbox_to_anchor=(0.98, 0.0), alignment="left")
        fig.subplots_adjust(left=0.03, right=0.98, top=0.985, bottom=0.075, hspace=0.06)
    name = "network_cases_wide" if wide else "network_cases"
    fig.savefig(f"{OUT}/{name}.png", dpi=160)
    fig.savefig(f"{OUT}/{name}.pdf")
    plt.close(fig)
    print("saved", name)


if __name__ == "__main__":
    network_cases(False)
    network_cases(True)


def result_charts():
    import pandas as pd
    res = pd.read_csv("results2/D/main_results.csv").set_index("detector")
    grey, blue, light = "#a3a3a3", "#2a78d6", "#9cc3ef"
    # 1. headline: out of 100 involved accounts / out of 100 alerts
    rows = [("€10k rule\n(per exchange)", "B0 10k per exchange", grey),
            ("€10k rule\n(identity shared)", "B1 10k identity shared", grey),
            ("Pilot grades\n(old numbers)", "Pilot rule (old numbers) G2+", light),
            ("Our grades\nG2 or G3", "Grades V3 G2+", blue),
            ("Our grades\nG3 only", "Grades V3 G3", blue)]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharey=False)
    for ax, col, ttl in [(axes[0], "recall", "Out of 100 truly involved accounts,\nhow many does each method find?"),
                         (axes[1], "precision", "Out of 100 accounts it flags,\nhow many are truly involved?")]:
        vals = [res.loc[k, col] * 100 for _, k, _ in rows]
        lo = [res.loc[k, col] * 100 - res.loc[k, "rec_lo" if col == "recall" else "prec_lo"] * 100 for _, k, _ in rows]
        hi = [res.loc[k, "rec_hi" if col == "recall" else "prec_hi"] * 100 - res.loc[k, col] * 100 for _, k, _ in rows]
        x = np.arange(len(rows))
        ax.bar(x, vals, color=[c for *_, c in rows], width=0.62, yerr=[lo, hi], capsize=3, ecolor="#555555")
        for xi, v, h in zip(x, vals, hi):
            ax.text(xi, v + h + 2.5, f"{v:.0f}", ha="center", fontsize=11, fontweight="bold")
        ax.set_xticks(x, [r[0] for r in rows], fontsize=9)
        ax.set_ylim(0, 110)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_title(ttl, fontsize=11, loc="left")
        if col == "precision":
            ax.axhline(90, color="#555555", ls="--", lw=1)
            ax.text(-0.45, 91.5, "target: 90", fontsize=8.5, ha="left", color="#555555")
    fig.suptitle("Realistic test worlds D (800 seeds): our grades find 4 times more involved accounts than the €10k rule",
                 fontsize=12, fontweight="bold", x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(f"{OUT}/headline.png", dpi=160); fig.savefig(f"{OUT}/headline.pdf"); plt.close(fig)

    # 2. per pattern
    pat = pd.read_csv("results2/D/recall_by_pattern.csv").set_index("typology")
    names = {"T1": "Own account, one deposit", "T2": "Own account, many deposits", "T3": "Own accounts, several exchanges",
             "T4": "Mules, one exchange", "T5": "Mules, several exchanges", "T7": "Cover mules (busy, slow)",
             "T8": "Professional launderer", "T9": "Small monthly payments to own busy account"}
    order = ["T1", "T2", "T3", "T8", "T4", "T5", "T7", "T9"]
    fig, ax = plt.subplots(figsize=(10, 5.2))
    y = np.arange(len(order))[::-1]
    a = [pat.loc[t, "B0 10k per exchange"] * 100 for t in order]
    b = [pat.loc[t, "Grades V3 G2+"] * 100 for t in order]
    ax.barh(y + 0.19, a, height=0.36, color=grey, label="€10k rule per exchange")
    ax.barh(y - 0.19, b, height=0.36, color=blue, label="Our grades (G2 or G3)")
    for yi, va, vb in zip(y, a, b):
        ax.text(va + 1, yi + 0.19, f"{va:.0f}%", va="center", fontsize=9)
        ax.text(vb + 1, yi - 0.19, f"{vb:.0f}%", va="center", fontsize=9, fontweight="bold")
    ax.set_yticks(y, [f"{t}  {names[t]}" for t in order], fontsize=9.5)
    ax.set_xlim(0, 100)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="lower right")
    ax.set_title("Share of involved accounts found, per fraud pattern (test worlds D)", loc="left", fontsize=11.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(f"{OUT}/recall_by_pattern.png", dpi=160); fig.savefig(f"{OUT}/recall_by_pattern.pdf"); plt.close(fig)

    # 3. blacklist delay
    dl = pd.read_csv("results2/D/blacklist_delay.csv").pivot(index="delay_days", columns="group", values="share_gone") * 100
    fig, ax = plt.subplots(figsize=(8, 4.2))
    x = np.arange(len(dl.index))
    for off, col, c in [(-0.2, "mules", blue), (0.2, "fraudster's own", light)]:
        ax.bar(x + off, dl[col], width=0.38, color=c, label=col.capitalize() if col == "mules" else "Fraudster's own accounts")
        for xi, v in zip(x, dl[col]):
            ax.text(xi + off, v + 2, f"{v:.0f}%", ha="center", fontsize=9)
    ax.set_xticks(x, [f"{d} days" if d else "same day" for d in dl.index])
    ax.set_ylim(0, 110)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left")
    ax.set_title("Share of traced money already gone when the seed becomes known", loc="left", fontsize=11.5, fontweight="bold")
    ax.set_xlabel("Delay between the first move of the money and the blacklisting")
    fig.tight_layout()
    fig.savefig(f"{OUT}/blacklist_delay.png", dpi=160); fig.savefig(f"{OUT}/blacklist_delay.pdf"); plt.close(fig)
    print("saved result charts")


PATTERN_NAME = {"T1": "One deposit to his own account", "T2": "Several deposits to his own account",
                "T3": "His own accounts at several exchanges", "T4": "Mules at one exchange",
                "T5": "Mules at several exchanges", "T7": "Busy mules who wait",
                "T8": "Professional launderer", "T9": "Small monthly payments to his own busy account"}
PAT_ORDER = ["T1", "T2", "T3", "T4", "T5", "T7", "T8", "T9"]


def pattern_table(test):
    import pandas as pd
    from detectors import labels
    pos, neg = labels(test)
    test = test.assign(pos=pos.values, neg=neg.values)
    rows = []
    for t, d in test.groupby("typology"):
        P = d[d.pos]
        per = P.groupby(["world", "seed"]).agg(g2=("g", lambda x: (x >= 2).any()), b=("b0", "any"))
        fl, flb = d[(d.g >= 2) & (d.pos | d.neg)], d[d.b0 & (d.pos | d.neg)]
        rows.append(dict(pattern=t, G1=(P.g >= 1).mean(), G2=(P.g >= 2).mean(), G3=(P.g >= 3).mean(),
                         b0=P.b0.mean(), opened=per.g2.mean(), opened_b0=per.b.mean(),
                         prec=fl.pos.mean(), prec_b0=flb.pos.mean(),
                         money=P[P.g >= 2].X.sum() / P.X.sum(), money_b0=P[P.b0].X.sum() / P.X.sum()))
    return pd.DataFrame(rows).set_index("pattern").loc[PAT_ORDER] * 100


def pattern_charts():
    test, p2, rule = load()
    tab = pattern_table(test)
    tab.round(1).to_csv("results2/D/pattern_summary.csv")
    grey, blue, pale = "#a3a3a3", "#2a78d6", "#cfe0f5"
    panels = [("Involved accounts found", "G2", "b0", "G1"),
              ("Frauds where at least one\ninvolved account is found", "opened", "opened_b0", None),
              ("Alerts that are right", "prec", "prec_b0", None),
              ("Share of the involved\nmoney found", "money", "money_b0", None)]
    fig, axes = plt.subplots(1, 4, figsize=(18, 6.4), sharey=True)
    y = np.arange(len(PAT_ORDER))[::-1]
    for ax, (ttl, ours, base, wl) in zip(axes, panels):
        if wl:
            ax.barh(y, tab[wl], height=0.78, color=pale, label="On our watch list (G1)", zorder=1)
        ax.barh(y + 0.17, tab[base], height=0.32, color=grey, label="€10k rule", zorder=2)
        ax.barh(y - 0.17, tab[ours], height=0.32, color=blue, label="Our grades (G2 or G3)", zorder=2)
        for yi, vb, vo in zip(y, tab[base], tab[ours]):
            ax.text(vb + 1.5, yi + 0.17, f"{vb:.0f}", va="center", fontsize=8.5, color="#555555")
            ax.text(vo + 1.5, yi - 0.17, f"{vo:.0f}", va="center", fontsize=9, fontweight="bold", color="#1b4f91")
        ax.set_xlim(0, 112)
        ax.set_xticks([0, 50, 100], ["0%", "50%", "100%"])
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_title(ttl, loc="left", fontsize=11.5, fontweight="bold")
        ax.axhspan(y[PAT_ORDER.index("T7")] - 0.5, y[PAT_ORDER.index("T7")] + 0.5, color="#fbebeb", zorder=0)
        ax.axhspan(y[PAT_ORDER.index("T9")] - 0.5, y[PAT_ORDER.index("T9")] + 0.5, color="#fbebeb", zorder=0)
    axes[0].set_yticks(y, [f"{t}  {PATTERN_NAME[t]}" for t in PAT_ORDER], fontsize=10)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=3, frameon=False, fontsize=10.5, bbox_to_anchor=(0.6, -0.01))
    fig.suptitle("Results per fraud pattern (realistic test worlds D, 800 frauds): six patterns work, two stay hidden (red bands)",
                 x=0.01, ha="left", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=(0, 0.06, 1, 0.95))
    fig.savefig(f"{OUT}/patterns_summary.png", dpi=160); fig.savefig(f"{OUT}/patterns_summary.pdf"); plt.close(fig)
    print("saved patterns_summary")


def pick_examples(test):
    """One typical fraud per pattern: few enough accounts to read, outcome close to the pattern's average."""
    from detectors import labels
    pos, _ = labels(test)
    test = test.assign(pos=pos.values)
    avg = test[test.pos].groupby("typology").g.apply(lambda x: (x >= 2).mean())
    out = {}
    for t in PAT_ORDER:
        best, key = None, None
        for (w, s), d in test[test.typology == t].groupby(["world", "seed"]):
            P = d[d.pos]
            if len(P) == 0 or len(P) > 7:
                continue
            others = d[~d.pos & (d.role != "DUST")]
            if len(others) < 3 or len(others) > 9:
                continue
            k = (abs((P.g >= 2).mean() - avg[t]), -P.exch.nunique() if t in ("T3", "T5") else 0, len(others))
            if key is None or k < key:
                best, key = (w, s), k
        out[t] = best
    return out


def draw_small(ax, d, title, sub):
    from detectors import labels
    ax.set_xlim(0, 10); ax.set_ylim(-0.4, 10.4); ax.axis("off")
    ax.text(0, 10.35, title, fontsize=10.5, fontweight="bold", va="top")
    ax.text(0, 9.65, sub, fontsize=8.6, va="top", color="#333333")
    show = d[d.role != "DUST"].copy()
    n_dust = int((d.role == "DUST").sum())
    exch = sorted(show.exch.unique())
    top, bot = 8.5, 0.5
    h = (top - bot) / max(len(exch), 1)
    sx, sy = 0.5, (top + bot) / 2
    cx = 1.7
    pos = {}
    for i, ex in enumerate(exch):
        y0 = top - (i + 1) * h + 0.08
        ax.add_patch(FancyBboxPatch((2.9, y0), 6.9, h - 0.16, boxstyle="round,pad=0.02,rounding_size=0.12",
                                    fc="#f7f7f7", ec="#c8c8c8", lw=0.7, zorder=0))
        ax.text(3.0, y0 + h - 0.38, f"Exchange {EXN[ex]}", fontsize=7, color="#777777")
        sub_ = show[show.exch == ex].copy()
        sub_["o"] = sub_.role.map(lambda r: ORDER.index(r) if r in ORDER else 9)
        sub_ = sub_.sort_values(["o", "X"], ascending=[True, False])
        xs = np.linspace(3.6, 9.4, max(len(sub_), 2))[:len(sub_)] if len(sub_) > 1 else [3.6]
        for x, (_, r) in zip(xs, sub_.iterrows()):
            pos[r.aid] = (x, y0 + (h - 0.16) / 2 - 0.1)
    ax.plot([sx, cx], [sy, sy], color="#555555", lw=2.4, zorder=1)
    for _, r in show.iterrows():
        x, y = pos[r.aid]
        ax.plot([cx, x], [sy, y], color="#a8a8a8", lw=0.4 + 1.8 * np.sqrt(r.X / show.X.max()), alpha=0.6, zorder=1)
    ax.scatter(sx, sy, s=230, c="#111111", zorder=3)
    ax.text(sx, sy - 0.55, "seed", ha="center", va="top", fontsize=7.5)
    ax.scatter(cx, sy, s=110, c="#555555", zorder=3)
    for _, r in show.iterrows():
        x, y = pos[r.aid]
        m = SHAPE.get(r.role, "s")
        ax.scatter(x, y, s=SIZE[m] * 0.75, marker=m, c=GRADE_COL[int(r.g)], edgecolors="#222222", linewidths=0.7, zorder=4)
        if r.b0:
            ax.scatter(x, y, s=SIZE[m] * 2.6, marker="o", facecolors="none", edgecolors="#111111", linewidths=1.0,
                       linestyle=(0, (2, 1.5)), zorder=5)
    if n_dust:
        ax.text(9.8, 0.0, f"+ {n_dust} dust accounts not drawn (all G0)", ha="right", fontsize=7, color="#777777")


def pattern_networks():
    test, p2, rule = load()
    from detectors import labels
    pos, _ = labels(test)
    ex = pick_examples(test)
    fig, axes = plt.subplots(4, 2, figsize=(14, 21))
    for ax, t in zip(axes.flat, PAT_ORDER):
        w, s = ex[t]
        d = test[(test.world == w) & (test.seed == s) & (test.X > 0)]
        P = d[pos[d.index]]
        n, f2, f3, fb = len(P), int((P.g >= 2).sum()), int((P.g >= 3).sum()), int(P.b0.sum())
        oth = d[~pos[d.index] & (d.role != "DUST")]
        n_oth_flag = int((oth.g >= 2).sum())
        sub = (f"Fraud of €{d.F.iloc[0]:,.0f}. Involved accounts: {n}.  €10k rule finds {fb}.  "
               f"Our grades: {f2} at G2 or G3 ({f3} confirmed at G3).\n"
               f"Other accounts drawn (shops, buyers, victims, decoys, paid helpers): {len(oth)}, flagged by us: {n_oth_flag}.")
        draw_small(ax, d, f"{t} · {PATTERN_NAME[t]}", sub)
    gh = [Line2D([0], [0], marker="o", ls="", ms=9, mfc=GRADE_COL[k], mec="#222222", label=GRADE_NAME[k]) for k in range(4)]
    gh.append(Line2D([0], [0], marker="o", ls="", ms=14, mfc="none", mec="#111111", label="flagged by the €10k rule (dashed ring)"))
    rh = [Line2D([0], [0], marker=SHAPE[r], ls="", ms=8 if SHAPE[r] != "*" else 12, mfc="white", mec="#222222",
                 label=ROLE_NAME[r]) for r in ORDER]
    fig.legend(handles=gh, loc="lower left", ncol=3, frameon=False, fontsize=9.5, title="Colour: grade from our method",
               title_fontsize=9.5, bbox_to_anchor=(0.03, 0.0), alignment="left")
    fig.legend(handles=rh, loc="lower right", ncol=2, frameon=False, fontsize=9.5, title="Shape: what the account really is",
               title_fontsize=9.5, bbox_to_anchor=(0.98, 0.0), alignment="left")
    fig.suptitle("One typical fraud for each pattern (realistic test worlds D)", x=0.02, ha="left", fontsize=14,
                 fontweight="bold")
    fig.subplots_adjust(left=0.02, right=0.98, top=0.965, bottom=0.07, hspace=0.12, wspace=0.06)
    fig.savefig(f"{OUT}/patterns_networks.png", dpi=140); fig.savefig(f"{OUT}/patterns_networks.pdf"); plt.close(fig)
    print("saved patterns_networks", ex)
