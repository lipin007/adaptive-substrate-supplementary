#!/usr/bin/env python3
import csv, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
def ols(xs, ys):
    n = len(xs); mx = sum(xs)/n; my = sum(ys)/n
    b = sum((x-mx)*(y-my) for x, y in zip(xs, ys))/sum((x-mx)**2 for x in xs)
    a = my-b*mx
    ss_res = sum((y-(a+b*x))**2 for x, y in zip(xs, ys)); ss_tot = sum((y-my)**2 for y in ys)
    return b, a, 1-ss_res/ss_tot
print('cap   slope     intercept  R2       P(0.05)  P(0.10)  dir')
for cap in ['050','080','095','099','100']:
    p = os.path.join(BASE, f'cap{cap}', 'b5_results.csv')
    if not os.path.exists(p):
        print(f'cap{cap}: NO CSV (cap095 holds control point only; baseline from B5)'); continue
    rows = list(csv.DictReader(open(p)))
    pts = sorted([(float(r['theta']), float(r['T_star'])) for r in rows])
    if len(pts) < 4:
        print(f'cap{cap}: {len(pts)} pt(s) only'); continue
    xs, ys = zip(*pts)
    b, a, r2 = ols(xs, ys)
    P = {float(r['theta']): float(r['P_ev']) for r in rows}
    direction = 'UP' if P.get(0.10, 0) > P.get(0.05, 0) else 'DOWN!'
    print(f'{cap}  {b:8.4f}  {a:8.4f}  {r2:.5f}  {P.get(0.05,0):.4f}   {P.get(0.10,0):.4f}   {direction}')
