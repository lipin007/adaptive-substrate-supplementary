#!/usr/bin/env bash
# ET6 重建: 治理能量流律 (governance of energy flow by information)
#
# 论文口径 (et_paper_draft_v01.md ET6):
#   08-28 配置: 语义治理信号降捕食能耗 74.7% (6-seed A/B, 427k→108k, 6/6 improved)
#   现行代码 (2026-09-05) 复跑: mixed (2/6 降, 4/6 升, 聚合 +32%)
#   → "configuration-sensitive; 2026-08-28 arm archival"
#
# 本脚本 = **在 08-28 基线 commit 78b50a1 的代码上重跑三臂** (worktree 隔离,
# 不触碰 main 工作区), 把 archival arm 升级为可现场重跑:
#   ctrl  = --no-comb-key (全貌 1 槽, 无治理信号)
#   layer = 默认 (comb_key on, 无 gov 多体信号) → 加 --no-gov-signal
#   gov   = 默认 (comb_key on + gov 多体窗口信号)
#
# 08-28 协议: 2000 步 × 6 seeds, 判别指标 = 兔被捕次数
# 用法: bash et6_gov_ab_0828.sh <worktree_dir> [steps] [outdir]
set -u
WT="${1:?need worktree dir}"
STEPS="${2:-2000}"
OUT="${3:-/tmp/et6_gov_0828}"
mkdir -p "$OUT"
SEEDS="1 2 3 7 42 123"

echo "=== ET6 三臂重建 @ 08-28 基线 (worktree=$WT, ${STEPS} 步 × 6 seeds) ==="
echo "=== 三臂: ctrl=--no-comb-key | layer=--no-gov-signal | gov=默认 ==="
for s in $SEEDS; do
  for arm in ctrl layer gov; do
    log="$OUT/fusion_s${s}_${arm}.log"
    if [ -s "$log" ] && grep -q "捕食: 兔被捕" "$log"; then
      echo "跳过 seed=$s arm=$arm"; continue
    fi
    extra=""
    case "$arm" in
      ctrl)  extra="--no-comb-key" ;;
      layer) extra="--no-gov-signal" ;;
      gov)   extra="" ;;
    esac
    echo ">>> seed=$s arm=$arm [$extra] $(date +%H:%M:%S)"
    ( cd "$WT" && timeout 3000 python3 interfaces/run_lifeform.py "$STEPS" 500 \
        --world fusion --seed "$s" $extra ) > "$log" 2>&1
    echo "    exit=$? $(date +%H:%M:%S) hunted=$(grep -o '兔被捕 [0-9]*' "$log" | tail -1)"
  done
done
echo "=== 全部完成 $(date +%H:%M:%S) ==="
