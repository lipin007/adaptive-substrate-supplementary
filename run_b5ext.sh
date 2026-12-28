#!/usr/bin/env bash
# B5 扩展批: s45/s46 x {0.30,0.35,0.40,0.50,0.60} = 10 runs; 统一 5-seed 13 点集 (M1)
# 纪律: L16 tracked 后台 / L26 显式标记+watchdog / 断点续跑 / 每 run timeout 5400
set -u
B=/home/lipin/.openclaw/workspace/ET_thermodynamics_HUB/04_实验数据与重跑资产/b5_multiseed
VER=lifeform_variants/v3_baseline
[ -d "$B" ] || exit 9
touch "$B/BATCH_RUNNING_EXT"
run_one() {
  local seed=$1 th=$2
  local tag="s$seed""_t$th"
  local RUN="$B/$tag"
  if [ -s "$RUN/_DONE" ]; then echo "[$tag] done-skip"; return 0; fi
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
(
  while [ ! -s "$B/BATCH_DONE_EXT" ]; do
    sleep 300
    nd=$(ls -d "$B"/s*_t*/_DONE 2>/dev/null | wc -l); nr=$(ls -d "$B"/s*_t*/_RUNNING 2>/dev/null | wc -l); nf=$(ls -d "$B"/s*_t*/_FAILED 2>/dev/null | wc -l)
    echo "$(date +%H:%M:%S) wd-ext: done=$nd running=$nr failed=$nf" >> "$B/watchdog.log"
    for f in "$B"/s*_t*/_RUNNING; do [ -e "$f" ] || continue; a=$(( $(date +%s) - $(stat -c %Y "$f") )); [ $a -gt 7200 ] && echo "$(date +%H:%M:%S) STALE $f age=$a s" >> "$B/watchdog.log"; done
  done
) &
WPID=$!
disown "$WPID" 2>/dev/null || true
MAXP=8
launch() {
  run_one "$1" "$2" &
  while [ "$(jobs -rp | wc -l)" -ge $MAXP ]; do wait -n; done
}
for seed in 45 46; do
  for th in 0.30 0.35 0.40 0.50 0.60; do
    if [ -s "$B/s$seed""_t$th/_DONE" ]; then continue; fi
    launch "$seed" "$th"
  done
done
wait
ND=$(ls -d "$B"/s*_t*/_DONE 2>/dev/null | wc -l)
NF=$(ls -d "$B"/s*_t*/_FAILED 2>/dev/null | wc -l)
echo "$(date +%F_%T) EXT_DONE done_total=$ND failed=$NF" > "$B/BATCH_DONE_EXT"
echo "EXT batch finished: done=$ND failed=$NF"
