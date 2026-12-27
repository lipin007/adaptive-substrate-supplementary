#!/usr/bin/env python3
"""E 系列 archival 重建分析 (跨科总集 Ch1 信息热力学)

论文 archival 值 → 本脚本逐条复核:
  M1  T*死权重 → 活性均值:  y = −0.999x + 1.000, R² = 0.99997   (恒等)
  M2  ln θ → ln 淘汰:       幂律指数 2.151, R² = 0.962
  M3  θ → 净增:             线性斜率 −2024, R² = 0.951
  M4  θ → 出生:             斜率 40.7, R² = 0.136  (温度无关), 出生 355.4±6.6
  E-A 能量守恒:             Σ|残差| / Σ|通量| = 0.4%
  E-C T* 弛豫:              R² ≈ 0.85, k 与 θ 无关 (τ ≈ 1200 步)

数据: e_series_scan.sh 产出的 FLUCT_ACT 序列 (trio 2000 步)
用法: python3 e_series_analyze.py <datadir> [--json out.json]
"""
import sys, os, re, glob, json, math, argparse
from collections import defaultdict
import numpy as np

def parse_fluct(path):
    snaps = defaultdict(dict)
    for line in open(path):
        p = line.rstrip('\n').split('\t')
        if len(p) != 4:
            continue
        try:
            snaps[int(p[0])][p[1]] = (float(p[2]), p[3])
        except ValueError:
            continue
    return snaps

def activity_stats(snaps):
    """→ (T*_dead_weight, mean_activity, born, dead, net) 终态口径"""
    steps = sorted(snaps)
    # 出生/淘汰 用 run 日志更可靠; 这里从序列变化推
    prev = set(snaps[steps[0]])
    born = 0
    for s in steps[1:]:
        cur = set(snaps[s])
        born += len(cur - prev)
        prev = cur
    last = snaps[steps[-1]]
    acts = [a for a, _ in last.values()]
    mean_act = float(np.mean(acts)) if acts else float('nan')
    tstar = 1.0 - mean_act   # T* 死权重 = 1 − 活性均值 (论文口径, 定义内恒等)
    return tstar, mean_act, born

def energy_ledger(snaps):
    """E-A: 逐段闭合残差。返回 Σ|residual|, Σ|Q|+Σ|W|, 闭合率"""
    steps = sorted(snaps)
    tot_res = 0.0
    tot_flux = 0.0
    prev = snaps[steps[0]]
    prev_c = set(prev)
    U_prev = sum(a for a, _ in prev.values())
    for s in steps[1:]:
        cur = snaps[s]
        cur_c = set(cur)
        U_cur = sum(a for a, _ in cur.values())
        born = cur_c - prev_c
        q_birth = sum(cur[c][0] for c in born)
        boost = 0.0
        for c in (prev_c & cur_c):
            da = cur[c][0] - prev[c][0]
            if da > 0.05:
                boost += da
        nat = 0.0
        for c in (prev_c & cur_c):
            da = prev[c][0] - cur[c][0]
            if 0 <= da <= 0.2:
                nat += da
        died = prev_c - cur_c
        q_frz = sum(prev[c][0] for c in died)
        Q = q_birth + boost
        W = nat + q_frz
        tot_res += abs((U_cur - U_prev) - (Q - W))
        tot_flux += abs(Q) + abs(W)
        U_prev, prev, prev_c = U_cur, cur, cur_c
    return tot_res, tot_flux, (100.0 * tot_res / tot_flux if tot_flux else float('nan'))

def tstar_traj(snaps):
    steps = sorted(snaps)
    return np.array(steps, float), np.array(
        [1.0 - np.mean([a for a, _ in snaps[s].values()]) for s in steps])

def fit_relax(steps, tstar):
    """T*(t) = eq + (t0−eq)exp(−k t)  →  (k, R²)"""
    try:
        from scipy.optimize import curve_fit
    except ImportError:
        return None
    t = steps - steps[0]
    def f(x, eq, t0, k):
        return eq + (t0 - eq) * np.exp(-k * x)
    try:
        popt, _ = curve_fit(f, t, tstar, p0=[tstar[-1], tstar[0], 0.005],
                            maxfev=40000)
    except Exception:
        return None
    pred = f(t, *popt)
    ss_res = float(np.sum((tstar - pred) ** 2))
    ss_tot = float(np.sum((tstar - np.mean(tstar)) ** 2))
    r2 = 1 - ss_res / max(ss_tot, 1e-12)
    return float(popt[2]), r2, popt

