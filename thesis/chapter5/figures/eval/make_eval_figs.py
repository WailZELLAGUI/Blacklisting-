"""Figures of Section 7.3, from the final test (worlds 18000-18019), files of research/optionB/.
fig_settings: G2 with the protocol and the EUR 10k rule in the 12 settings (results18/optionB_test.json, tau+90).
fig_roles: share of involved accounts found by role (results19/site_by_role.csv, setting 1, tau+90)."""
import sys, json, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = sys.argv[1]
plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "cm", "font.size": 9, "axes.linewidth": 0.6})
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
G2C, THC = "#0072B2", "#E69F00"

# ---------- settings ----------
d = json.load(open(f"{ROOT}/results18/optionB_test.json"))["results"]
labels = {1: "1  reference", 2: "2  30 % to the exchanges", 3: "3  86 % to the exchanges",
          4: "4  no other change", 5: "5  30 % to the exchanges", 6: "6  86 % to the exchanges",
          7: "7  P2P sales, a tenth of the fraud", 8: "8  innocent amounts grow with fraud",
          9: "9  customer activity halved", 10: "10  customer activity doubled",
          11: "11  30 % of deposits from customers", 12: "12  settings 5, 7 and 9"}
rows = []
for k in range(1, 13):
    t = d[str(k)]["tau+90"]
    rows.append(dict(k=k, g2p=t["final G2+"]["precision"] * 100, g2f=t["final G2+"]["found"] * 100,
                     thp=t["10k"]["precision"] * 100, thf=t["10k"]["found"] * 100))
df = pd.DataFrame(rows)
labels = {1: "reference: 50 % of the fraud money reaches the exchanges",
          2: "30 % of the fraud money reaches the exchanges",
          3: "86 % of the fraud money reaches the exchanges",
          4: "no other change (50 % reaches the exchanges)",
          5: "30 % of the fraud money reaches the exchanges",
          6: "86 % of the fraud money reaches the exchanges",
          7: "P2P buyers receive a tenth of the fraud money",
          8: "payments to innocents grow with the fraud",
          9: "customers half as active",
          10: "customers twice as active",
          11: "30 % of deposits come from other customers",
          12: "settings 5, 7 and 9 together"}
ypos = {k: (12 - k) - (0 if k <= 3 else 0.9) for k in df.k}
fig, axes = plt.subplots(1, 2, figsize=(7.4, 4.6), sharey=True, gridspec_kw=dict(wspace=0.12))
panels = [("g2p", "thp", "(a) Precision (%)", (40, 102)), ("g2f", "thf", "(b) Involved accounts found (%)", (0, 56))]
for ax, (a, b, title, lim) in zip(axes, panels):
    ax.axhspan(ypos[3] - 0.6, ypos[1] + 0.6, color="#f3f3f3", zorder=0)
    for _, r in df.iterrows():
        y = ypos[r.k]
        ax.plot([r[b], r[a]], [y, y], color="#bdbdbd", linewidth=1.6, solid_capstyle="round", zorder=1)
        ax.scatter(r[b], y, s=30, color=THC, edgecolor="white", linewidth=0.6, zorder=2)
        ax.scatter(r[a], y, s=38, color=G2C, edgecolor="white", linewidth=0.6, zorder=3)
        ax.text(r[a] + (lim[1] - lim[0]) * 0.035, y, f"{r[a]:.0f}", va="center", fontsize=7, color=G2C)
    ax.set_xlim(*lim); ax.set_title(title, loc="left", fontsize=8.6, color=INK, pad=6)
    ax.grid(True, axis="x", color=GRID, linewidth=0.5); ax.set_axisbelow(True)
    for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
    ax.tick_params(colors=MUTED, labelsize=8, width=0.6, left=False)
axes[0].set_yticks([ypos[k] for k in df.k])
axes[0].set_yticklabels([f"{k} \u2013 {labels[k]}" for k in df.k], fontsize=7.6)
for t in axes[0].get_yticklabels(): t.set_color(INK)
axes[0].set_ylim(ypos[12] - 0.7, ypos[1] + 1.6)
for txt, k in (("Simulated fraud sizes (median EUR 30,000)", 1), ("Real-world fraud sizes (median EUR 1,874)", 4)):
    axes[0].text(-0.03, ypos[k] + 0.75, txt, transform=axes[0].get_yaxis_transform(), ha="right", va="center",
                 fontsize=7.8, fontweight="bold", color=INK)
from matplotlib.lines import Line2D
hs = [Line2D([], [], marker="o", ls="", color=G2C, ms=6, label="G2 with the protocol (value shown)"),
      Line2D([], [], marker="o", ls="", color=THC, ms=5.5, label="threshold of EUR 10,000")]
