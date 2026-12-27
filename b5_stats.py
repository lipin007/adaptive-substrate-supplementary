#!/usr/bin/env python3
import csv, math, random, statistics as st
from collections import defaultdict
import os
BASE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(BASE, 'b5_results.csv'))))
for r in rows:
    r['theta'] = float(r['theta']); r['T'] = float(r['T_star']); r['P'] = float(r['P_ev'])
main = sorted({r['theta'] for r in rows if r['theta'] <= 0.2})
def ols(xs, ys):
    n = len(xs); mx = sum(xs)/n; my = sum(ys)/n
    b = sum((x-mx)*(y-my) for x, y in zip(xs, ys))/sum((x-mx)**2 for x in xs)
    a = my-b*mx
    ss_res = sum((y-(a+b*x))**2 for x, y in zip(xs, ys)); ss_tot = sum((y-my)**2 for y in ys)
    return b, a, 1-ss_res/ss_tot
print('== per-theta T* mean/sd (5 seeds) ==')
mt = {}
for th in main:
    v = [r['T'] for r in rows if r['theta'] == th]
    mt[th] = st.mean(v)
    print(f'theta={th}: {st.mean(v):.4f} +/- {st.stdev(v):.4f}')
print('== per-seed slopes (8pt) ==')
slopes = []
for s in sorted({r['seed'] for r in rows if r['theta'] <= 0.2}):
    pts = sorted([(r['theta'], r['T']) for r in rows if r['seed'] == s and r['theta'] <= 0.2])
    xs, ys = zip(*pts)
    b, a, r2 = ols(xs, ys); slopes.append(b)
    print(f'seed {s}: slope={b:.4f} intercept={a:.4f} R2={r2:.5f}')
print(f'slope mean={st.mean(slopes):.4f} sd={st.stdev(slopes):.4f}')
random.seed(7)
boot = []
for _ in range(10000):
    samp = random.choices(slopes, k=len(slopes))
    boot.append(st.mean(samp))
boot.sort()
print(f'bootstrap 95% CI [{boot[250]:.4f}, {boot[9750]:.4f}]')
print('== JT favorable pairs (all rows, theta_i<theta_j) ==')
vals = [(r['theta'], r['P']) for r in rows]
fav = tot = 0
for i in range(len(vals)):
    for j in range(len(vals)):
        if vals[i][0] < vals[j][0]:
            tot += 1
            if vals[i][1] < vals[j][1]: fav += 1
print(f'JT favorable pairs {fav}/{tot}')
print('== paired sign counts ==')
for a, b in [(0.05, 0.10), (0.15, 0.10), (0.15, 0.20), (0.30, 0.60)]:
    w = t = 0
    for s in sorted({r['seed'] for r in rows}):
        pa = [r['P'] for r in rows if r['seed'] == s and abs(r['theta']-a) < 1e-9]
        pb = [r['P'] for r in rows if r['seed'] == s and abs(r['theta']-b) < 1e-9]
        if pa and pb:
            t += 1
            if pb[0] > pa[0]: w += 1
    print(f'P({b}) > P({a}): {w}/{t}')
print('== segmented breakpoint (13-pt means) ==')
allt = sorted({r['theta'] for r in rows})
ma = {th: st.mean([r['P'] for r in rows if r['theta'] == th]) for th in allt}
def seg_sse(ths, m, t1):
    x1 = [t for t in ths if t <= t1]; y1 = [m[t] for t in x1]
    x2 = [t for t in ths if t > t1]; y2 = [m[t] for t in x2]
    sse = 0
    if len(x1) > 1:
        b, a, _ = ols(x1, y1); sse += sum((y-(a+b*x))**2 for x, y in zip(x1, y1))
    if len(x2) > 1:
        b, a, _ = ols(x2, y2); sse += sum((y-(a+b*x))**2 for x, y in zip(x2, y2))
    return sse
cands = [t for t in allt if 0.05 <= t <= 0.35]
best = min(cands, key=lambda t: seg_sse(allt, ma, t))
b, a, _ = ols(allt, [ma[t] for t in allt])
single = sum((y-(a+b*x))**2 for x, y in zip(allt, [ma[t] for t in allt]))
print(f'best breakpoint={best} seg SSE={seg_sse(allt, ma, best):.5f} single-line SSE={single:.5f}')