def runlog_stats(path):
    """从 run 日志读 出生累计/淘汰累计/概念数"""
    if not os.path.exists(path):
        return None
    txt = open(path).read()
    m = None
    for mm in re.finditer(r'活性场: 概念 (\d+) \| 活性 min/avg/max = [\d.]+/([\d.]+)/[\d.]+'
                          r' \| T\*温度 ([\d.]+)', txt):
        m = mm
    if not m:
        return None
    m2 = None
    for mm in re.finditer(r'出生累计 (\d+) \| 淘汰累计 (\d+)', txt):
        m2 = mm
    if not m2:
        return None
    return {'concepts': int(m.group(1)), 'avg_act': float(m.group(2)),
            'T*': float(m.group(3)), 'born': int(m2.group(1)),
            'dead': int(m2.group(2))}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('datadir')
    ap.add_argument('--json', default=None)
    a = ap.parse_args()

    files = sorted(glob.glob(os.path.join(a.datadir, 'fluct_act_*.tsv')))
    if not files:
        print('无数据'); return
    pts = []
    for f in files:
        m = re.search(r'fluct_act_s(\d+)_th([\d.]+)\.tsv', os.path.basename(f))
        if not m:
            continue
        seed, th = int(m.group(1)), float(m.group(2))
        snaps = parse_fluct(f)
        if len(snaps) < 5:
            continue
        tstar, mact, born_seq = activity_stats(snaps)
        res, flux, closure = energy_ledger(snaps)
        st, ts = tstar_traj(snaps)
        rf = fit_relax(st, ts)
        rl = runlog_stats(os.path.join(a.datadir, 'logs',
                                       f'run_s{seed}_th{th:.2f}.log'))
        rec = {'seed': seed, 'theta': th, 'T_star': tstar,
               'mean_activity': mact, 'closure_pct': closure,
               'relax_k': rf[0] if rf else None,
               'relax_r2': rf[1] if rf else None}
        if rl:
            rec.update(rl)
        pts.append(rec)

    print("=" * 96)
    print("E 系列 archival 重建分析 (trio 2000 步)")
    print("=" * 96)
    print(f"{'seed':>5} {'θ':>6} | {'概念':>5} {'出生':>5} {'淘汰':>5} | "
          f"{'T*':>7} {'活性均值':>8} | {'闭合%':>6} | {'k':>9} {'R²':>6}")
    print("-" * 96)
    for p in sorted(pts, key=lambda x: (x['seed'], x['theta'])):
        k = f"{p['relax_k']:.5f}" if p['relax_k'] else '  —  '
        r2 = f"{p['relax_r2']:.4f}" if p['relax_r2'] else '  —  '
        print(f"{p['seed']:>5} {p['theta']:>6.2f} | {p.get('concepts','—'):>5} "
              f"{p.get('born','—'):>5} {p.get('dead','—'):>5} | "
              f"{p['T_star']:>7.4f} {p['mean_activity']:>8.4f} | "
              f"{p['closure_pct']:>6.2f} | {k:>9} {r2:>6}")

    # ---- M1: T* vs 活性均值 (恒等) ----
    ma = np.array([p['mean_activity'] for p in pts])
    ts = np.array([p['T_star'] for p in pts])
    if len(ma) > 2:
        sl, ic = np.polyfit(ma, ts, 1)
        pred = sl * ma + ic
        r2 = 1 - np.sum((ts - pred) ** 2) / np.sum((ts - ts.mean()) ** 2)
        print(f"\n[M1] T*死权重 → 活性均值: y = {sl:.4f}x + {ic:.4f}, R² = {r2:.6f}"
              f"   (论文: −0.999x + 1.000, R²=0.99997)")

    # ---- M2: ln θ → ln 淘汰 幂律 ----
    dd = [(p['theta'], p.get('dead')) for p in pts
          if p.get('dead') and p['dead'] > 0]
    if len(dd) > 2:
        th = np.log(np.array([d[0] for d in dd]))
        de = np.log(np.array([d[1] for d in dd], float))
        sl, ic = np.polyfit(th, de, 1)
        pred = sl * th + ic
        r2 = 1 - np.sum((de - pred) ** 2) / np.sum((de - de.mean()) ** 2)
        print(f"[M2] ln θ → ln 淘汰: 幂律指数 {sl:.3f}, R² = {r2:.4f}"
              f"   (论文: 2.151, R²=0.962)")

    # ---- M4: θ → 出生 (温度无关) ----
    bb = [(p['theta'], p.get('born')) for p in pts if p.get('born')]
    if len(bb) > 2:
        th = np.array([b[0] for b in bb]); bo = np.array([b[1] for b in bb], float)
        sl, ic = np.polyfit(th, bo, 1)
        pred = sl * th + ic
        r2 = 1 - np.sum((bo - pred) ** 2) / np.sum((bo - bo.mean()) ** 2)
        print(f"[M4] θ → 出生: 斜率 {sl:.1f}, R² = {r2:.4f}, "
              f"出生均值 {bo.mean():.1f}±{bo.std(ddof=1):.1f}"
              f"   (论文: slope 40.7, R²=0.136, 355.4±6.6)")

    # ---- E-A: 闭合 ----
    cl = np.array([p['closure_pct'] for p in pts])
    print(f"[E-A] 守恒闭合: Σ|残差|/Σ|通量| = {cl.mean():.2f}% "
          f"(范围 {cl.min():.2f}–{cl.max():.2f}%)   (论文: 0.4%)")

    # ---- E-C: k 与 θ 无关 ----
    kk = [(p['theta'], p['relax_k']) for p in pts if p['relax_k']]
    if kk:
        kv = np.array([k[1] for k in kk])
        print(f"[E-C] 弛豫 k: 均值 {kv.mean():.5f}/步 "
              f"(范围 {kv.min():.5f}–{kv.max():.5f}, CV={kv.std(ddof=1)/kv.mean():.3f})"
              f"  τ≈{np.log(2)/kv.mean():.0f} 步   (论文: k≈0.00057, τ≈1200, θ 无关)")
        r2v = [p['relax_r2'] for p in pts if p['relax_r2']]
        print(f"      弛豫 R² 均值 {np.mean(r2v):.4f}   (论文: 0.85)")

    if a.json:
        with open(a.json, 'w') as f:
            json.dump({'points': pts}, f, indent=2, ensure_ascii=False)
        print(f"\n→ {a.json}")

if __name__ == '__main__':
    main()
