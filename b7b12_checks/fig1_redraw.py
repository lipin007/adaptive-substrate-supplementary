#!/usr/bin/env python3
# B7: Fig.1 重绘 (M2 处置) — 5-seed/3-seed means + 95% bootstrap CI, 13 points,
# break region 0.08-0.30 shading, no 'peak' language, no stale numbers.
import csv, math, random, statistics as st
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = "/home/lipin/.openclaw/workspace/ET_thermodynamics_HUB/04_实验数据与重跑资产"
FIGDIR = "/home/lipin/.openclaw/workspace/info_theory_lab/knowledge/paper_trilogy_figs"
rows = list(csv.DictReader(open(BASE + "/b5_multiseed/b5_results.csv")))
for r in rows:
    r["theta"] = float(r["theta"]); r["P"] = float(r["P_ev"]); r["T"] = float(r["T_star"])

def boot_ci(vals, iters=10000, seed=7):
    rng = random.Random(seed)
    n = len(vals)
    boot = sorted(st.mean(rng.choices(vals, k=n)) for _ in range(iters))
    return st.mean(vals), boot[int(0.025*iters)], boot[int(0.975*iters)]

thetas = sorted(set(r["theta"] for r in rows))
mean_P, lo_P, hi_P, mean_T, lo_T, hi_T = {}, {}, {}, {}, {}, {}
for th in thetas:
    ps = [r["P"] for r in rows if r["theta"] == th]
    ts = [r["T"] for r in rows if r["theta"] == th]
    mean_P[th], lo_P[th], hi_P[th] = boot_ci(ps)
    mean_T[th], lo_T[th], hi_T[th] = boot_ci(ts)

fig, (ax, bx) = plt.subplots(1, 2, figsize=(11.2, 4.3), dpi=144)

# panel (a): P(theta)
for seed in sorted(set(r["seed"] for r in rows)):
    pts = sorted([(r["theta"], r["P"]) for r in rows if r["seed"] == seed])
    ax.plot([p[0] for p in pts], [p[1] for p in pts], "-", color="0.78", lw=0.9, zorder=1)
xs = thetas
ax.errorbar(xs, [mean_P[x] for x in xs],
            yerr=[[mean_P[x]-lo_P[x] for x in xs], [hi_P[x]-mean_P[x] for x in xs]],
            fmt="o", color="tab:blue", ms=5.5, lw=1.6, capsize=3, zorder=3,
            label="per-theta mean +/- 95% bootstrap CI")
ax.axvspan(0.08, 0.20, color="tab:orange", alpha=0.10, zorder=0,
           label="break region (LOO 0.08-0.20)")
ax.axvline(0.15, color="tab:orange", ls="--", lw=1.1, zorder=2)
ax.plot([0.05], [mean_P[0.05]], marker="o", ms=11, mfc="none", mec="crimson", mew=1.8, zorder=4,
        label="default operating point")
ax.annotate("rising branch", xy=(0.09, 0.028), xytext=(0.10, 0.022),
            fontsize=9, color="0.25")
ax.annotate("broad maximum 0.30-0.60 (peak unresolved)", xy=(0.30, 0.066), xytext=(0.30, 0.066),
            fontsize=9, color="0.25")
ax.set_xlabel("Elimination threshold $\\theta$", fontsize=11)
ax.set_ylabel("Metabolic power $P$ (events per step)", fontsize=11)
ax.set_title("(a) $P(\\theta)$: rising away from the default; no peak at the operating point", fontsize=10.5)
ax.set_xlim(0.0, 0.64)
ax.set_ylim(0.0, 0.135)
ax.legend(fontsize=8, loc="upper left", framealpha=0.9)

# panel (b): P vs T*
for seed in sorted(set(r["seed"] for r in rows)):
    pts = sorted([(r["T"], r["P"]) for r in rows if r["seed"] == seed])
    bx.plot([p[0] for p in pts], [p[1] for p in pts], ".", color="0.8", ms=4, zorder=1)
xt = [mean_T[th] for th in thetas]
yt = [mean_P[th] for th in thetas]
bx.errorbar(xt, yt,
            xerr=[[mean_T[t]-lo_T[t] for t in thetas], [hi_T[t]-mean_T[t] for t in thetas]],
            yerr=[[mean_P[t]-lo_P[t] for t in thetas], [hi_P[t]-mean_P[t] for t in thetas]],
            fmt="o", color="tab:blue", ms=5, lw=1.3, capsize=3, zorder=3,
            label="per-theta mean +/- 95% CI")
coef = np.polyfit(xt, yt, 2)
xg = np.linspace(min(xt)-0.02, max(xt)+0.02, 100)
bx.plot(xg, np.polyval(coef, xg), "--", color="0.35", lw=1.2, zorder=2,
        label="quadratic fit on means")
vx = -coef[1]/(2*coef[0])
bx.annotate(f"turning point $T^*$={vx:.1f}: outside sampled range", xy=(0.195, 0.010),
            xytext=(0.195, 0.010), fontsize=8.5, color="0.25")
bx.plot([mean_T[0.05]], [mean_P[0.05]], marker="o", ms=11, mfc="none", mec="crimson", mew=1.8, zorder=4,
        label="default operating point")
bx.set_xlabel("Steady-state temperature $T^*$", fontsize=11)
bx.set_ylabel("Metabolic power $P$ (events per step)", fontsize=11)
bx.set_title("(b) $P(T^*)$: no interior maximum over the sampled range", fontsize=10.5)
bx.set_ylim(0.0, 0.135)
bx.legend(fontsize=8, loc="upper right", framealpha=0.9)

plt.tight_layout()
plt.savefig(FIGDIR + "/fig_et_verdict.png")
plt.savefig(FIGDIR + "/fig_et_verdict.pdf")
print("WROTE", FIGDIR + "/fig_et_verdict.png")
print("vertex T* =", round(vx, 3))
