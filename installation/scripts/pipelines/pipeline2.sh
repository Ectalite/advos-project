#!/usr/bin/env bash
# Remainder of the unattended pipeline (service `thp-pipeline2`), after the first run's
# all-at-once GraphBench load did not fit in RAM: load each GraphBench task on its own
# (memory-capped, 30 min timeout), then run the benchmark smoke tests.
set -u
export HOME=/home/advos2026-1 USER=advos2026-1
export PATH=$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
B=$HOME/benchmarks
STATUS=$B/PIPELINE_STATUS.md
status() { echo "- \`$(date '+%F %T')\` $*" | tee -a "$STATUS"; }

status "**pipeline2 started** (GraphBench: one task per process; algorithmic_reasoning_easy all-at-once needed > 26 GiB)"
cd "$B/graphbench" || exit 1
: > datasets_ok.txt
start=$SECONDS
for ds in topologicalorder_easy mst_easy flow_easy bipartite_matching_easy steinertree_easy bridges_easy maxclique_easy \
          bluesky_quotes bluesky_replies bluesky_retweets; do
  sync; echo 3 | sudo -n tee /proc/sys/vm/drop_caches > /dev/null
  t0=$SECONDS
  sudo -n systemd-run --scope -q -p MemoryMax=26G -p MemorySwapMax=0 -- \
    sudo -n -u "$USER" timeout 1800 "$HOME/gb-env/bin/python" gb_load.py "$ds" > "logs_load_$ds.txt" 2>&1
  rc=$?
  if [ $rc -eq 0 ]; then
    echo "$ds" >> datasets_ok.txt
    status "  dataset $ds: OK in $((SECONDS - t0)) s — $(grep "^$ds:" "logs_load_$ds.txt" | tail -1)"
  else
    why="see graphbench/logs_load_$ds.txt"
    [ $rc -eq 124 ] && why="timeout 30 min (likely stuck at the 26 GiB cap)"
    [ $rc -eq 137 ] && why="killed, likely out of memory (26 GiB cap)"
    status "  dataset $ds: FAILED rc=$rc after $((SECONDS - t0)) s ($why)"
  fi
done
{ grep -m1 -v bluesky datasets_ok.txt; grep -m1 bluesky datasets_ok.txt; } > datasets_smoke.txt
status "**GraphBench datasets**: $(wc -l < datasets_ok.txt)/10 tasks OK after $(( (SECONDS - start) / 60 )) min; on disk $(du -sh gb-data | cut -f1); workload smoke test on: $(tr '\n' ' ' < datasets_smoke.txt)"

status "**benchmark smoke tests**: start"
t0=$SECONDS
bash "$B/test_benchmarks.sh"; rc=$?
sed 's/^/  /' "$B/test_logs/SUMMARY.txt" >> "$STATUS"
status "**benchmark smoke tests**: $([ $rc -eq 0 ] && echo OK || echo "FAILED rc=$rc") after $(( (SECONDS - t0) / 60 )) min"
status "pipeline2 finished"
