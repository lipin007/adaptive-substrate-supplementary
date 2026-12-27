#!/usr/bin/env python3
# B8 + B10a + B12 离线总分析 (2026-12-27 预注册任务书 B7-B12_批任务书)
# B8: 4 选一基线判别 (production/top-k-act/top-k-freq/random) vs BA bound, 2 canonical snaps + 55 run snaps
# B10a: act.tsv 上 4 种活性统计量 -> 逐统计量 T* 律斜率 (5-seed)
# 逐位沿用 major1_prod_gap.py 的 load/hard_delete/BA 口径
import math, os, glob, csv, random, statistics as st
import numpy as np

BASE = "/home/lipin/.openclaw/workspace/ET_thermodynamics_HUB/04_实验数据与重跑资产"
OUT = os.path.join(BASE, "b7b12_offline")
os.makedirs(OUT, exist_ok=True)

def load_snap(path):
    rows = []
    with open(path) as f:
        for line in f:
            p = line.rstrip().split("\t")
            if len(p) < 4:
                continue
            try:
                rows.append((float(p[1]), int(p[3])))
            except ValueError:
                continue
    return rows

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
        with np.errstate(divide="ignore", invalid="ignore"):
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
    pk = p[keep_idx]
    keep_mass = pk.sum()
    D = 1.0 - keep_mass
    I = float(-(pk * np.log2(pk)).sum())
    if D > 0:
        I -= D * math.log2(D)
    return D, I

def snap_analysis(path, rng_seed=7, n_rand=200):
    rows = load_snap(path)
    acts = np.array([a for a, _ in rows])
    flags = np.array([f for _, f in rows])
    n = len(acts)
    p = acts / acts.sum()
    H = float(-(p[p > 0] * np.log2(p[p > 0])).sum())
    # Miller-Madow correction for disclosure
    n_nonzero = int((p > 0).sum())
    H_mm = H + (n_nonzero - 1) / (2.0 * n * math.log(2)) if n > 0 else H
    k = int((flags == 0).sum())
    order = np.argsort(-acts)
    ba = ba_curve(p, [0.5, 1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024])
    ba = sorted([(R, D) for R, D in ba if D > 1e-9], key=lambda x: x[1])
    def delta_for(keep_idx):
        D, I = hard_delete_cost(p, np.asarray(keep_idx))
        R = interp_R(D, ba)
        return I - R, D, I, R
    keep_prod = np.where(flags == 0)[0]
    d_prod, D_p, I_p, R_p = delta_for(keep_prod)
    keep_topk = order[:k]
    d_topk, D_t, I_t, R_t = delta_for(keep_topk)
    # frequency baseline: col2 of snap
    freq = []
    with open(path) as f:
        for line in f:
            pp = line.rstrip().split("\t")
            if len(pp) >= 4:
                try:
                    freq.append((int(pp[2]), float(pp[1])))
                except ValueError:
                    freq.append((0, 0.0))
    if len(freq) == n:
        order_f = np.argsort([-f for f, _ in freq])
        d_freq, *_ = delta_for(order_f[:k])
    else:
        d_freq = float("nan")
    rng = random.Random(rng_seed)
    ds = []
    for _ in range(n_rand):
        keep = rng.sample(range(n), k)
        d, *_ = delta_for(keep)
        ds.append(d)
    d_rand_mean = st.mean(ds)
    d_rand_lo = sorted(ds)[int(0.025 * n_rand)]
    d_rand_hi = sorted(ds)[int(0.975 * n_rand)]
    return dict(file=os.path.basename(path), n=n, k=k, H=H, H_mm=H_mm,
                d_prod=d_prod, d_topk=d_topk, d_freq=d_freq,
                d_diff=d_prod - d_topk,
                d_rand=d_rand_mean, d_rand_lo=d_rand_lo, d_rand_hi=d_rand_hi)

def boot_ci(vals, iters=10000, seed=7):
    rng = random.Random(seed)
    n = len(vals)
    boot = sorted(st.mean(rng.choices(vals, k=n)) for _ in range(iters))
    return boot[int(0.025 * iters)], boot[int(0.975 * iters)]

out_lines = []
def P(s=""):
    print(s)
    out_lines.append(s)

P("=== B8: baseline discrimination (B8 判据: 随机Δ-生产Δ>0.5bit=判别力确立; <0.05bit=降格) ===")
res = []
for path in [os.path.join(BASE, "snap_5000_theta005.tsv")] +             [os.path.join(BASE, f"snap_theta_{t}.tsv") for t in
             ["0.01", "0.02", "0.03", "0.05", "0.08", "0.10", "0.15", "0.20"]]:
    if os.path.exists(path):
        r = snap_analysis(path)
        res.append(r)
        P(f"{r['file']}: n={r['n']} k={r['k']} H={r['H']:.3f}(MM {r['H_mm']:.3f}) "
          f"d_prod={r['d_prod']:.3f} d_topk={r['d_topk']:.3f} d_freq={r['d_freq']:.3f} "
          f"d_diff={r['d_diff']:+.4f} d_rand={r['d_rand']:.3f} [{r['d_rand_lo']:.3f},{r['d_rand_hi']:.3f}]")
