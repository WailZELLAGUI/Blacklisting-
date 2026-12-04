"""Figure of Section 7.5: timing of the simulator against the real data.
(a) ScamSniffer: share of the pairs (seed, deposit address) that have received money at tau, tau + 7 and tau + 30 days;
    real pairs (data/thesis.json real.timing.scamsniffer.reached) against simulated pairs of involved accounts
    (research/optionB/results19/timing_validation.csv, model "alert").
(b) Share of the money sent by the seed before its listing date: real ScamSniffer seeds (1 - 66.2 % sent after
    listing, realdata/bq/README.md) and real Tether addresses (84.4 % of the USDT received sent before the freeze,
    real.timing.tether.gone_before) against the simulated seeds (traced_sent_before_tau, models "alert" and "freeze").
Usage: python3 make_timing_fig.py REPO_ROOT"""
import sys, json, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = sys.argv[1]
plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "cm", "font.size": 9, "axes.linewidth": 0.6})
INK, MUTED, GRID, REAL, SIM = "#191919", "#666666", "#e6e6e6", "#191919", "#0072B2"
real = json.load(open(f"{R}/data/thesis.json"))["real"]["timing"]
tv = pd.read_csv(f"{R}/research/optionB/results19/timing_validation.csv").set_index("model")
fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.7), gridspec_kw=dict(width_ratios=[1.25, 1], wspace=0.35))
x = [0, 7, 30]
rr = [100 * real["scamsniffer"]["reached"][k] for k in ("0", "7", "30")]
ss = [100 * tv.loc["alert", c] for c in ("arrived_by_tau", "by_tau7", "by_tau30")]
a.plot(x, rr, "-o", color=REAL, ms=5, lw=1.4, label="real (ScamSniffer)")
a.plot(x, ss, "--o", color=SIM, ms=5, lw=1.4, label="simulated")
for xi, r_, s_ in zip(x, rr, ss):
    a.text(xi + 0.8, r_ - 7, f"{r_:.1f}", fontsize=7, color=REAL)
    a.text(xi + 0.8, s_ + (9 if xi == 0 else 4), f"{s_:.1f}", fontsize=7, color=SIM)
a.set_xticks(x); a.set_xticklabels(["listing", "+7 days", "+30 days"])
a.set_ylim(0, 100); a.set_xlim(-2, 36)
a.set_title("(a) Pairs already paid (%)", loc="left", fontsize=8.6, color=INK)
a.legend(frameon=False, fontsize=7.6, loc="lower right")
cats = ["ScamSniffer\nlisting", "Tether\nfreeze"]
rv = [100 * (1 - 0.662), 100 * real["tether"]["gone_before"]]
sv = [100 * tv.loc["alert", "traced_sent_before_tau"], 100 * tv.loc["freeze", "traced_sent_before_tau"]]
h = 0.36
for i, (r_, s_) in enumerate(zip(rv, sv)):
    b.bar(i - h / 2 - 0.02, r_, width=h, color=REAL, label="real" if i == 0 else None)
    b.bar(i + h / 2 + 0.02, s_, width=h, color=SIM, label="simulated" if i == 0 else None)
    b.text(i - h / 2 - 0.02, r_ + 2, f"{r_:.1f}", ha="center", fontsize=7, color=REAL)
    b.text(i + h / 2 + 0.02, s_ + 2, f"{s_:.1f}", ha="center", fontsize=7, color=SIM)
b.set_xticks([0, 1]); b.set_xticklabels(cats, fontsize=8); b.set_ylim(0, 100)
b.set_title("(b) Money already sent (%)", loc="left", fontsize=8.6, color=INK)
b.legend(frameon=False, fontsize=7.6, loc="upper left")
for ax in (a, b):
    ax.grid(True, axis="y", color=GRID, linewidth=0.5); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    ax.tick_params(colors=MUTED, labelsize=8, width=0.6)
fig.subplots_adjust(left=0.07, right=0.98, top=0.88, bottom=0.2)
fig.savefig("fig_timing.pdf"); fig.savefig("fig_timing.png", dpi=220)
print(rr, ss, rv, sv)
