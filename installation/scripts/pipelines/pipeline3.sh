#!/usr/bin/env bash
# Unattended E6 pipeline (transient systemd service `thp-pipeline3`):
#   0. wait until the thp_handler work in the other session is finished:
#        ~/benchmarks/HANDLER_READY exists, no swap is active, and none of the project's
#        benchmark processes (driver / run_study / run_fragmented) is running
#   1. E6: kernel THP configurations x external benchmarks (thp_study/run_external.py)
#   2. summary: thp_study/summarize_e6.py -> thp_study/E6_SUMMARY.md, data/E6_*.csv
# Progress: ~/benchmarks/PIPELINE_STATUS.md, ~/benchmarks/pipeline3.log, thp_study/PROGRESS.md
set -u
export HOME=/home/advos2026-1 USER=advos2026-1
export PATH=$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
B=$HOME/benchmarks
P=$HOME/gregory/CS477-Proj-THP_Benchmarking
PY=$HOME/gregory/.venv-thp/bin/python
STATUS=$B/PIPELINE_STATUS.md
MARKER=$B/HANDLER_READY
status() { echo "- \`$(date '+%F %T')\` $*" | tee -a "$STATUS"; }
busy() { pgrep -f "scripts.evaluation.driver|run_study.py|run_fragmented.py|evaluation/release/" > /dev/null; }
swap_on() { [ "$(tail -n +2 /proc/swaps | wc -l)" -gt 0 ]; }

status "**pipeline3 (E6) started**: waiting for \`$MARKER\` (thp_handler changes + their benchmarks finished)"
while [ ! -e "$MARKER" ]; do sleep 60; done
status "  marker found: $(head -c 300 "$MARKER" | tr '\n' ' ')"

# The other session enables a temporary swap file and runs host-setting sweeps; make sure both are over.
waited=0
while { swap_on || busy; } && [ $waited -lt 7200 ]; do sleep 60; waited=$((waited + 60)); done
if swap_on || busy; then
  status "  WARNING: after 2 h, still $(swap_on && echo 'swap active ')$(busy && echo 'project benchmark running'); starting anyway"
fi
sleep 120   # let the host settle (kcompactd, page cache) after the other session's last run
status "  host before E6: enabled=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/enabled) defrag=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/defrag) use_zero_page=$(cat /sys/kernel/mm/transparent_hugepage/use_zero_page) proactiveness=$(cat /proc/sys/vm/compaction_proactiveness) swap=$(tail -n +2 /proc/swaps | wc -l) free=$(free -g | awk '/Mem/{print $4}')G"

status "**E6 external benchmarks x THP configs**: start (378 runs, ~12-13 h; progress every 25 runs in thp_study/PROGRESS.md)"
t0=$SECONDS
cd "$P" && python3 -B thp_study/run_external.py
rc=$?
status "**E6 external benchmarks x THP configs**: $([ $rc -eq 0 ] && echo OK || echo "finished with failures rc=$rc") after $(( (SECONDS - t0) / 60 )) min"

cd "$P" && "$PY" -B thp_study/summarize_e6.py > /dev/null
status "**E6 summary**: $([ $? -eq 0 ] && echo 'OK -> thp_study/E6_SUMMARY.md' || echo FAILED)"
status "pipeline3 finished; host: enabled=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/enabled) defrag=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/defrag) proactiveness=$(cat /proc/sys/vm/compaction_proactiveness) paranoid=$(cat /proc/sys/kernel/perf_event_paranoid)"
