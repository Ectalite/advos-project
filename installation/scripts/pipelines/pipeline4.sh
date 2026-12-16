#!/usr/bin/env bash
# Unattended E6 interposer pipeline (transient systemd service `thp-pipeline4`):
#   0. wait until pipeline3 (E6 kernel THP configs) is finished
#   1. rebuild the LD_PRELOAD interposer against the final handler, run its unit test under both
#      policies (needs vm.unprivileged_userfaultfd=1 for the test only; restored right after)
#   2. E6 interposer set: E6_SET=interpose thp_study/run_external.py
#      (clean/frag x selective/selective_reclaim x gups/gapbs/redis/fleetbench/graphbench x 3 reps = 60 runs)
#   3. summary again: thp_study/summarize_e6.py (kernel + interposer runs together)
# Progress: ~/benchmarks/PIPELINE_STATUS.md, ~/benchmarks/pipeline4.log, thp_study/PROGRESS.md
set -u
export HOME=/home/advos2026-1 USER=advos2026-1
export PATH=$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
B=$HOME/benchmarks
P=$HOME/gregory/CS477-Proj-THP_Benchmarking
PY=$HOME/gregory/.venv-thp/bin/python
STATUS=$B/PIPELINE_STATUS.md
UFFD=/proc/sys/vm/unprivileged_userfaultfd
status() { echo "- \`$(date '+%F %T')\` $*" | tee -a "$STATUS"; }

status "**pipeline4 (E6 interposer) started**: waiting for thp-pipeline3 to finish"
while systemctl is-active --quiet thp-pipeline3 || pgrep -f "thp_study/run_external.py" > /dev/null; do sleep 60; done
sleep 60

cd "$P" || exit 1
# The first E6 runs (finished before 15:35 on 2026-12-07) overlapped interposer debugging on CPUs 0-2:
# drop them and let the resumable kernel set redo only those.
redo=0
for d in thp_study/results/E6_external/*/; do
  if [ -f "$d/DONE.json" ] && [ "$(stat -c %Y "$d/DONE.json")" -lt "$(date -d '2026-12-07 15:35' +%s)" ]; then
    rm -rf "$d"; redo=$((redo + 1))
  fi
done
if [ $redo -gt 0 ]; then
  status "**E6 kernel set**: re-running $redo early runs that overlapped interposer debugging"
  python3 -B thp_study/run_external.py
  status "**E6 kernel set re-runs**: rc=$?"
fi
if ! make -B -C src/interpose test > "$B/pipeline4_build.log" 2>&1; then
  status "**E6 interposer**: BUILD FAILED (see pipeline4_build.log); skipped"
  exit 1
fi
old_uffd=$(cat $UFFD)
echo 1 | sudo -n tee $UFFD > /dev/null
ok=1
for policy in selective selective_reclaim; do
  res=$(LD_PRELOAD=$P/build/interpose/libthp_interpose.so THP_INTERPOSE_POLICY=$policy \
        timeout 300 taskset -c 0-2 "$P/build/interpose/interpose_test" 2>&1 | tail -1)
  echo "interpose_test $policy: $res" >> "$B/pipeline4_build.log"
  case "$res" in "ALL OK"*) ;; *) ok=0 ;; esac
done
echo "$old_uffd" | sudo -n tee $UFFD > /dev/null
if [ $ok -ne 1 ]; then
  status "**E6 interposer**: unit test FAILED (see pipeline4_build.log); skipped"
  exit 1
fi
status "  interposer rebuilt against the final handler; interpose_test ALL OK (selective, selective_reclaim)"

status "**E6 interposer set**: start (60 runs, ~2.5 h)"
t0=$SECONDS
E6_SET=interpose python3 -B thp_study/run_external.py
rc=$?
status "**E6 interposer set**: $([ $rc -eq 0 ] && echo OK || echo "finished with failures rc=$rc") after $(( (SECONDS - t0) / 60 )) min"

"$PY" -B thp_study/summarize_e6.py > /dev/null
status "**E6 summary (kernel + interposer)**: $([ $? -eq 0 ] && echo 'OK -> thp_study/E6_SUMMARY.md' || echo FAILED)"
status "pipeline4 finished; host: enabled=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/enabled) defrag=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/defrag) unprivileged_userfaultfd=$(cat $UFFD) proactiveness=$(cat /proc/sys/vm/compaction_proactiveness)"
