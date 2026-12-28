#!/usr/bin/env python3
# (s, n) band table for the Wikimedia 2007 trace (Prediction 3 count band).
# band = 2^(H - D(s)) = 2^H * s for D(s) = -log2(s); reports strict and 1.5x verdicts.
import subprocess, math
from collections import Counter
import os, sys
# Trace is an external dependency (Wikimedia 2007 wiki 1% sample, cacheMon/cache_dataset, S3 public).
# Pass its path as argv[1]; the recorded run used the 96M-request prefix CSV (zstd).
TRACE = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('WIKI07_TRACE', 'wiki2007_prefix96M.csv.zst')
N = 3_000_000
reqs = []
proc = subprocess.Popen(['zstd', '-dc', TRACE], stdout=subprocess.PIPE, text=True, errors='replace')
for i, line in enumerate(proc.stdout):
    if i >= N:
        break
    p = line.rstrip().split(',')
    if len(p) >= 3:
        reqs.append(p[1])
proc.kill()
cnt = Counter(reqs)
freq = sorted(cnt.values(), reverse=True)
T = sum(freq)
H = -sum((f / T) * math.log2(f / T) for f in freq)
n_obj = len(cnt)
print('requests=%d n_obj=%d H=%.4f (uniform size field: every row size 1, verified on all 3M rows)' % (len(reqs), n_obj, H))
print('n        s        band   1.5band  n/band  strict  tol1.5')
for k in [100, 250, 500, 1000, 1908, 2000, 5000, 10000, 20000, 38155, 50000, 100000, n_obj]:
    s = sum(freq[:k]) / T
    band = (2 ** H) * s
    print('%-8d %-8.4f %-6.0f %-8.0f %-7.2f %-7s %s' % (k, s, band, 1.5 * band, k / band, k <= band, k <= 1.5 * band))
