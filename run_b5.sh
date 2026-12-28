#!/usr/bin/env bash
# B5 批: 主扫描 5 seed x 8 θ + 扩扫描 3 seed x 5 θ; 8 并发; 断点续跑; fail-fast
set -u
B=/home/lipin/.openclaw/workspace/ET_thermodynamics_HUB/04_实验数据与重跑资产/b5_multiseed
VER=lifeform_variants/v3_baseline
[ -d "$B" ] || exit 9
touch "$B/BATCH_RUNNING"
run_one() {
  local seed=$1 th=$2
  local tag="s${seed}_t${th}"
  local RUN="$B/$tag"
  if [ -s "$RUN/_DONE" ]; then echo "[$tag] 已完成跳过"; return 0; fi
  mkdir -p "$RUN"
  touch "$RUN/_RUNNING"; date +%s > "$RUN/_start_ts"
  cd /home/lipin/.openclaw/workspace/$VER || return 9
  FLUCT_LOG="$RUN/fluct.tsv" FLUCT_SNAP="$RUN/snap.tsv" FLUCT_ACT="$RUN/act.tsv" FLUCT_ACT_EVERY=50 \
  WORDMAP_REGISTRY="$RUN/wordmap_registry.json" WORDMAP_ADJ_LOG="$RUN/adjlog.jsonl" \
    timeout 5400 python3 interfaces/run_lifeform.py 20000 500 --world fusion --seed "$seed" --life-theta "$th" > "$RUN/run.log" 2>&1
  local rc=$?
  local END=$(date +%s) START=$(cat "$RUN/_start_ts")
  rm -f "$RUN/_RUNNING"
  if [ $rc -eq 0 ]; then echo "rc=0 dur=$((END-START))s" > "$RUN/_DONE"; else echo "rc=$rc dur=$((END-START))s" > "$RUN/_FAILED"; fi
  echo "[$tag] rc=$rc dur=$((END-START))s"
}
# 锚点复用为 s42_t0.05
if [ ! -s "$B/s42_t0.05/_DONE" ] && [ -s "$B/anchor_seed42_theta005/_DONE" ]; then
  mkdir -p "$B/s42_t0.05"; cp -a "$B/anchor_seed42_theta005/." "$B/s42_t0.05/"; echo "[s42_t0.05] 锚点复用"
fi
# watchdog: 300s 轮询标记落 watchdog.log (非空输出)
(
  while [ ! -s "$B/BATCH_DONE" ]; do
    sleep 300
    nd=$(ls -d "$B"/s*_t*/_DONE 2>/dev/null | wc -l); nr=$(ls -d "$B"/s*_t*/_RUNNING 2>/dev/null | wc -l); nf=$(ls -d "$B"/s*_t*/_FAILED 2>/dev/null | wc -l)
    echo "$(date +%H:%M:%S) wd: done=$nd running=$nr failed=$nf" >> "$B/watchdog.log"
    for f in "$B"/s*_t*/_RUNNING; do [ -e "$f" ] || continue; a=$(( $(date +%s) - $(stat -c %Y "$f") )); [ $a -gt 7200 ] && echo "$(date +%H:%M:%S) STALE $f age=${a}s" >> "$B/watchdog.log"; done
  done
) &
WPID=$!
disown "$WPID" 2>/dev/null || true  # watchdog 脱离 jobs 表: bare wait 不等它 (死锁修复 2026-12-27)
MAXP=8
launch() {
  run_one "$1" "$2" &
  while [ "$(jobs -rp | wc -l)" -ge $MAXP ]; do wait -n; done
}
for seed in 42 43 44 45 46; do
  for th in 0.01 0.02 0.03 0.05 0.08 0.10 0.15 0.20; do
    if ls "$B"/s*_t*/_FAILED >/dev/null 2>&1; then echo "FAIL-FAST: 已有失败, 停止派发主扫描"; break 2; fi
    launch "$seed" "$th"
  done
done
wait
for seed in 42 43 44; do
  for th in 0.30 0.35 0.40 0.50 0.60; do
    if ls "$B"/s*_t*/_FAILED >/dev/null 2>&1; then echo "FAIL-FAST: 停止派发扩扫描"; break 2; fi
    launch "$seed" "$th"
  done
done
wait
nd=$(ls -d "$B"/s*_t*/_DONE 2>/dev/null | wc -l); nf=$(ls -d "$B"/s*_t*/_FAILED 2>/dev/null | wc -l)
echo "BATCH_DONE done=$nd failed=$nf $(date +%H:%M:%S)" > "$B/BATCH_DONE"
rm -f "$B/BATCH_RUNNING" 2>/dev/null
kill $WPID 2>/dev/null
echo "=== B5 批完成 done=$nd failed=$nf ==="
