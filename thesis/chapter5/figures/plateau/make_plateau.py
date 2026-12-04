"""Figure of Section 7.1: every rule of the calibration grid, mean share of involved accounts found against the worst
lower bound of G2 precision over the 12 settings (calibration worlds 17000-17019, with the protocol).
Source: research/optionB/results18/calibration_scan.csv. One point per rule (sigma2, kappa*, pi*, delay, mode), with
sigma_dom = 0.1 and the amount route off, as in the chosen rule; in 'or' mode these two columns change nothing."""
import sys, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
src = sys.argv[1]
d = pd.read_csv(src)
d = d[(d.sigma_dom == 0.1) & (d.amount_route == False)].copy()
assert len(d) == 2560, len(d)
rule = d[(d.sigma == 0.2) & (d.kappa == 0.5) & (d.pi == 0.9) & (d.delta == 24) & (d["mode"] == "OR")].iloc[0]
plateau = (d.mean_recall >= rule.mean_recall - 0.02) & (d.worst_lo5 >= rule.worst_lo5 - 0.01)
print("plateau rules:", int(plateau.sum()), "rule:", round(rule.mean_recall, 4), round(rule.worst_lo5, 4))
plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "cm", "font.size": 9, "axes.linewidth": 0.6})
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, VERM = "#0072B2", "#D55E00"
fig, ax = plt.subplots(figsize=(6.2, 3.9))
x, y = d.mean_recall * 100, d.worst_lo5 * 100
o = d["mode"] == "OR"
ax.scatter(x[~o], y[~o], s=7, facecolor="none", edgecolor="#b5b5b5", linewidth=0.5, label="other rules, “and”", zorder=1)
ax.scatter(x[o & ~plateau], y[o & ~plateau], s=7, color="#9a9a9a", linewidth=0, label="other rules, “or”", zorder=2)
ax.scatter(x[plateau], y[plateau], s=16, color=BLUE, edgecolor="white", linewidth=0.4,
           label=f"plateau ({int(plateau.sum())} rules)", zorder=3)
ax.scatter([rule.mean_recall * 100], [rule.worst_lo5 * 100], s=70, marker="*", color=VERM, edgecolor="white",
           linewidth=0.6, label="chosen rule", zorder=4)
ax.set_xlabel("Involved accounts found by G2, mean over the 12 settings (%)", color=INK)
ax.set_ylabel("Precision of G2, lower bound\nin the hardest setting (%)", color=INK)
ax.text(0.665, 0.835, "The 31 rules of the plateau:\n"
        "\u2022 $\\kappa^\\ast$ from 20 to 90 %\n"
        "\u2022 $\\pi^\\ast$ from 30 to 90 %\n"
        "\u2022 $\\sigma_2$ from 15 to 40 %\n"
        "\u2022 window of 1 or 24 hours\n"
        "\u2022 all with \u201cor\u201d between $\\kappa$ and $\\pi$",
        transform=ax.transAxes, ha="left", va="top", multialignment="left", fontsize=7.5, color=INK,
        linespacing=1.4, bbox=dict(boxstyle="round,pad=0.5", facecolor="white", edgecolor=BLUE, linewidth=0.8))
ax.grid(True, color=GRID, linewidth=0.5); ax.set_axisbelow(True)
for s in ("top", "right"): ax.spines[s].set_visible(False)
ax.tick_params(colors=MUTED, labelsize=8, width=0.6)
ax.legend(loc="lower left", frameon=False, fontsize=7.5, handletextpad=0.3, borderaxespad=0.2)
fig.tight_layout()
fig.savefig("fig_plateau.pdf"); fig.savefig("fig_plateau.png", dpi=220)
