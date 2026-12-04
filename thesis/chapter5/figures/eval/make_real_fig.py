"""Figure of Section 7.5: share of the deposit addresses paid again by a blacklisted address within the next 90 days,
by on-chain grade, with 95 % bootstrap intervals over accounts. Read from data/thesis.json (real.check_90d).
Usage: python3 make_real_fig.py REPO_ROOT"""
import sys, json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = sys.argv[1]
plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "cm", "font.size": 9, "axes.linewidth": 0.6})
INK, MUTED, GRID, G2C, THC = "#191919", "#666666", "#e6e6e6", "#0072B2", "#E69F00"
c = json.load(open(f"{R}/data/thesis.json"))["real"]["check_90d"]
rows = [("grade 0", "below G1"), ("G1", "G1"), ("G2", "G2"), ("G3", "G3"), ("10k rule", "threshold of EUR 10,000")]
fig, ax = plt.subplots(figsize=(6.2, 2.5))
for i, (k, lab) in enumerate(rows):
    y = len(rows) - 1 - i; r = c[k]; col = THC if k == "10k rule" else G2C
    ax.plot([100 * r["lo"], 100 * r["hi"]], [y, y], color=col, alpha=0.45, linewidth=2.2, solid_capstyle="round")
    ax.scatter(100 * r["either"], y, s=38, color=col, edgecolor="white", linewidth=0.6, zorder=3)
    ax.text(100 * r["hi"] + 1.2, y, f"{100*r['either']:.1f} %  ({r['accounts']} addresses)", va="center", fontsize=7.4, color=MUTED)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([l for _, l in rows][::-1], fontsize=8, color=INK)
ax.set_xlim(0, 100); ax.set_xlabel("Paid again by a blacklisted address within 90 days (%)", color=INK)
ax.grid(True, axis="x", color=GRID, linewidth=0.5); ax.set_axisbelow(True)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.tick_params(colors=MUTED, labelsize=8, width=0.6, left=False)
for t in ax.get_yticklabels(): t.set_color(INK)
fig.tight_layout(); fig.savefig("fig_real.pdf"); fig.savefig("fig_real.png", dpi=220)
