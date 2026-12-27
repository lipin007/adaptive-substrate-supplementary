#!/usr/bin/env bash
# E 系列 (跨科总集 Ch1 信息热力学) archival 重建: 15 点 θ 扫描
#
# 论文 archival 值 (cross_discipline_framework_draft_v01.md Exp-1/2/4):
#   M1 R²=0.99997 (T* vs 活性均值, 恒等) | M2 幂律 2.151 | M4 出生 355.4±6.6
#   E-A 守恒 0.4% 闭合 | E-C 弛豫 R²=0.85, τ≈1200 (k 与 θ 无关)
#
# 原始协议 (2026-09-01, commit d1e8cb4 / a0fde68):
#   trio 世界 2000 步, 15 点 = 7θ×seed42 + 4θ×seed7/123
#   θ(seed42) = 0.01 0.02 0.03 0.05 0.07 0.10 0.25
#   θ(seed7/123) = 0.03 0.05 0.07 0.10
#   FLUCT_ACT 逐概念活性序列 → 离线 E-A/E-B/E-C 分析
#
# 用法: bash e_series_scan.sh [steps] [outdir]
set -u
STEPS="${1:-2000}"
OUT="${2:-/tmp/e_series}"
mkdir -p "$OUT"
mkdir -p "$OUT/logs"

run_one() {
  local seed="$1" th="$2"
  local tag="s${seed}_th$(printf '%.2f' "$th")"
  local fa="$OUT/fluct_act_${tag}.tsv"
  local log="$OUT/logs/run_${tag}.log"
  [ -s "$fa" ] && { echo "跳过 $tag"; return; }
  echo ">>> seed=$seed θ=$th $(date +%H:%M:%S)"
  FLUCT_ACT="$fa" FLUCT_ACT_EVERY=50 \
    timeout 3600 python3 interfaces/run_lifeform.py "$STEPS" 500 \
      --world trio --seed "$seed" --life-theta "$th" > "$log" 2>&1
  echo "    exit=$? $(date +%H:%M:%S) lines=$(wc -l < "$fa" 2>/dev/null)"
}
export -f run_one
export OUT STEPS

# seed 42: 7 点 (串行 1 进程, 内部并行)
for th in 0.01 0.02 0.03 0.05 0.07 0.10 0.25; do run_one 42 "$th"; done
# seed 7 / 123: 各 4 点 (两个后台进程并行)
( for th in 0.03 0.05 0.07 0.10; do run_one 7 "$th"; done ) &
( for th in 0.03 0.05 0.07 0.10; do run_one 123 "$th"; done ) &
wait
echo "=== 全部完成 $(date +%H:%M:%S) ==="
ls "$OUT"/*.tsv 2>/dev/null | wc -l
