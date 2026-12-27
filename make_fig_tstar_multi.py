#!/usr/bin/env python3
import csv, math, random, statistics as st
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
BASE = __import__('os').path.dirname(__import__('os').path.abspath(__file__))
rows = list(csv.DictReader(open(BASE + '/b5_results.csv')))
for r in rows:
    r['theta'] = float(r['theta']); r['T'] = float(r['T_star'])
main = sorted({r['theta'] for r in rows if r['theta'] <= 0.2})
random.seed(7)
means, lows, highs = [], [], []
for th in main:
    v = [r['T'] for r in rows if r['theta'] == th]
    m = st.mean(v)
    boots = sorted(st.mean(random.choices(v, k=len(v))) for _ in range(2000))
    lows.append(m - boots[50]); highs.append(boots[1950] - m)
    means.append(m)
def ols(xs, ys):
    n = len(xs); mx = sum(xs)/n; my = sum(ys)/n
    b = sum((x-mx)*(y-my) for x, y in zip(xs, ys))/sum((x-mx)**2 for x in xs)
    return b, my-b*mx
b, a = ols(main, means)
fig, ax = plt.subplots(figsize=(4.6, 3.2), dpi=200)
for s in sorted({r['seed'] for r in rows if r['theta'] <= 0.2}):
    pts = sorted([(r['theta'], r['T']) for r in rows if r['seed'] == s and r['theta'] <= 0.2])
    xs, ys = zip(*pts)
    ax.plot(xs, ys, '-', color='0.78', lw=0.7, zorder=1)
ax.errorbar(main, means, yerr=[lows, highs], fmt='o', ms=4, color='#1a4d7e', ecolor='#1a4d7e', elinewidth=1.1, capsize=2.5, label='5-seed mean $\pm$ 95% CI', zorder=3)
xfit = [0.005, 0.205]
ax.plot(xfit, [b*x+a for x in xfit], '-', color='#b3402a', lw=1.4, label=f'OLS: $T^*$ = {b:.2f}$\theta$ + {a:.3f}', zorder=2)
ax.set_xlabel('elimination threshold $\theta$')
ax.set_ylabel('steady-state temperature $T^*$')
ax.legend(frameon=False, fontsize=8)
ax.spines[['top', 'right']].set_visible(False)
fig.tight_layout()
out = 'fig_tstar_law_multiseed.png'
fig.savefig(out)
fig.savefig(out.replace('.png', '.pdf'))
print('saved', out, '| slope', round(b, 4), 'intercept', round(a, 4))
