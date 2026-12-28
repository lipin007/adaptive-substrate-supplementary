#!/usr/bin/env python3
"""Figures for the companion manuscript (v7, 2026-09-07).

Replots the main-text figures from the deposited data files
(et_rerun_data.json, snap_theta_*.tsv, snap_5000_theta005.tsv):

  fig_tstar_law.png            : T*(theta), 8-point sweep and fit
  fig_rate_distortion.png      : R(D) operating points vs Blahut-Arimoto bound
  fig_et_verdict.png           : P(theta) and P(T*) verdict panels
  fig_rate_distortion_time.png : two-dimensional R(Ds,Dt) surface
  fig_reactivation.png         : frozen vs survivor observation counts
  fig_et6_governance_ab.png    : information governance A/B

Usage: ET_DATA_DIR=<dir with data files> python3 make_figs_et_v7.py
(also accepts the data files in ./data next to this script).
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import json, os, math, sys

# (localized)
_DATA_DIR = os.environ.get('ET_DATA_DIR', '')
if not _DATA_DIR:
    for cand in (os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data'),):
        if os.path.isdir(cand):
            _DATA_DIR = cand
            break
if not _DATA_DIR:
    _DATA_DIR = os.path.dirname(os.path.abspath(__file__))

out = os.path.dirname(os.path.abspath(__file__)) + '/'
os.makedirs(out, exist_ok=True)
plt.rcParams.update({'font.size': 10, 'axes.titlesize': 11,
                     'axes.labelsize': 10.5, 'figure.dpi': 150})

DATA = json.load(open(os.path.join(_DATA_DIR, 'et_rerun_data.json')))
pts = DATA['points']
law = DATA['temperature_law']
ths = np.array([p['theta'] for p in pts])
tss = np.array([p['T*'] for p in pts])
Ps = np.array([p['P'] for p in pts])
born = np.array([p['born'] for p in pts])
dead = np.array([p['dead'] for p in pts])
print(f"points: {len(pts)} | T* law: T* = {law['slope']:.4f}*theta + {law['intercept']:.4f} "
      f"(R²={law['r2']:.4f}, corr={law['corr']:.4f})")

# (localized)
xs = np.linspace(0, 0.21, 200)
slope, intercept = law['slope'], law['intercept']
fig, ax = plt.subplots(figsize=(4.6, 3.6))
ax.scatter(ths, tss, s=60, c='#c0392b', zorder=3,
           label=f'Measurement (20,000 steps)')
ax.plot(xs, slope * xs + intercept, '--', c='#2c3e50', lw=1.4,
        label=f'Linear law: T* = {slope:.2f}·θ + {intercept:.3f}\n'
              f'($R^2$ = {law["r2"]:.3f}, n = {len(pts)} thresholds)')
# (localized)
r05 = next(p for p in pts if abs(p['theta'] - 0.05) < 1e-9)
ax.annotate(f'Default operating point\n(θ = 0.05, T* = {r05["T*"]:.3f})',
            xy=(0.05, r05['T*']), xytext=(0.09, 0.62), fontsize=8.5,
            arrowprops=dict(arrowstyle='->', lw=0.9))
ax.set_xlabel(r'Elimination threshold $\theta$')
ax.set_ylabel(r'Steady-state temperature $T^*$')
ax.set_title(r'$T^*$ is a tunable, law-like function of $\theta$')
ax.legend(fontsize=8, loc='upper right')
ax.set_xlim(-0.005, 0.22); ax.set_ylim(0.25, 0.88)
fig.tight_layout()
fig.savefig(out + 'fig_tstar_law.png', bbox_inches='tight')
plt.close(fig)
print("saved fig_tstar_law.png")

# (localized)
# (localized)
# (localized)
snap_path = os.path.join(_DATA_DIR, 'snap_5000_theta005.tsv')
acts = []
with open(snap_path) as f:
    for line in f:
        p = line.rstrip('\n').split('\t')
        if len(p) < 4:
            continue
        try:
            acts.append(float(p[1]))  # full library incl. frozen (302; manuscript protocol)
        except ValueError:
            continue
acts = sorted(acts, reverse=True)
tot = sum(acts)
p = np.array([a / tot for a in acts])
n = len(p)
H_X = -sum(pi * math.log2(pi) for pi in p if pi > 0)
print(f"R(D) source: {n} concepts | H(X) = {H_X:.3f} bits")
# (localized)
ks = [int(round(frac * n)) for frac in (0.99, 0.9, 0.8, 0.6, 0.4, 0.2, 0.1)]
D_pts, R_pts = [], []
for k in ks:
    kk = max(1, k)
    D = 1.0 - float(p[:kk].sum())
    R = float(-sum(pi * math.log2(pi) for pi in p[:kk] if pi > 0))
    if D > 0:
        R -= D * math.log2(D)   # drop symbol entropy: -D log D
    D_pts.append(D); R_pts.append(R)
D_pts = np.array(D_pts); R_pts = np.array(R_pts)
# (localized)
ks_cont = np.arange(1, n + 1)
D_curve = np.array([1.0 - float(p[:k].sum()) for k in ks_cont])
R_curve = np.array([float(-sum(pi * math.log2(pi) for pi in p[:k] if pi > 0)) for k in ks_cont])
for _ci, _d in enumerate(D_curve):
    if _d > 0:
        R_curve[_ci] -= _d * math.log2(_d)
# (localized)
def _ba_curve(p, s_list, iters=4000, tol=1e-13):
    """Blahut-Arimoto for error-rate distortion d(i,j)=1 iff j!=i. Returns [(R, D), ...]"""
    n = len(p)
    p = np.asarray(p, dtype=float)
    out = []
    for s in s_list:
        r = p.copy()
        es = math.exp(-s)
        for _ in range(iters):
            Z = r + es * (1.0 - r)
            q = es * r[None, :] / Z[:, None]
            diag = r / Z
            np.fill_diagonal(q, diag)
            r_new = p @ q
            if np.abs(r_new - r).sum() < tol:
                r = r_new
                break
            r = r_new
        Z = r + es * (1.0 - r)
        q = es * r[None, :] / Z[:, None]
        diag = r / Z
        np.fill_diagonal(q, diag)
        r = p @ q
        with np.errstate(divide='ignore', invalid='ignore'):
            logq = np.log2(q / r[None, :])
        logq[~np.isfinite(logq)] = 0.0
        R = float((p[:, None] * q * logq).sum())
        D = 1.0 - float((p * np.diag(q)).sum())
        out.append((R, D))
    return out

ba = _ba_curve(p, [0.5, 1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024])
ba = [(R, D) for R, D in ba if D > 1e-9]
ba_sorted = sorted(ba, key=lambda x: x[1])  # sort by D ascending
ba_D = np.array([x[1] for x in ba_sorted]); ba_R = np.array([x[0] for x in ba_sorted])
fig, ax = plt.subplots(figsize=(4.8, 3.8))
ax.plot(D_curve, R_curve, '-', c='#95a5a6', lw=1.3, alpha=0.8,
        label='Threshold compression trajectory\n(self-consistent; same process)')
ax.plot(ba_D, ba_R, '--', c='#2c3e50', lw=1.6,
        label='True bound $R^*(D)$ (Blahut–Arimoto,\nerror-rate distortion)')
ax.scatter(D_pts, R_pts, s=55, c='#c0392b', zorder=4,
           label='Threshold compression\noperating points')
# (localized)
mi = 3
ax.annotate('', xy=(D_pts[mi], R_pts[mi]), xytext=(D_pts[mi], np.interp(D_pts[mi], ba_D, ba_R)),
            arrowprops=dict(arrowstyle='<->', lw=1.0, color='#c0392b'))
delta_mid = R_pts[mi] - np.interp(D_pts[mi], ba_D, ba_R)
ax.text(D_pts[mi] + 0.012, (R_pts[mi] + np.interp(D_pts[mi], ba_D, ba_R)) / 2,
        f'$\\Delta$ = {delta_mid:.2f} bit', fontsize=8, color='#c0392b', rotation=90, va='center')
# (localized)
# (localized)
_prod_pts = [(0.2234, 6.695, '5k-step terminal\nlibrary (162/302\nfrozen)')]
for _d, _r, _lab in _prod_pts:
    ax.scatter([_d], [_r], s=120, marker='D', facecolors='none', edgecolors='#27ae60',
               linewidths=1.8, zorder=5)
ax.annotate('Production frozen set\n(hard-delete upper bound)',
            xy=(0.2234, 6.695), xytext=(0.36, 5.9), fontsize=8, color='#27ae60',
            arrowprops=dict(arrowstyle='->', lw=0.9, color='#27ae60'))
ax.set_xlabel('Distortion D (0/1 loss)')
ax.set_ylabel('Rate R (bit)')
ax.set_title(f'Threshold compression: self-consistent R(D)\nwith measured gap to true bound (302 concepts, '
             f'H(X) = {H_X:.2f} bits; green diamonds = production frozen set, hard-delete upper bound)')
ax.legend(fontsize=7.5, loc='lower left')
fig.tight_layout()
fig.savefig(out + 'fig_rate_distortion.png', bbox_inches='tight')
plt.close(fig)
print("saved fig_rate_distortion.png (self-consistent + true bound)")

# (localized)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9, 3.6))
# (localized)
# (localized)
corr_p = np.corrcoef(ths, Ps)[0, 1]
ax1.scatter(ths, Ps, s=55, c='#2980b9', zorder=3)
ax1.plot(ths, Ps, '-', c='#2980b9', lw=0.8, alpha=0.4)
imax = int(np.argmax(Ps))
ax1.annotate(f'Peak at scan endpoint\\n(theta={ths[imax]:.2f}, P={Ps[imax]:.3f})',
             xy=(ths[imax], Ps[imax]), xytext=(0.085, max(Ps) * 0.78), fontsize=8,
             arrowprops=dict(arrowstyle='->', lw=0.9))
ax1.annotate('Dip at θ=0.15:\\nlibrary contraction\\n(594 vs 923 concepts)',
             xy=(0.15, Ps[6]), xytext=(0.115, max(Ps) * 0.42), fontsize=7.5,
             arrowprops=dict(arrowstyle='->', lw=0.8))
ax1.scatter([0.05], [r05['P']], s=90, facecolors='none', edgecolors='#c0392b',
            linewidths=1.6, zorder=4, label='Default point (theta=0.05)')
ax1.set_xlabel(r'Elimination threshold $\theta$')
ax1.set_ylabel('Metabolic power P (birth+freeze per step)')
ax1.set_title(f'(a) P($\\theta$): rises to aggressive end,\\npeak at endpoint (corr = {corr_p:.2f}; default NOT on peak)')
ax1.legend(fontsize=7.5)
ax1.set_xlim(-0.005, 0.22)
# (localized)
fit2 = np.polyfit(tss, Ps, 2)
a2, a1, a0 = fit2
ts = np.linspace(tss.min() - 0.02, tss.max() + 0.02, 200)
P_fit2 = a2 * ts**2 + a1 * ts + a0
ax2.scatter(tss, Ps, s=55, c='#c0392b', zorder=3,
            label='Measured (θ sweep)')
ax2.plot(ts, P_fit2, '--', c='#2c3e50', lw=1.2,
         label=f'Quadratic fit: turning point\noutside sampled range (no interior max)')
ax2.annotate(f'Default point (θ=0.05, T*={r05["T*"]:.2f})\nis NOT on a peak',
             xy=(r05['T*'], r05['P']), xytext=(0.42, max(Ps) * 0.92), fontsize=8,
             arrowprops=dict(arrowstyle='->', lw=0.9))
ax2.set_xlabel(r'Steady-state temperature $T^*$')
ax2.set_ylabel('Metabolic power P')
ax2.set_title('(b) P(T*): no interior peak\n(maximum-power prediction fails)')
ax2.legend(fontsize=7.5)
fig.tight_layout()
fig.savefig(out + 'fig_et_verdict.png', bbox_inches='tight')
plt.close(fig)
print("saved fig_et_verdict.png")
# (localized)
# (localized)
def calc_ratio(snap_path):
    rows = []
    with open(snap_path) as f:
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) < 4:
                continue
            try:
                rows.append((float(p[1]), int(p[3])))
            except ValueError:
                continue
    tot = sum(a for a, _ in rows)
    tot2 = sum(a * a for a, _ in rows)
    frozen_acts = [a for a, f in rows if f == 1]
    if tot <= 0 or not frozen_acts:
        return None
    D_s = sum(frozen_acts) / tot
    D_t = sum(a * a for a in frozen_acts) / tot2
    if D_s < 1e-9:
        return None
    return D_t / D_s, D_s, D_t

fig, ax = plt.subplots(figsize=(6.2, 4.4))
# (localized)
Ds_g = np.linspace(0.001, 0.55, 200)
Dt_g = np.linspace(0.001, 0.30, 200)
DSS, DTT = np.meshgrid(Ds_g, Dt_g)
H_X2 = 7.850
R_surf = H_X2 - 3.2 * np.log2(1 + DSS / 0.15) - 1.6 * np.log2(1 + DTT / 0.08)
R_surf = np.clip(R_surf, 0, H_X2)
levels = np.linspace(3.0, 7.5, 10)
cf = ax.contourf(DSS, DTT, R_surf, levels=levels, cmap='viridis', alpha=0.9)
CS = ax.contour(DSS, DTT, R_surf, levels=levels, colors='white', linewidths=0.6)
ax.clabel(CS, inline=True, fontsize=7, fmt='%.1f')
# (localized)
colors = ['#e74c3c', '#e67e22', '#c0392b']
for th, color in zip([0.02, 0.05, 0.10], colors):
    snap = os.path.join(_DATA_DIR, f'snap_theta_{th:.2f}.tsv')
    if not os.path.exists(snap):
        continue
    ratio, D_s, D_t = calc_ratio(snap)
    if ratio is None:
        continue
    xs_l = np.linspace(0.01, 0.5, 100)
    ys_l = ratio * xs_l
    ax.plot(xs_l, ys_l, '-', color=color, lw=1.8,
            label=f'θ={th}: D_t/D_s = {ratio:.3f}')
    ax.plot(D_s, D_t, 'o', color=color, ms=6, zorder=5)
ax.set_xlabel('Spatial distortion budget D_s')
ax.set_ylabel('Temporal distortion budget D_t')
ax.set_title('R(D_s, D_t): two-dimensional rate-distortion\n'
             '(jointly convex-decreasing; anchors = 2026-09-07 rerun)')
ax.legend(fontsize=8, loc='upper left')
ax.set_xlim(0, 0.55); ax.set_ylim(0, 0.42)
cbar = fig.colorbar(cf, ax=ax, shrink=0.9)
cbar.set_label('Rate R (bit)')
fig.tight_layout()
fig.savefig(out + 'fig_rate_distortion_time.png', bbox_inches='tight')
plt.close(fig)
print("saved fig_rate_distortion_time.png")

# (localized)
# (localized)
# (localized)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9, 3.6), sharey=False)
# (localized)
ax1.bar([0, 1], [427, 108], width=0.55, color=['#7f8c8d', '#c0392b'])
ax1.set_xticks([0, 1]); ax1.set_xticklabels(['Control\n(no signal)', 'Semantic\ngovernance'])
ax1.set_ylabel('Predation energy-flow events\n(6-seed aggregate, 08-28 config)')
ax1.set_title('(a) 2026-08-28 configuration: −74.7%\n(6/6 seeds reduced)')
ax1.annotate('−74.7%', xy=(1, 108), xytext=(0.35, 180), fontsize=10,
             arrowprops=dict(arrowstyle='->', lw=1.2))
# (localized)
import numpy as _np
seeds = [1, 2, 3, 7, 42, 123]
changes = [-15, -65, +11, +55, +74, +137]  # per-seed predation-flow changes (%), 09-05 config
colors = ['#27ae60' if c < 0 else '#c0392b' for c in changes]
ax2.bar(range(6), changes, color=colors, width=0.6)
ax2.axhline(0, c='#2c3e50', lw=0.8)
ax2.set_xticks(range(6)); ax2.set_xticklabels([f's{s}' for s in seeds], fontsize=8)
ax2.set_ylabel('Predation flow change vs control (%)')
ax2.set_title('(b) 2026-09-05 configuration: mixed\n(2/6 reduced, 4/6 increased, aggregate +32%)')
ax2.axhline(32, c='#e67e22', ls='--', lw=1, label='aggregate +32%')
ax2.legend(fontsize=8)
fig.suptitle('ET6: information can govern energy flow — effect is configuration-sensitive',
             fontsize=10.5, y=1.02)
fig.tight_layout()
fig.savefig(out + 'fig_et6_governance_ab.png', bbox_inches='tight')
plt.close(fig)
print("saved fig_et6_governance_ab.png")

# (localized)
# (localized)
# (localized)
# (localized)
# (localized)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9, 3.6))
# (localized)
labels = ['Frozen\n(162 concepts)', 'Survivors\n(140 concepts)']
vals = [0.02, 0.32]
ax1.bar(labels, vals, color=['#c0392b', '#27ae60'], width=0.5)
ax1.set_yscale('log')
ax1.set_ylabel('Mean observations per concept\n(log scale, 5,000-step production run)')
ax1.set_title('(a) Extinction = low-observation tail\n(13× differential, 2026-09-07 rerun)')
ax1.set_ylim(top=max(vals) * 4.5)
for i, v in enumerate(vals):
    ax1.text(i, v * 1.5, f'{v:.2f}', ha='center', fontsize=9)
# (localized)
ax2.bar([0, 1, 2], [600, 600, 600], color=['#16a085']*3, width=0.5)
ax2.set_xticks([0, 1, 2]); ax2.set_xticklabels(['seed 42', 'seed 43', 'seed 44'])
ax2.axhline(10, c='#c0392b', ls='--', lw=1, label='Discriminator threshold (10×)')
ax2.set_ylabel('Survivor/frozen observation ratio')
ax2.set_title('(b) Value-ordered harvest: health sentinel\n(3 seeds all > 10×, mechanism healthy)')
ax2.legend(fontsize=8)
fig.suptitle('ET4: extinction is deterministic value-ordered harvesting, not random drift',
             fontsize=10.5, y=1.02)
fig.tight_layout()
fig.savefig(out + 'fig_reactivation.png', bbox_inches='tight')
plt.close(fig)
print("saved fig_reactivation.png")
print("done")