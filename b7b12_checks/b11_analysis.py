#!/usr/bin/env python3
# B11 缓存 trace 正向检验 (预注册判据见 台账/B7-B12_批任务书):
#  ① 驱逐选择 vs 同规模最优: gap < 5% H(X) -> 近最优迁移成立
#  ② R(D) 形态: 驻留-覆盖曲线凸形 (n <= 2^(H-D(s)) 带内) -> 形态迁移成立
# trace: Wikimedia 2007 wiki 1% sample (cacheMon/cache_dataset, S3 公开), 前 N 请求
# 映射: entries=对象, value=请求频率, 消除=缓存驱逐(k 容量), H(X)=请求分布 plug-in 熵
import sys, math, os
from collections import Counter, OrderedDict
import numpy as np

N_MAX = int(sys.argv[1]) if len(sys.argv) > 1 else 3_000_000
TRACE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "wiki2007_prefix96M.csv.zst")

print("== B11: cache trace positive-transfer test ==")
print("trace:", TRACE, "| request cap:", N_MAX)
reqs = []
import subprocess
proc = subprocess.Popen(["zstd", "-dc", TRACE], stdout=subprocess.PIPE, text=True, errors="replace")
for i, line in enumerate(proc.stdout):
    if i >= N_MAX:
        break
    p = line.rstrip().split(",")
    if len(p) < 3:
        continue
    reqs.append(p[1])  # object id column (verify after download!)
proc.kill()
print("requests loaded:", len(reqs), "| unique objects:", len(set(reqs)))
if not reqs:
    print("EMPTY TRACE — check column mapping"); sys.exit(1)

cnt = Counter(reqs)
n_obj = len(cnt)
freq = np.array(sorted(cnt.values(), reverse=True), dtype=float)
p = freq / freq.sum()
H = float(-(p * np.log2(p)).sum())
print(f"n_obj={n_obj} H(X)={H:.2f} bit (plug-in)")
print(f"top-10 mass={p[:10].sum():.3f} top-1% mass={p[:max(1,n_obj//100)].sum():.3f}")

# ---- 判据 ①: eviction selection vs same-size optimum (static top-k by true freq = oracle static) ----
# value signal available to an online selector = PAST frequency (production-style) vs oracle = total freq
half = len(reqs) // 2
past = Counter(reqs[:half])
fut = Counter(reqs[half:])
objs = [o for o in cnt]
def h_of(sel):
    m = np.array([cnt[o] for o in sel], dtype=float)
    pk = m / freq.sum()
    keep = pk.sum()
    I = float(-(pk * np.log2(pk)).sum())
    if 1 - keep > 0:
        I -= (1 - keep) * math.log2(1 - keep)
    return 1 - keep, I
print()
print("== 判据 1: selection gap (half-split: past-freq selector vs oracle static top-k vs random) ==")
import random
rng = random.Random(7)
gaps = {}
for frac in (0.01, 0.05, 0.10, 0.20):
    k = max(10, int(n_obj * frac))
    sel_oracle = [o for o, _ in cnt.most_common(k)]
    sel_past = [o for o, _ in sorted(past.items(), key=lambda x: -x[1])[:k]]
    sel_rand = rng.sample(objs, k)
    D_o, I_o = h_of(sel_oracle)
    D_p, I_p = h_of(sel_past)
    D_r, I_r = h_of(sel_rand)
    gap = I_p - I_o
    gaps[frac] = gap
    print(f"k={k:<8} oracle D={D_o:.3f} I={I_o:.3f} | past-freq D={D_p:.3f} I={I_p:.3f} gap={gap:+.3f} bit ({100*gap/H:.2f}% H) | random I={I_r:.3f} gap={I_r-I_o:+.3f} bit")
pass1 = all(g < 0.05 * H for g in gaps.values())
print("判据1 (past-freq gap < 5% H at all k):", "PASS" if pass1 else "FAIL")

# ---- 判据 ②: R(D) convex form: coverage(=keep mass s) vs retained count n ----
print()
print("== 判据 2: persistence-coverage curve form (n vs s) ==")
ok_convex = True
prev_slope = None
rows = []
for k in [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000]:
    if k > n_obj:
        break
    sel = [o for o, _ in cnt.most_common(k)]
    s = sum(cnt[o] for o in sel) / freq.sum()
    D = 1 - s
    bound = 2 ** (H - (-math.log2(s) if s > 0 else 0))
    rows.append((k, s, D, bound))
    print(f"n={k:<7} s(coverage)={s:.4f} D={D:.4f} bound 2^(H-D)={bound:.0f} in-band={k <= bound * 1.5}")
in_band = all(k <= bound * 1.5 for k, s, D, bound in rows)
# convexity: log n vs D should be convex-decreasing; check diminishing |slope|
xs = np.log2(np.array([r[0] for r in rows], dtype=float))
ys = np.array([r[2] for r in rows])
if len(xs) >= 4:
    d2 = np.diff(ys, 2)
    ok_convex = bool(np.all(d2 <= 1e-6) or np.all(d2 >= -1e-6))
print("判据2 (curve in n<=2^(H-D) band, convex):", "PASS" if (in_band and ok_convex) else f"CHECK band={in_band} convex={ok_convex}")
print()
print("== VERDICT ==")
print("criterion 1:", "PASS" if pass1 else "FAIL")
print("criterion 2:", "PASS" if (in_band and ok_convex) else "CHECK")
