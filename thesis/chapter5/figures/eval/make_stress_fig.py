"""Figure of Section 7.4 (breaking points): G2 with the protocol (rules rev5, view V3, tau + 90 days) when one
setting set by hand moves from one value to another, the others at their reference value. Every number is read from
the result files of the repository:
  data/stress.json                         worlds 43000-43019 (common destination, planted innocent, sizes and P2P)
  research/optionB/results19/sweeps.csv    worlds 44000-44009 (number of payments or mules, timing of the payments)
  research/hypotheses4/hypotheses4.json    worlds 46000-46019 (old account, victims, identity keys)
  research/fhat/fhat.json                  worlds 47000-47019 (amount known to the authority)
  research/optionB/results18/optionB_test.json  final test, worlds 18000-18019, settings 1 and 4 (fraud sizes)
Usage: python3 make_stress_fig.py REPO_ROOT"""
import sys, json, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

R = sys.argv[1]
plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "cm", "font.size": 9, "axes.linewidth": 0.6})
INK, MUTED, GRID, G2C = "#191919", "#666666", "#e6e6e6", "#0072B2"

S = json.load(open(f"{R}/data/stress.json"))
cd = {r["share"]: r for r in S["common_destination"]["rows"]}
one = {(r["cex"], r["kind"], r["p"], r["s"]): r for r in S["one_account"]}
base = S["base"]["0.5"]["g2"]
sz = {r["id"]: r for r in S["size_p2p"]["rows"]}
sw = pd.read_csv(f"{R}/research/optionB/results19/sweeps.csv")
sw = sw[sw.detector == "Rev5 V3 G2+"]
kk = sw[sw.setting == "handlers per fraud"].set_index("k")
tm = sw[(sw.setting == "split") & (sw.spread == 0.8)].set_index("mule_window_h")
H = json.load(open(f"{R}/research/hypotheses4/hypotheses4.json"))["results"]
F = json.load(open(f"{R}/research/fhat/fhat.json"))["results"]
FT = {k: v["tau+90"]["final G2+"] for k, v in json.load(open(f"{R}/research/optionB/results18/optionB_test.json"))["results"].items()}


def h(d, c):
    return d[c]["V3 G2+"]["precision"], d[c]["V3 G2+"]["found"]


# (group, label, (precision, found) at the first value, at the second value)
ROWS = [
    ("Acts on the precision", "Victims who paid the seed from their account\n\u25CB 30 %      \u25CF all", h(H, "p_victim_pays_from_account=0.3"), h(H, "p_victim_pays_from_account=1.0")),
    ("Acts on the precision", "Innocent account paid 20 % of the fraud\n\u25CB in no fraud    \u25CF in every fraud    \u2022 in 5, 10, 30, 50 %",
     (base["precision"], base["found"]), (one[(0.5, "ordinary", 1.0, 0.2)]["g2"], one[(0.5, "ordinary", 1.0, 0.2)]["found"]),
     [(one[(0.5, "ordinary", q, 0.2)]["g2"], one[(0.5, "ordinary", q, 0.2)]["found"]) for q in (0.05, 0.1, 0.3, 0.5)]),
    ("Acts on the precision", "One P2P buyer paid 20 % of the fraud (real-world sizes)\n\u25CB in 10 % of frauds    \u25CF in 50 %    \u2022 in 25 %",
     (sz["p2p_10"]["g2"], sz["p2p_10"]["g2_found"]), (sz["p2p_50"]["g2"], sz["p2p_50"]["g2_found"]),
     [(sz["p2p_25"]["g2"], sz["p2p_25"]["g2_found"])]),
    ("Acts on the accounts found", "Mules sending to a common address\n\u25CB none      \u25CF all",
     (cd[0.0]["g2"], cd[0.0]["found"]), (cd[1.0]["g2"], cd[1.0]["found"])),
    ("Acts on the accounts found", "Payments or mules per fraud\n\u25CB 2      \u25CF 10",
     (kk.loc[2, "precision"], kk.loc[2, "recall"]), (kk.loc[10, "precision"], kk.loc[10, "recall"])),
    ("Acts on the accounts found", "Fraudster's accounts old and active\n\u25CB none      \u25CF all", h(H, "p_self_busy=0.0"), h(H, "p_self_busy=1.0")),
    ("Acts on both", "Fraud sizes\n\u25CB simulated      \u25CF real-world",
     (FT["1"]["precision"], FT["1"]["found"]), (FT["4"]["precision"], FT["4"]["found"])),
    ("Changes almost nothing", "Payments of a fraud spread over\n\u25CB 1 hour      \u25CF 7 days",
     (tm.loc[1.0, "precision"], tm.loc[1.0, "recall"]), (tm.loc[168.0, "precision"], tm.loc[168.0, "recall"])),
    ("Changes almost nothing", "Second account opened with another document\n\u25CB none      \u25CF half", h(H, "p_doc=0.0"), h(H, "p_doc=0.5")),
    ("Changes almost nothing", "Name and date-of-birth key present\n\u25CB 50 %      \u25CF 95 %", h(H, "p_second_key_match=0.5"), h(H, "reference")),
    ("Changes almost nothing", "Amount of the fraud known to the authority\n\u25CB all      \u25CF a quarter", h(F, "reference"), h(F, "F_known=0.25")),
]

