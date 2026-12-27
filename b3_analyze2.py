#!/usr/bin/env python3
import os, math, random
from collections import defaultdict

BASE = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'b3_trans')

def load(run, windowed=False):
    snaps = defaultdict(dict)
    for line in open(os.path.join(BASE, run, 'trans.tsv'), encoding='utf-8'):
        parts = line.rstrip('\n').split('\t')
        if len(parts) != 4:
            continue
        snaps[int(parts[0])][(parts[1], parts[2])] = int(parts[3])
    times = sorted(snaps)
    mats = []
    prev = {}
    for t in times:
        if windowed:
            cur = snaps[t]
            mat = {k: cur.get(k, 0) - prev.get(k, 0) for k in set(cur) | set(prev)}
            mat = {k: v for k, v in mat.items() if v > 0}
            prev = cur
        else:
            mat = snaps[t]
        mats.append((t, mat))
    return mats

def frac_A_C(mat):
    T = sum(mat.values())
    if T <= 0:
        return 0.0, 0.0, 0.0, 0.0
    pa = defaultdict(float)
    pb = defaultdict(float)
    pab = {}
    for (a, b), n in mat.items():
        pr = n / T
        pab[(a, b)] = pr
        pa[a] += pr
        pb[b] += pr
    I = 0.0
    for (a, b), pr in pab.items():
        if pr > 0 and pa[a] > 0 and pb[b] > 0:
            I += pr * math.log2(pr / (pa[a] * pb[b]))
    H = -sum(pr * math.log2(pr) for pr in pb.values() if pr > 0)
    frac = I / H if H > 0 else 0.0
    return T, I, H, frac

def spearman(xs, ys):
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        rk = [0.0] * len(v)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
                j += 1
            avg = (i + j) / 2.0 + 1.0
            for k in range(i, j + 1):
                rk[order[k]] = avg
            i = j + 1
        return rk
    rx = ranks(xs)
    ry = ranks(ys)
    n = len(xs)
    mx = sum(rx) / n
    my = sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else 0.0

def rho_p(xs, ys):
    rho = spearman(xs, ys)
    random.seed(7)
    y2 = list(ys)
    ge = 0
    N = 5000
    for _ in range(N):
        random.shuffle(y2)
        if spearman(xs, y2) >= rho:
            ge += 1
    return rho, ge / N

def traj_report(run, windowed):
    mats = load(run, windowed)
    rows = []
    for t, mat in mats:
        T, I, H, frac = frac_A_C(mat)
        rows.append((t, T, I, H, frac))
        label = 'win' if windowed else 'cum'
        print(f'  {label} t={t:6d} T={T:9d} I={I:.4f} H={H:.4f} A/C={frac:.4f}')
    xs = [r[0] for r in rows]
    ys = [r[4] for r in rows]
    if len(ys) < 4:
        return None
    rho, pv = rho_p(xs, ys)
    deltas = [ys[i + 1] - ys[i] for i in range(len(ys) - 1)]
    first3 = sum(deltas[:3])
    last3 = sum(deltas[-3:])
    sat = abs(last3) < 0.2 * abs(first3) if first3 != 0 else True
    print(f'  -> rho={rho:.3f} p={pv:.4f} sat={sat} first3d={first3:.4f} last3d={last3:.4f}')
    return rho, pv, sat

print('=== PRIMARY (preregistered): cumulative A/C trajectory ===')
primary = {}
for tag in ['s42_t0.05_tr', 's42_t0.10_tr', 's42_t0.20_tr']:
    print(tag)
    primary[tag] = traj_report(tag, windowed=False)
sup = sum(1 for v in primary.values() if v and v[0] > 0.8 and v[1] < 0.05 and v[2])
neg = sum(1 for v in primary.values() if v and v[0] <= 0)
print(f'PRIMARY: supported={sup}/3 non-rising={neg}/3')
if sup >= 2:
    print('PRIMARY VERDICT: SUPPORTED')
elif neg >= 2:
    print('PRIMARY VERDICT: REFUTED (cumulative reading)')
else:
    print('PRIMARY VERDICT: PARTIAL')
print()
print('=== SECONDARY (exploratory, post-hoc): windowed A/C trajectory ===')
for tag in ['s42_t0.05_tr', 's42_t0.10_tr', 's42_t0.20_tr']:
    print(tag)
    traj_report(tag, windowed=True)
