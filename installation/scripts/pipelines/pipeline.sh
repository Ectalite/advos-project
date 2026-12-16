#!/usr/bin/env bash
# Unattended pipeline (runs as the transient systemd service `thp-pipeline`):
#   1. E5: THP defrag under fragmented memory  (thp_study/run_fragmented.py)
#   2. analysis: analyze.py (all experiments) + summarize_e5.py
#   3. GraphBench datasets, one per process, memory-capped
#   4. smoke tests of every installed benchmark (test_benchmarks.sh)
# Progress: ~/benchmarks/PIPELINE_STATUS.md (one line per step) and ~/benchmarks/pipeline.log (everything).
set -u
export HOME=/home/advos2026-1 USER=advos2026-1
export PATH=$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
B=$HOME/benchmarks
P=$HOME/gregory/CS477-Proj-THP_Benchmarking
PY=$HOME/gregory/.venv-thp/bin/python
STATUS=$B/PIPELINE_STATUS.md

status() { echo "- \`$(date '+%F %T')\` $*" | tee -a "$STATUS"; }
step() {  # step <name> <command...>
  local name=$1; shift
  status "**$name**: start"
  local start=$SECONDS
  "$@"; local rc=$?
  status "**$name**: $([ $rc -eq 0 ] && echo OK || echo "FAILED rc=$rc") after $(( (SECONDS - start) / 60 )) min"
  return $rc
}

[ -f "$STATUS" ] || printf '# Unattended pipeline status\n\nStarted by Claude Code; service `thp-pipeline` (`systemctl status thp-pipeline`, `journalctl -u thp-pipeline`).\n\n' > "$STATUS"
status "pipeline started (pid $$)"

# ---- 1. E5
e5() { cd "$P" && python3 -B thp_study/run_fragmented.py; }
step "E5 fragmented-memory defrag experiment" e5

# ---- 2. analysis
analysis() { cd "$P" && "$PY" thp_study/analyze.py && "$PY" thp_study/summarize_e5.py > /dev/null; }
step "analysis (analyze.py + summarize_e5.py -> thp_study/E5_SUMMARY.md)" analysis

# ---- 3. GraphBench datasets (each in its own memory-capped scope: an OOM only kills that load)
datasets() {
  cd "$B/graphbench" || return 1
  : > datasets_ok.txt
  local failed=0
  for ds in algorithmic_reasoning_easy bluesky_quotes bluesky_replies bluesky_retweets; do
    sync; echo 3 | sudo -n tee /proc/sys/vm/drop_caches > /dev/null
    if sudo -n systemd-run --scope -q -p MemoryMax=26G -p MemorySwapMax=0 -- \
         sudo -n -u "$USER" "$HOME/gb-env/bin/python" gb_load.py "$ds" > "logs_load_$ds.txt" 2>&1; then
      echo "$ds" >> datasets_ok.txt
      status "  dataset $ds: OK — $(grep "^$ds:" "logs_load_$ds.txt" | tail -1)"
    else
      local rc=$?; failed=1
      status "  dataset $ds: FAILED rc=$rc ($(grep -qi -E 'killed|memory' "logs_load_$ds.txt" && echo 'likely out of memory (26 GiB cap)' || echo "see graphbench/logs_load_$ds.txt"))"
    fi
  done
  status "  graphbench data on disk: $(du -sh gb-data | cut -f1)"
  return $failed
}
step "GraphBench datasets" datasets

# ---- 4. smoke tests
tests() { bash "$B/test_benchmarks.sh"; local rc=$?; sed 's/^/  /' "$B/test_logs/SUMMARY.txt" >> "$STATUS"; return $rc; }
step "benchmark smoke tests (details: test_logs/)" tests

status "pipeline finished; host THP settings: enabled=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/enabled) defrag=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/defrag) proactiveness=$(cat /proc/sys/vm/compaction_proactiveness)"
