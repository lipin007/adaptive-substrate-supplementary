#!/usr/bin/env python3
"""ET7 重建分析: 生态位分化 A/B
从 run 日志提取 "捕食: 兔被捕 N 次" → on/off 逐 seed 对比 + Wilcoxon 符号秩检验
论文口径: "6-seed A/B shows no significant behavioral effect (Wilcoxon p = 0.84,
4 up / 2 down); endangered slot: try = 9; night slot: try = 1"
"""
import re, sys, os, json, glob
from itertools import product

D = sys.argv[1] if len(sys.argv) > 1 else '/tmp/et7_niche'

def get_hunted(log):
    if not os.path.exists(log):
        return None
    m = None
    for mm in re.finditer(r'捕食: 兔被捕 (\d+) 次', open(log).read()):
        m = int(mm.group(1))
    return m

def get_slots(log):
    """M7 条件表槽数 + 稀疏槽 try"""
    txt = open(log).read()
    slots = {}
    for mm in re.finditer(r'M7条件表 (\S+): (\d+) 槽 \| try总 (\d+)', txt):
        slots[mm.group(1)] = (int(mm.group(2)), int(mm.group(3)))
    tot = sum(v[0] for v in slots.values()) if slots else None
    return tot, slots

seeds = [1, 2, 3, 7, 42, 123]
rows = []
print("=" * 78)
print("ET7 生态位分化 A/B 重建 (eco, 1500 步, m7_state_axis on=7槽 vs off=1槽)")
print("=" * 78)
print(f"{'seed':>5} | {'off(1槽)':>10} | {'on(7槽)':>10} | {'Δ%':>8} | {'槽数':>5}")
print("-" * 78)
for s in seeds:
    off = get_hunted(f"{D}/eco_s{s}_off.log")
    on = get_hunted(f"{D}/eco_s{s}_on.log")
    slots, _ = get_slots(f"{D}/eco_s{s}_on.log")
    if off is None or on is None:
        print(f"{s:>5} | (缺数据) off={off} on={on}")
        continue
    d = 100.0 * (on - off) / off
    rows.append({'seed': s, 'off': off, 'on': on, 'delta_pct': d, 'slots_on': slots})
    print(f"{s:>5} | {off:>10} | {on:>10} | {d:>+7.1f}% | {str(slots):>5}")

if rows:
    offs = [r['off'] for r in rows]
    ons = [r['on'] for r in rows]
    ds = [r['delta_pct'] for r in rows]
    up = sum(1 for d in ds if d > 0)
    down = sum(1 for d in ds if d < 0)
    print("-" * 78)
    print(f"均值 off {sum(offs)/len(offs):,.0f} → on {sum(ons)/len(ons):,.0f} "
          f"(Δ {100*(sum(ons)-sum(offs))/sum(offs):+.1f}%)")
    print(f"逐 seed: {up} up / {down} down | Δ% 范围 {min(ds):+.1f} … {max(ds):+.1f}")
    try:
        from scipy.stats import wilcoxon
        st, p = wilcoxon(ons, offs)
        print(f"Wilcoxon 符号秩 (on vs off): W={st:.1f} p={p:.4f} "
              f"| 论文声称 p=0.84")
    except ImportError:
        print("(scipy 不可用, 跳过 Wilcoxon)")
    # 稀疏槽
    tot_slots, det = get_slots(f"{D}/eco_s42_on.log")
    if det:
        print(f"seed42 M7 条件表 (on): 总槽 {tot_slots}")
        for k, (n, tr) in sorted(det.items()):
            print(f"   {k}: {n} 槽 | try总 {tr}")
    print("\n论文目标: p=0.84, 4 up/2 down, 1→7 槽, 濒危槽 try=9, 黑夜槽 try=1")
    out = {'world': 'eco', 'steps': 1500, 'seeds': seeds, 'rows': rows,
           'up': up, 'down': down,
           'mean_off': sum(offs)/len(offs), 'mean_on': sum(ons)/len(ons),
           'paper_target': {'p': 0.84, 'up': 4, 'down': 2, 'slots': 7,
                            'endangered_try': 9, 'night_try': 1}}
    with open(f"{D}/et7_result.json", 'w') as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print(f"\n→ {D}/et7_result.json")
