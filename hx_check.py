#!/usr/bin/env python3
import math, sys
for f, tag in [('snap_5000_theta005.tsv', '302-lib'), ('snap_theta_0.05.tsv', '488-lib')]:
    rows = [l.split('\t') for l in open(f, encoding='utf-8').read().strip().split('\n')]
    s = [float(r[1]) for r in rows]
    tot = sum(s)
    H = -sum((v/tot)*math.log2(v/tot) for v in s if v > 0)
    print(tag, 'n=', len(rows), 'H(strength distribution) =', round(H, 4))
