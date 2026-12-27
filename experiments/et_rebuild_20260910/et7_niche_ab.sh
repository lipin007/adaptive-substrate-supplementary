#!/usr/bin/env bash
# ET7 重建: 生态位分化 = 粒度-样本权衡 (niche differentiation A/B)
#
# 论文口径 (et_paper_draft_v01.md ET7):
#   "Splitting the condition key by object dimension (rabbit/grass/wolf)
#    differentiates the behavioral condition table from 1 slot (all objects
#    shared) to 7 slots ... But the 6-seed A/B shows no significant behavioral
#    effect (Wilcoxon p = 0.84, 4 up / 2 down): finer condition keys improve
#    within-slot specificity but dilute per-slot samples (endangered slot:
#    try = 9; night slot: try = 1 = sparse noisy slots), net effect ≈ 0."
#
# 唯一差异 = m7_state_axis (eco 限定装配, run_lifeform.py:2185):
#   on  = 默认 (m7_state_axis=True)
#   off = --no-m7-state-axis
# 判别指标 = 兔被捕次数 (run 尾 "捕食: 兔被捕 N 次")
#
# 用法: bash et7_niche_ab.sh [steps] [outdir]
set -u
STEPS="${1:-1500}"
OUT="${2:-/tmp/et7_niche}"
mkdir -p "$OUT"
SEEDS="1 2 3 7 42 123"

echo "=== ET7 niche A/B 重建: ${STEPS} 步 × 6 seeds (eco, m7_state_axis on/off) ==="
for s in $SEEDS; do
  for arm in on off; do
    log="$OUT/eco_s${s}_${arm}.log"
    if [ -s "$log" ]; then echo "跳过 seed=$s arm=$arm"; continue; fi
    extra=""
    # y 优先 (默认 on) — 默认已 on，但 eco 分支默认开 m7_state_axis
    if [ "$arm" = "off" ]; then extra="--no-m7-state-axis"; fi
    echo ">>> seed=$s arm=$arm $extra  $(date +%H:%M:%S)"
    timeout 1800 python3 interfaces/run_lifeform.py "$STEPS" 500 \
      --world eco --seed "$s" $extra > "$log" 2>&1
    echo "    exit=$? $(date +%H:%M:%S)"
  done
done
echo "=== 全部完成 $(date +%H:%M:%S) ==="