fig.legend(handles=hs, loc="lower center", ncol=2, frameon=False, fontsize=8, bbox_to_anchor=(0.66, -0.01))
fig.subplots_adjust(left=0.5, right=0.95, top=0.93, bottom=0.14)
fig.savefig("fig_settings.pdf"); fig.savefig("fig_settings.png", dpi=220)

# ---------- roles ----------
r = pd.read_csv(f"{ROOT}/results19/site_by_role.csv").set_index("group")
order = [("all involved", "All involved accounts"), ("facilitator", "Professional launderer"),
         ("own account (SELF)", "Fraudster's own account"), ("own account, without T9", "Fraudster's own account, without T9"),
         ("mule", "Mule"), ("mule, without T7", "Mule, without T7")]
fig, ax = plt.subplots(figsize=(6.2, 3.0))
h = 0.36
for i, (key, lab) in enumerate(order):
    y = len(order) - 1 - i
    g, t = r.loc[key, "Rev5 V3 G2+"] * 100, r.loc[key, "B0 10k per exchange"] * 100
    ax.barh(y + h / 2 + 0.02, g, height=h, color=G2C, label="G2 with the protocol" if i == 0 else None)
    ax.barh(y - h / 2 - 0.02, t, height=h, color=THC, label="threshold of EUR 10,000" if i == 0 else None)
    ax.text(g + 1, y + h / 2 + 0.02, f"{g:.1f}", va="center", fontsize=7.5, color=INK)
    ax.text(t + 1, y - h / 2 - 0.02, f"{t:.1f}", va="center", fontsize=7.5, color=MUTED)
ax.set_yticks(range(len(order))); ax.set_yticklabels([lab for _, lab in order][::-1], color=INK, fontsize=8)
ax.set_xlim(0, 100); ax.set_xlabel("Involved accounts found (%)", color=INK)
ax.grid(True, axis="x", color=GRID, linewidth=0.5); ax.set_axisbelow(True)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.tick_params(colors=MUTED, labelsize=8, width=0.6, left=False)
for t in ax.get_yticklabels(): t.set_color(INK)
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False, fontsize=8)
fig.tight_layout()
fig.savefig("fig_roles.pdf"); fig.savefig("fig_roles.png", dpi=220)

# ---------- protocol: without / with (setting 1) ----------
m = pd.read_csv(f"{ROOT}/results19/site_main.csv").set_index("detector")
rows = [("B0 10k per exchange", "threshold of EUR 10,000", THC),
        ("Rev5 V1 G2+", "G2 without the protocol", "#56B4E9"), ("Rev5 V3 G2+", "G2 with the protocol", G2C),
        ("Rev5 V1 G3", "G3 without the protocol", "#56B4E9"), ("Rev5 V3 G3", "G3 with the protocol", G2C)]
fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.9), sharey=True, gridspec_kw=dict(wspace=0.1))
cols = [("precision", "prec_lo", "prec_hi", "(a) Precision (%)", 100), ("recall", "rec_lo", "rec_hi", "(b) Accounts found (%)", 60),
        ("value_recall", None, None, "(c) Money covered (%)", 100)]
ys = [4.6, 3.3, 2.5, 1.2, 0.4]
for ax, (c, lo, hi, title, top) in zip(axes, cols):
    for y, (key, lab, col) in zip(ys, rows):
        v = m.loc[key, c] * 100
        ax.barh(y, v, height=0.62, color=col)
        if lo:
            ax.plot([m.loc[key, lo] * 100, m.loc[key, hi] * 100], [y, y], color=INK, linewidth=0.8)
        ax.text((m.loc[key, hi] * 100 if lo else v) + top * 0.02, y, f"{round(v + 1e-6, 1):.1f}", va="center", fontsize=7.3, color=INK)
    ax.set_xlim(0, top * 1.12); ax.set_title(title, loc="left", fontsize=8.4, color=INK, pad=5)
    ax.grid(True, axis="x", color=GRID, linewidth=0.5); ax.set_axisbelow(True)
    for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
    ax.tick_params(colors=MUTED, labelsize=7.5, width=0.6, left=False)
axes[0].set_yticks(ys); axes[0].set_yticklabels([lab for _, lab, _ in rows], fontsize=7.8)
for t in axes[0].get_yticklabels(): t.set_color(INK)
fig.subplots_adjust(left=0.24, right=0.99, top=0.88, bottom=0.1)
fig.savefig("fig_protocol_gain.pdf"); fig.savefig("fig_protocol_gain.png", dpi=220)
