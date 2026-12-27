#!/usr/bin/env python3
"""Verify the true rate-distortion bound: Blahut-Arimoto R*(D) under
error-rate distortion vs threshold-compression operating points.

Fixes the distortion-definition bug of an earlier implementation:
  old: d(i,j) = 1 iff j == drop symbol (retaining any non-own symbol
       costs nothing -> cross-talk free -> R collapses to 0)
  new: d(i,j) = 1 iff j != i (error-rate/Hamming distortion; dropping a
       symbol = reconstructing to the wrong symbol, distortion 1)

Standard Blahut-Arimoto iteration; see manuscript Section 3.2 for the
two operating-point families (top-k retention, threshold truncation).
"""
import sys, math
import numpy as np

def load_snap(path):
    rows = []
    with open(path) as f:
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) < 4:
                continue
            try:
                rows.append(float(p[1]))
            except ValueError:
                continue
    return rows

def ba_curve(p, s_list, iters=4000, tol=1e-13):
    """Vectorized BA for error-rate distortion. Returns [(R, D), ...]"""
    n = len(p)
    p = np.asarray(p, dtype=float)
    out = []
    for s in s_list:
        r = p.copy()  #
        es = math.exp(-s)
        for _ in range(iters):
            # Z_i = r_i + e^{-s}(1 - r_i)
            Z = r + es * (1.0 - r)
            #
            #
            q = es * r[None, :] / Z[:, None]      # (n,n)
            diag = r / Z
            np.fill_diagonal(q, diag)
            r_new = p @ q
            if np.abs(r_new - r).sum() < tol:
                r = r_new
                break
            r = r_new
        # R = I(X;X̂) = Σ_i p_i Σ_j q_ji log(q_ji / r_j)
        q = es * r[None, :] / Z[:, None]
        diag = r / Z
        np.fill_diagonal(q, diag)
        r_new = p @ q
        r = r_new
        with np.errstate(divide='ignore', invalid='ignore'):
            logq = np.log2(q / r[None, :])
        logq[~np.isfinite(logq)] = 0.0
        R = float((p[:, None] * q * logq).sum())
        D = 1.0 - float((p * np.diag(q)).sum())   #
        out.append((R, D))
    return out

def thresh_points(acts, fracs):
    """Threshold-compression operating points: top-k retention. I = -sum_keep p log p - D log D, D = 1 - sum_keep p"""
    acts = sorted(acts, reverse=True)
    tot = sum(acts)
    p = np.array([a / tot for a in acts])
    n = len(p)
    pts = []
    for frac in fracs:
        k = max(1, int(round(frac * n)))
        pk = p[:k]
        keep_mass = pk.sum()
        D = 1.0 - keep_mass
        I = float(-(pk * np.log2(pk)).sum())
        if D > 0:
            I -= D * math.log2(D)
        pts.append((D, I, k))
    return pts

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else 'snap.tsv'
    acts = load_snap(path)
    tot = sum(acts)
    p = np.array([a / tot for a in acts])
    n = len(p)
    H = float(-(p * np.log2(p)).sum())
    print(f'source: {n} concepts | H(X) = {H:.4f} bit | pmax = {p.max():.5f} (~1/n={1/n:.5f})')
    print()

    #
    s_list = [0.5, 1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024]
    ba = ba_curve(p, s_list)
    #
    ba = [(R, D) for R, D in ba if D > 1e-9]
    print('--- BA lower bound R*(D) (error-rate distortion) ---')
    print(f'{"s":>6} | {"R*(bit)":>9} | {"D":>8}')
    for s, (R, D) in zip(s_list, ba):
        print(f'{s:>6.1f} | {R:>9.4f} | {D:>8.5f}')

    #
    fracs = (0.99, 0.9, 0.8, 0.6, 0.4, 0.2, 0.1)
    tp = thresh_points(acts, fracs)
    print()
    print('--- threshold-compression operating points vs BA bound ---')
    print(f'{"frac":>5} | {"D":>8} | {"I(bit)":>9} | {"R*(D) interp":>13} | {"delta=I-R*":>11}')
    #
    ba_sorted = sorted(ba, key=lambda x: x[1])  #
    def interp_R(Dt):
        if Dt <= ba_sorted[0][1]:
            return ba_sorted[0][0]
        if Dt >= ba_sorted[-1][1]:
            return ba_sorted[-1][0]
        for (R1, D1), (R2, D2) in zip(ba_sorted, ba_sorted[1:]):
            if D1 <= Dt <= D2:
                f = (Dt - D1) / (D2 - D1) if D2 > D1 else 0
                return R1 + f * (R2 - R1)
        return ba_sorted[-1][0]
    worst = 0.0
    for frac, (D, I, k) in zip(fracs, tp):
        Rs = interp_R(D)
        delta = I - Rs
        worst = max(worst, delta)
        verdict = 'd≈0 (optimal)' if delta < 1e-6 else ('d small (near-optimal)' if delta < 0.1 else 'd large (suboptimal)')
        print(f'{frac:>5.2f} | {D:>8.5f} | {I:>9.4f} | {Rs:>10.4f} | {delta:>9.4f} | {verdict}')
    print(f'\nworst delta = {worst:.4f} bit (H={H:.3f}, {100*worst/H:.2f}% of H)')

if __name__ == '__main__':
    main()
