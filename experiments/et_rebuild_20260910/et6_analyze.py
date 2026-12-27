#!/usr/bin/env python3
"""ET6 重建分析: 治理能量流三臂 A/B @ 08-28 基线
论文口径: ctrl 427k → gov 108k (−74.7%), 6/6 seeds improved
"""
import re, sys, os, json

D = sys.argv[1] if len(sys.argv) > 1 else '/tmp/et6_gov_0828'
SEEDS = [1, 2, 3, 7, 42, 123]
ARMS = ['ctrl', 'layer', 'gov']

def hunted(seed, arm):
    p = f"{D}/fusion_s{seed}_{arm}.log"
    if not os.path.exists(p):
        return None
    m = None
    for mm in re.finditer(r'捕食: 兔被捕 (\d+) 次', open(p).read()):
        m = int(mm.group(1))
    return m

rows = []
print("=" * 76)
print("ET6 治理能量流三臂重建 @ 08-28 基线 (commit 78b50a1, fusion 2000 步)")
print("=" * 76)
print(f"{'seed':>5} | {'ctrl':>9} | {'layer':>9} | {'gov':>9} | {'gov vs ctrl':>12}")
print("-" * 76)
for s in SEEDS:
    c, l, g = hunted(s, 'ctrl'), hunted(s, 'layer'), hunted(s, 'gov')
    if None in (c, l, g):
        print(f"{s:>5} | (缺: {c}/{l}/{g})"); continue
    d = 100.0 * (g - c) / c
    rows.append({'seed': s, 'ctrl': c, 'layer': l, 'gov': g, 'delta_pct_vs_ctrl': d})
    print(f"{s:>5} | {c:>9} | {l:>9} | {g:>9} | {d:>+11.1f}%")

if rows:
    mc = sum(r['ctrl'] for r in rows) / len(rows)
    ml = sum(r['layer'] for r in rows) / len(rows)
    mg = sum(r['gov'] for r in rows) / len(rows)
    ds = [r['delta_pct_vs_ctrl'] for r in rows]
    improved = sum(1 for d in ds if d < 0)
    print("-" * 76)
    print(f"均值: ctrl {mc:,.0f} | layer {ml:,.0f} | gov {mg:,.0f}")
    print(f"治理效应 (gov vs ctrl): {100*(mg-mc)/mc:+.1f}% | "
          f"{improved}/{len(rows)} seeds improved")
    print(f"逐 seed Δ%: {[f'{d:+.1f}' for d in ds]}")
    print(f"\n论文声称 (08-28 配置): ctrl 427k → gov 108k (−74.7%), 6/6 improved")
    print(f"实测:                  ctrl {mc/1000:.0f}k → gov {mg/1000:.0f}k "
          f"({100*(mg-mc)/mc:+.1f}%), {improved}/6")
    out = {'protocol': '2000 steps, fusion, 6 seeds, code = commit 78b50a1 worktree',
           'baseline_commit': '78b50a1',
           'arms': {'ctrl': '--no-comb-key', 'layer': '--no-gov-signal', 'gov': 'default'},
           'rows': rows, 'mean_ctrl': mc, 'mean_layer': ml, 'mean_gov': mg,
           'delta_pct_gov_vs_ctrl': 100*(mg-mc)/mc, 'seeds_improved': improved,
           'paper_target': {'mean_ctrl': 427000, 'mean_gov': 108000,
                            'delta_pct': -74.7, 'seeds_improved': 6}}
    with open(f"{D}/et6_result.json", 'w') as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(f"\n→ {D}/et6_result.json")
