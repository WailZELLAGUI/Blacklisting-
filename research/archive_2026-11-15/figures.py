"""Figures for the pilot results (PNG for the doc, PDF for the thesis)."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

R, F = "results", "figures"
os.makedirs(F, exist_ok=True)

SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE, AQUA, YELLOW = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "bold",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "legend.frameon": False,
})


def save(fig, name):
    fig.savefig(f"{F}/{name}.png", dpi=200, bbox_inches="tight")
    fig.savefig(f"{F}/{name}.pdf", bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------ 1. precision-recall plane
det = pd.read_csv(f"{R}/exp3_detectors_heldout.csv").set_index("detector")
sens = pd.read_csv(f"{R}/exp8_theta_sensitivity.csv")
fig, ax = plt.subplots(figsize=(7.2, 4.6))
for name, col, lab in [("B0", ORANGE, "€10k rule, per exchange (B0)"), ("B1", AQUA, "€10k rule, PID shared (B1)")]:
    s = sens[sens.detector == name].sort_values("theta")
    ax.plot(s.recall, s.precision, color=col, lw=2, marker="o", ms=5, label=lab, zorder=2)
    if name == "B0":
        for _, r in s.iterrows():
            ax.annotate(f"€{int(r.theta/1000)}k" if r.theta >= 1000 else "", (r.recall, r.precision),
                        textcoords="offset points", xytext=(-4, -13), fontsize=8, color=INK2, ha="center")
for name, marker, lab, dx in [("P1 V3 G2+", "o", "P1 evidence tiers (proposed)", 8),
                              ("P2 scorecard (logistic)", "s", "P2 logistic scorecard", 8),
                              ("P3 gradient boosting", "^", "P3 gradient boosting (reference)", 8)]:
    r = det.loc[name]
    ax.errorbar(r.recall, r.precision, xerr=[[r.recall - r.rec_lo], [r.rec_hi - r.recall]],
                yerr=[[r.precision - r.prec_lo], [r.prec_hi - r.precision]], fmt=marker, ms=8,
                color=BLUE, mec=SURFACE, mew=1.5, ecolor=BLUE, elinewidth=1, capsize=0, zorder=3)
    ax.annotate(lab, (r.recall, r.precision), textcoords="offset points", xytext=(dx, 6), fontsize=8.5, color=INK)
ax.axhline(0.90, color=INK2, lw=1, ls=(0, (4, 3)), zorder=1)
ax.text(0.40, 0.906, "precision target 0.90 (provisional)", fontsize=8, color=INK2)
ax.set_xlim(0, 1.0); ax.set_ylim(0.4, 1.0)
ax.set_xlabel("Recall: share of proceeds handlers flagged (G2 or above)")
ax.set_ylabel("Precision")
ax.set_title("At equal precision, the tiers flag about twice as many handlers as the €10k rule", loc="left")
ax.legend(loc="lower left", fontsize=8.5)
save(fig, "fig1_precision_recall")

# ------------------------------------------------ 2. splitting
sp = pd.read_csv(f"{R}/exp6_splitting.csv")
sp = sp[sp.F == 20_000]
titles = {"T2": "T2 · one account, k transfers", "T3": "T3 · one identity, k exchanges",
          "T4": "T4 · k mules, one exchange", "T5": "T5 · k mules, k exchanges"}
fig, axes = plt.subplots(1, 4, figsize=(11, 3.2), sharey=True)
ks = [1, 2, 5, 10, 20]
for ax, typ in zip(axes, ["T2", "T3", "T4", "T5"]):
    d = sp[sp.typology == typ]
    for name, col, lab in [("B0", ORANGE, "B0 €10k per exchange"), ("B1", AQUA, "B1 €10k PID shared"),
                           ("P1 V3", BLUE, "P1 evidence tiers")]:
        y = [d[(d.detector == name) & (d.k == k)].recall.mean() for k in ks]
        ax.plot(range(len(ks)), y, color=col, lw=2, marker="o", ms=5, label=lab)
    ax.set_xticks(range(len(ks)), [str(k) for k in ks])
    ax.set_title(titles[typ], loc="left", fontsize=9.5)
    ax.set_xlabel("k (number of pieces)")
    ax.set_ylim(-0.03, 1.03)
axes[0].set_ylabel("Recall of proceeds handlers")
axes[0].legend(loc="lower left", fontsize=8)
axes[3].text(4, 0.08, "B0 and B1 coincide", fontsize=8, color=INK2, ha="right")
axes[2].text(4, 0.08, "B0 and B1 coincide", fontsize=8, color=INK2, ha="right")
fig.suptitle("Splitting €20,000 across people defeats the €10k rule; splitting within one account does not",
             x=0.01, ha="left", fontweight="bold", fontsize=11)
fig.tight_layout()
save(fig, "fig2_splitting")

# ------------------------------------------------ 3. false positives by innocent role
roles = [("fpr_SERVICE", "Shops and\nprocessors"), ("fpr_P2P", "P2P\nbuyers"),
         ("fpr_VICTIM", "Victims paid\nback"), ("fpr_FRAMED", "Framed\ncustomers")]
dets = [("B0 (10k, per exchange)", ORANGE, "B0 €10k per exchange"), ("P1 V3 G2+", BLUE, "P1 evidence tiers (G2)"),
        ("P1 V3 G3", AQUA, "P1 evidence tiers (G3)")]
fig, ax = plt.subplots(figsize=(7.2, 3.6))
w = 0.26
for i, (d, col, lab) in enumerate(dets):
    vals = [det.loc[d, c] * 100 for c, _ in roles]
    xs = [j + (i - 1) * (w + 0.02) for j in range(len(roles))]
    ax.bar(xs, vals, width=w, color=col, label=lab, zorder=2)
    for x, v in zip(xs, vals):
        ax.text(x, v + 0.4, f"{v:.1f}", ha="center", fontsize=7.5, color=INK2)
ax.set_xticks(range(len(roles)), [r for _, r in roles])
ax.set_ylabel("Flagged, % of each group")
ax.set_title("Framing fools both methods at G2; G3 stays almost clean", loc="left")
ax.legend(fontsize=8.5, loc="upper left")
ax.grid(axis="x", visible=False)
save(fig, "fig3_false_positives")

# ------------------------------------------------ 4. recall by typology
typ = pd.read_csv(f"{R}/exp3_recall_by_typology.csv").set_index("typology")
names = {"T1": "T1 single", "T2": "T2 smurfing", "T3": "T3 same person,\nseveral CEX", "T4": "T4 mules,\none CEX",
         "T5": "T5 mules,\nseveral CEX", "T6": "T6 via own\naddresses*", "T7": "T7 mules with\ncover activity*",
         "T8": "T8 professional\nlaunderer*"}
fig, ax = plt.subplots(figsize=(10, 3.6))
cols = [("B0 (10k, per exchange)", ORANGE, "B0 €10k per exchange"), ("B1 (10k, PID shared)", AQUA, "B1 €10k PID shared"),
        ("P1 V3 G2+", BLUE, "P1 evidence tiers")]
for i, (c, col, lab) in enumerate(cols):
    xs = [j + (i - 1) * 0.27 for j in range(len(typ))]
    ax.bar(xs, typ[c] * 100, width=0.25, color=col, label=lab, zorder=2)
ax.set_xticks(range(len(typ)), [names[t] for t in typ.index], fontsize=8)
ax.set_ylabel("Recall, %")
ax.set_ylim(0, 122)
ax.set_yticks([0, 20, 40, 60, 80, 100])
ax.set_title("The tiers win on every typology except mules with cover activity (* unseen at calibration)", loc="left")
ax.legend(fontsize=8.5, loc="upper left", ncol=3)
ax.grid(axis="x", visible=False)
save(fig, "fig4_typologies")
print("figures written")
