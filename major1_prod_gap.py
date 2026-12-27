#!/usr/bin/env python3
"""Measure the information cost of the production default point's actual
elimination set (Major-1 referee fix).

Motivation: an earlier draft represented the production default by an
off-line compression dial theta' = 0.15 (gap 2.3% of H), without mapping
production thresholds (theta in 0.01-0.20) to that dial. This script
measures the actual frozen set of the production run directly (if
freezing were hard deletion):

  A. 5000-step R(D) source snapshot (snap_5000_theta005.tsv, 302
     concepts; the Section 3.2 / Fig. 2 protocol)
  B. 20,000-step steady-state snapshot (snap_theta_0.05.tsv, 488
     concepts; the production default)

Reports the gap to the Blahut-Arimoto bound and the near-optimality of
the selection (which concepts are frozen) at fixed harvest size.
"""
import math, sys, os
import numpy as np

def load_snap(path):
    rows = []
    with open(path) as f:
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) < 4:
                continue
            try:
                rows.append((float(p[1]), int(p[3])))
            except ValueError:
                continue
    return rows  # [(activity, frozen_flag)]

def ba_curve(p, s_list, iters=4000, tol=1e-13):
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

def interp_R(Dt, ba_sorted):
    if Dt <= ba_sorted[0][1]:
        return ba_sorted[0][0]
    if Dt >= ba_sorted[-1][1]:
        return ba_sorted[-1][0]
    for (R1, D1), (R2, D2) in zip(ba_sorted, ba_sorted[1:]):
        if D1 <= Dt <= D2:
            f = (Dt - D1) / (D2 - D1) if D2 > D1 else 0
            return R1 + f * (R2 - R1)
    return ba_sorted[-1][0]

def hard_delete_cost(p, keep_idx):
    """Hard-delete concepts outside keep_idx: D = 1 - sum p(keep), I = H(keep) + drop-symbol entropy"""
    pk = p[keep_idx]
    keep_mass = pk.sum()
    D = 1.0 - keep_mass
    I = float(-(pk * np.log2(pk)).sum())
    if D > 0:
        I -= D * math.log2(D)
    return D, I

def analyze(name, path):
    print(f"\n{'═'*72}\n=== {name} ({path.split('/')[-1]}) ===")
    rows = load_snap(path)
    acts = np.array([a for a, _ in rows])
    flags = np.array([f for _, f in rows])
    n = len(acts)
    tot = acts.sum()
    p = acts / tot
    order = np.argsort(-acts)
    H_X = float(-(p[p > 0] * np.log2(p[p > 0])).sum())
    n_frozen = int(flags.sum())
    n_alive = n - n_frozen
    print(f"concepts {n} | frozen {n_frozen} ({100*n_frozen/n:.1f}%) | alive {n_alive} | H(X)={H_X:.3f} bit")
    print(f"frozen-set activity: min={acts[flags==1].min():.4f} max={acts[flags==1].max():.4f} "
          f"median={np.median(acts[flags==1]):.4f}")
    print(f"survivor activity: min={acts[flags==0].min():.4f} max={acts[flags==0].max():.4f} "
          f"median={np.median(acts[flags==0]):.4f}")
#
    keep_actual = np.where(flags == 0)[0]
    D_a, I_a = hard_delete_cost(p, keep_actual)
#
    ba = ba_curve(p, [0.5, 1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024])
    ba = [(R, D) for R, D in ba if D > 1e-9]
    ba_sorted = sorted(ba, key=lambda x: x[1])
    R_a = interp_R(D_a, ba_sorted)
    delta_a = I_a - R_a
#
    k = n_alive
    keep_topk = order[:k]
    D_t, I_t = hard_delete_cost(p, keep_topk)
    R_t = interp_R(D_t, ba_sorted)
    delta_t = I_t - R_t
    print(f"\n[production elimination (frozen={n_frozen}, hard-delete assumption)]")
    print(f"  D = {D_a:.4f} | I = {I_a:.3f} bit | R*(D) = {R_a:.3f} | Δ = {delta_a:.3f} bit "
          f"= {100*delta_a/H_X:.1f}% of H")
    print(f"[control: same-size top-k by activity]")
    print(f"  D = {D_t:.4f} | I = {I_t:.3f} bit | R*(D) = {R_t:.3f} | Δ = {delta_t:.3f} bit "
          f"= {100*delta_t/H_X:.1f}% of H")
    print(f"\n-> production vs top-k same size: delta-diff = {delta_a - delta_t:+.3f} bit "
          f"(frozen-by-production vs frozen-by-activity cost difference)")
#
    rank_of_frozen = np.searchsorted(-order, np.where(flags == 1)[0]) if False else None
#
    frozen_idx = np.where(flags == 1)[0]
#
    alive_low = np.where((flags == 0) & (acts < acts[flags==1].max()))[0]
    frozen_high = np.where((flags == 1) & (acts >= acts[flags==0].min()))[0]
    print(f"\nboundary mismatch: alive but activity<frozen max: {len(alive_low)} | frozen but activity>=survivor min: {len(frozen_high)}")
    return dict(n=n, n_frozen=n_frozen, n_alive=n_alive, H=H_X, D=D_a, I=I_a, R=R_a,
                delta=delta_a, delta_pct=100*delta_a/H_X, D_t=D_t, I_t=I_t, delta_t=delta_t,
                delta_topk_pct=100*delta_t/H_X)

results = {}
for name, path in [
    ("R(D) source snapshot (5000-step theta=0.05; Fig. 2 protocol)", "snap_5000_theta005.tsv"),
    ("production steady-state snapshot (20000-step theta=0.05; ET2 protocol)", "snap_theta_0.05.tsv"),
]:
    if os.path.exists(path):
        results[name] = analyze(name, path)
    else:
        print(f"missing {path}")
import os