ypos, y, heads = [], 0.0, []
for i, row in enumerate(ROWS):
    if i == 0 or row[0] != ROWS[i - 1][0]:
        y -= 0.55 if i else 0
        heads.append((row[0], y)); y -= 0.95
    ypos.append(y); y -= 1.35

fig, axes = plt.subplots(1, 2, figsize=(7.4, 6.6), sharey=True, gridspec_kw=dict(wspace=0.12))
for j, (ax, title, lim) in enumerate(zip(axes, ("(a) Precision (%)", "(b) Involved accounts found (%)"), ((60, 100), (10, 60)))):
    for row, yy in zip(ROWS, ypos):
        a, b = row[2][j] * 100, row[3][j] * 100
        for m in (row[4] if len(row) > 4 else []):     # intermediate values: small dots, no label
            ax.scatter(m[j] * 100, yy, s=12, color=G2C, zorder=2)
        ax.plot([a, b], [yy, yy], color="#bdbdbd", linewidth=1.6, solid_capstyle="round", zorder=1)
        ax.scatter(a, yy, s=34, facecolor="white", edgecolor=G2C, linewidth=1.1, zorder=3)
        ax.scatter(b, yy, s=36, color=G2C, edgecolor="white", linewidth=0.6, zorder=3)
        lo, hi = sorted((a, b)); pad = (lim[1] - lim[0]) * 0.025
        if hi - lo < (lim[1] - lim[0]) * 0.08:      # points too close: one label to the right
            t = f"{lo:.0f}" if round(lo) == round(hi) else f"{lo:.0f}\u2013{hi:.0f}"
            ax.text(hi + pad, yy, t, va="center", ha="left", fontsize=6.8, color=MUTED)
        else:
            ax.text(lo - pad, yy, f"{lo:.0f}", va="center", ha="right", fontsize=6.8, color=MUTED)
            ax.text(hi + pad, yy, f"{hi:.0f}", va="center", ha="left", fontsize=6.8, color=MUTED)
    ax.set_xlim(*lim); ax.set_title(title, loc="left", fontsize=8.6, color=INK, pad=6)
    ax.grid(True, axis="x", color=GRID, linewidth=0.5); ax.set_axisbelow(True)
    for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
    ax.tick_params(colors=MUTED, labelsize=8, width=0.6, left=False)
axes[0].set_yticks(ypos); axes[0].set_yticklabels([])
for row, yy in zip(ROWS, ypos):
    name, vals = row[1].split("\n")
    axes[0].text(-0.03, yy + 0.2, name, transform=axes[0].get_yaxis_transform(), ha="right", va="center", fontsize=7.4, color=INK)
    axes[0].text(-0.03, yy - 0.22, vals, transform=axes[0].get_yaxis_transform(), ha="right", va="center", fontsize=7.4, color=G2C)
for txt, yy in heads:
    axes[0].text(-0.03, yy, txt, transform=axes[0].get_yaxis_transform(), ha="right", va="center",
                 fontsize=7.8, fontweight="bold", color=INK)
axes[0].set_ylim(ypos[-1] - 0.7, heads[0][1] + 0.6)
fig.subplots_adjust(left=0.5, right=0.93, top=0.94, bottom=0.05)
fig.savefig("fig_stress.pdf"); fig.savefig("fig_stress.png", dpi=220)
for row in ROWS:
    print(f"{row[1]:62s} {100*row[2][0]:5.1f}/{100*row[2][1]:5.1f} -> {100*row[3][0]:5.1f}/{100*row[3][1]:5.1f}")
