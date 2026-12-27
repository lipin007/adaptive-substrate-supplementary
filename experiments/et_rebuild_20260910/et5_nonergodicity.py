#!/usr/bin/env python3
"""ET5 重建: 个体非遍历律 (individual non-ergodicity)

论文口径 (et_paper_draft_v01.md ET5):
  "across a 20,000-step trajectory, individual time-averaged activity varies
   with CV = 0.718 across 484 individuals, versus CV = 0.296 for the
   population mean over time — individual histories diverge (2.4×) while the
   aggregate is stable."

本脚本从 FLUCT_ACT 逐概念活性时间序列 (step, concept, activity, frozen_flag)
重建两个 CV:
  CV_individual = std_i( mean_t a_it ) / mean_i( mean_t a_it )   ← 个体时间平均的离散度
  CV_population = std_t( mean_i a_it ) / mean_t( mean_i a_it )   ← 群体瞬时均值的涨落

用法: python3 et5_nonergodicity.py <fluct_act.tsv> [--json out.json]
"""
import sys, os, json, argparse
import numpy as np

def load_act(path):
    """→ dict concept -> (steps ndarray, acts ndarray) 按时序"""
    data = {}
    with open(path) as f:
        for line in f:
            p = line.rstrip('\n').split('\t')
            if len(p) < 3:
                continue
            try:
                st = int(p[0]); act = float(p[2])
            except ValueError:
                continue
            data.setdefault(p[1], ([], []))
            data[p[1]][0].append(st)
            data[p[1]][1].append(act)
    return {c: (np.array(v[0]), np.array(v[1])) for c, v in data.items()}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('actfile')
    ap.add_argument('--json', default=None)
    ap.add_argument('--label', default='ET5 rebuild')
    # 论文口径 (et_paper_draft_v01.md ET5): 全部个体 + 全时段 (无预热) +
    # 不按覆盖率过滤。这两个默认值经实测确定 — 加过滤会系统性偏移
    # (cover>=0.5 给 0.757 / warm=5% 给 0.200, 均偏离论文值)。
    ap.add_argument('--min-cover', type=float, default=0.0,
                    help='个体最小观测覆盖率 (论文口径 = 0.0 即全部个体)')
    ap.add_argument('--warmup-frac', type=float, default=0.0,
                    help='群体时间均值的预热丢弃比例 (论文口径 = 0.0)')
    ap.add_argument('--all-coverages', action='store_true',
                    help='打印覆盖阈值/预热敏感性表 (复核用)')
    a = ap.parse_args()

    d = load_act(a.actfile)
    concepts = sorted(d)
    n_concept = len(concepts)
    # 观测步集合 (取并集, 均匀采样下标)
    all_steps = sorted({int(s) for c in concepts for s in d[c][0]})
    n_obs = len(all_steps)
    step_idx = {s: i for i, s in enumerate(all_steps)}

    # 矩阵 n_obs × n_concept (缺失 = nan, 概念未出生/不符)
    M = np.full((n_obs, n_concept), np.nan)
    for j, c in enumerate(concepts):
        st, ac = d[c]
        for s, v in zip(st, ac):
            M[step_idx[int(s)], j] = v

    # 存活窗口: 只统计有记录的概念
    present = ~np.isnan(M)
    with np.errstate(invalid='ignore'):
        ind_mean = np.nanmean(M, axis=0)          # 每概念时间平均活性
        pop_series = np.nanmean(M, axis=1)        # 每步群体均值

    # CV_individual: 论文口径 = 全部概念 (min_cover=0.0)
    cover = present.sum(axis=0) / n_obs
    long_ids = np.where(cover > a.min_cover)[0]
    im = ind_mean[long_ids]
    CV_ind = float(np.std(im, ddof=1) / np.mean(im))
    ratio_2 = float(np.max(im) / np.min(im)) if np.min(im) > 0 else float('nan')

    # CV_population: 群体瞬时均值的时间涨落 (论文口径 = 无预热)
    warm = int(a.warmup_frac * n_obs)
    ps = pop_series[warm:]
    ps = ps[~np.isnan(ps)]
    CV_pop = float(np.std(ps, ddof=1) / np.mean(ps))

    out = {
        'label': a.label,
        'source': a.actfile,
        'n_individuals_total': n_concept,
        'n_individuals_used': int(len(long_ids)),
        'n_observation_points': n_obs,
        'CV_individual_time_avg': CV_ind,
        'CV_population_mean_over_time': CV_pop,
        'divergence_ratio': CV_ind / CV_pop if CV_pop else float('nan'),
        'individual_max_min_ratio': ratio_2,
        'paper_target': {'CV_individual': 0.718, 'CV_population': 0.296,
                         'divergence': 2.4, 'n_individuals': 484},
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))
    if a.all_coverages:
        print("\n--- 敏感性 (复核用) ---")
        for thr in (0.0, 0.1, 0.2, 0.3, 0.5, 0.7):
            ids = np.where(cover > thr)[0]
            v = ind_mean[ids]
            print(f"  cover>{thr:.1f}: n={len(ids):3d} "
                  f"CV_ind={np.std(v, ddof=1)/np.mean(v):.4f}")
        for wf in (0.0, 0.02, 0.05, 0.10, 0.20):
            w = int(wf * n_obs)
            ps2 = pop_series[w:]
            ps2 = ps2[~np.isnan(ps2)]
            print(f"  warm={wf:.2f}: CV_pop="
                  f"{np.std(ps2, ddof=1)/np.mean(ps2):.4f}")
    if a.json:
        with open(a.json, 'w') as f:
            json.dump(out, f, indent=2, ensure_ascii=False)
        print(f"\n→ {a.json}")

if __name__ == '__main__':
    main()