P("")
P("=== B8b: multi-seed d_diff on 55 run snaps (B8 判据: 95% CI) ===")
diffs = []
rows55 = []
for sn in sorted(glob.glob(os.path.join(BASE, "b5_multiseed", "s*_t*", "snap.tsv"))):
    try:
        r = snap_analysis(sn, n_rand=0)
    except Exception as e:
        P(f"ERR {sn}: {e}")
        continue
    if r["n"] > 5 and r["k"] > 0:
        diffs.append(r["d_diff"])
        run = os.path.basename(os.path.dirname(sn))
        rows55.append(dict(run=run, n=r["n"], k=r["k"], H=r["H"],
                           d_prod=r["d_prod"], d_topk=r["d_topk"], d_diff=r["d_diff"]))
if diffs:
    lo, hi = boot_ci(diffs)
    P(f"n_runs={len(diffs)} d_diff mean={st.mean(diffs):+.4f} sd={st.stdev(diffs):.4f} "
      f"median={st.median(diffs):+.4f} bootstrap95%[{lo:+.4f},{hi:+.4f}] "
      f"min={min(diffs):+.4f} max={max(diffs):+.4f}")
    P(f"within-0.01bit runs: {sum(1 for d in diffs if abs(d) < 0.01)}/{len(diffs)}")
with open(os.path.join(OUT, "b8_multiseed_delta.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["run", "n", "k", "H", "d_prod", "d_topk", "d_diff"])
    w.writeheader()
    for r in rows55:
        w.writerow({kk: (round(v, 6) if isinstance(v, float) else v) for kk, v in r.items()})

P("")
P("=== B10a: 4 activity statistics -> T* law slopes per statistic (act.tsv, 5-seed, 8pt branch) ===")
stats_defs = {
    "Tmean": lambda a: 1.0 - float(np.mean(a)),
    "Tmedian": lambda a: 1.0 - float(np.median(a)),
    "Tlogmean": lambda a: 1.0 - math.exp(float(np.mean(np.log(np.clip(a, 1e-9, 1.0))))),
    "Tlowmass": lambda a: float(np.mean(a < 0.5)),
}
runs = sorted(glob.glob(os.path.join(BASE, "b5_multiseed", "s*_t*")))
rows_act = []
for run in runs:
    name = os.path.basename(run)
    import re
    m = re.match(r"s(\d+)_t([\d.]+)", name)
    if not m:
        continue
    seed, th = int(m.group(1)), float(m.group(2))
    if th > 0.20:
        continue
    ap = os.path.join(run, "act.tsv")
    if not os.path.exists(ap):
        continue
    by_ckpt = {}
    with open(ap) as f:
        for line in f:
            pp = line.rstrip().split("\t")
            if len(pp) < 3:
                continue
            try:
                ck = int(pp[0]); by_ckpt.setdefault(ck, []).append(float(pp[2]))
            except ValueError:
                continue
    cks = sorted(by_ckpt)
    if len(cks) < 20:
        continue
    tail = cks[len(cks) // 2:]
    rec = dict(seed=seed, theta=th)
    for sname, fn in stats_defs.items():
        vals = [fn(np.array(by_ckpt[c])) for c in tail]
        rec[sname] = st.mean(vals)
    rows_act.append(rec)

slopes_by_stat = {s: [] for s in stats_defs}
P("stat      seed-slopes                                     mean    sd     R2med")
for sname in stats_defs:
    per_seed = []
    r2s = []
    for seed in sorted(set(r["seed"] for r in rows_act)):
        pts = sorted([(r["theta"], r[sname]) for r in rows_act if r["seed"] == seed])
        if len(pts) < 8:
            continue
        xs = np.array([x for x, _ in pts])
        ys = np.array([y for _, y in pts])
        m_, b_ = np.polyfit(xs, ys, 1)
        pred = m_ * xs + b_
        ss_res = float(((ys - pred) ** 2).sum())
        ss_tot = float(((ys - ys.mean()) ** 2).sum())
        r2 = 1 - ss_res / ss_tot if ss_tot > 0 else float("nan")
        per_seed.append(m_)
        r2s.append(r2)
    if per_seed:
        slopes_by_stat[sname] = per_seed
        P(f"{sname:<9} {[round(x,3) for x in per_seed]}  {st.mean(per_seed):+.3f} {st.stdev(per_seed):.3f} {st.median(r2s):.4f}")
P("")
P("B10a 判据 (|slope| 同量级<0.5 差且 R2>=0.95): ")
base_slope = abs(st.mean(slopes_by_stat.get("Tmean", [0])))
ok = True
for sname, sl in slopes_by_stat.items():
    if not sl:
        continue
    d = abs(st.mean(sl) - (-base_slope if sname != "Tmean" else st.mean(sl)))
    passfail = "PASS" if abs(st.mean(sl)) > 0 and abs(abs(st.mean(sl)) - base_slope) < 0.5 else "CHECK"
    P(f"  {sname}: mean slope {st.mean(sl):+.3f} vs Tmean {st.mean(slopes_by_stat['Tmean']):+.3f} -> {passfail}")

with open(os.path.join(OUT, "b10a_stat_law.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["seed", "theta"] + list(stats_defs))
    for r in sorted(rows_act, key=lambda r: (r["seed"], r["theta"])):
        w.writerow([r["seed"], r["theta"]] + [round(r[s], 5) for s in stats_defs])

with open(os.path.join(OUT, "RESULTS.md"), "w") as f:
    f.write("".join(l + chr(10) for l in out_lines))
print("WROTE", OUT + "/RESULTS.md")
