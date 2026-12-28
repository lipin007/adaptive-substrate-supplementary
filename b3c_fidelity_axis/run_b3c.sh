#!/usr/bin/env bash
# B3C 批: §6.1 投影 (i)(ii) 独立复测; 9 cases=seeds 43/44/45 x theta 0.05/0.10/0.20
set -u
B=/home/lipin/.openclaw/workspace/ET_thermodynamics_HUB/04_实验数据与重跑资产/b3c_fidelity_axis
VER=lifeform_variants/v3_baseline
[ -d "$B" ] || exit 9
touch "$B/B3C_RUNNING"
run_one() {
  local seed=$1 th=$2
  local tag="s${seed}_t${th}"
  local RUN="$B/$tag"
  if [ -s "$RUN/_DONE" ]; then echo "[$tag] 已完成跳过"; return 0; fi
  mkdir -p "$RUN"
  touch "$RUN/_RUNNING"; date +%s > "$RUN/_start_ts"
  cd /home/lipin/.openclaw/workspace/$VER || return 9
  FLUCT_TRANS="$RUN/trans.tsv" FLUCT_TRANS_EVERY=2000 \
  FLUCT_LOG="$RUN/fluct.tsv" FLUCT_SNAP="$RUN/snap.tsv" \
  FLUCT_ACT="$RUN/act.tsv" FLUCT_ACT_EVERY=50 \
  WORDMAP_REGISTRY="$RUN/wordmap_registry.json" WORDMAP_ADJ_LOG="$RUN/adjlog.jsonl" \
    timeout 5400 python3 interfaces/run_lifeform.py 20000 500 --world fusion --seed "$seed" --life-theta "$th" > "$RUN/run.log" 2>&1
  local rc=$?
  local END=$(date +%s) START=$(cat "$RUN/_start_ts")
  rm -f "$RUN/_RUNNING"
  if [ $rc -eq 0 ]; then echo "rc=0 dur=$((END-START))s" > "$RUN/_DONE"; else echo "rc=$rc dur=$((END-START))s" > "$RUN/_FAILED"; fi
  echo "[$tag] rc=$rc dur=$((END-START))s"
}
( while [ ! -s "$B/B3C_DONE" ]; do
    sleep 300
    nd=$(ls -d "$B"/s*_t*/_DONE 2>/dev/null | wc -l); nr=$(ls -d "$B"/s*_t*/_RUNNING 2>/dev/null | wc -l); nf=$(ls -d "$B"/s*_t*/_FAILED 2>/dev/null | wc -l)
    echo "$(date +%H:%M:%S) wd: done=$nd running=$nr failed=$nf" >> "$B/watchdog.log"
  done ) &
WPID=$!
disown "$WPID" 2>/dev/null || true
MAXP=8
for seed in 43 44 45; do
  for th in 0.05 0.10 0.20; do
    if ls "$B"/s*_t*/_FAILED >/dev/null 2>&1; then echo "FAIL-FAST: 已有失败, 停止派发"; break 2; fi
    run_one "$seed" "$th" &
    while [ "$(jobs -rp | wc -l)" -ge $MAXP ]; do wait -n; done
  done
done
wait
rm -f "$B/B3C_RUNNING"
NF=$(ls -d "$B"/s*_t*/_FAILED 2>/dev/null | wc -l)
ND=$(ls -d "$B"/s*_t*/_DONE 2>/dev/null | wc -l)
if [ "$ND" -eq 9 ] && [ "$NF" -eq 0 ]; then echo "B3C_DONE $ND/9 $(date '+%F %T')" > "$B/B3C_DONE"; else echo "B3C_FAILED done=$ND failed=$NF $(date '+%F %T')" > "$B/B3C_FAILED"; fi
