#!/usr/bin/env python3
import sys

def sums(p):
    rows = [l.split('\t') for l in open(p, encoding='utf-8').read().strip().split('\n')]
    return len(rows), sum(int(r[2]) for r in rows), sum(int(r[3]) for r in rows), int(rows[-1][4])

b5 = sums('/home/lipin/.openclaw/workspace/ET_thermodynamics_HUB/04_实验数据与重跑资产/b5_multiseed/s43_t0.05/fluct.tsv')
b3c = sums(sys.argv[1])
print('B5 s43_t0.05:', b5, '| B3C:', b3c, '->', 'PASS' if b5 == b3c else 'FAIL')
sys.exit(0 if b5 == b3c else 1)
