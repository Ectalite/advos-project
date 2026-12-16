#!/bin/bash
# E9 (6.17 bpf_fault kernel): the interposer handlers with no policy (density/run thresholds = 1 page:
# every 2 MiB region is promoted at its first fault), selective + bpf, clean + fragmented memory,
# 5 external benchmarks x 3 reps = 60 runs (~2.5-3 h). Compare with E8 (same handlers, selective policy)
# and with E8's kernel `always` baselines. Waits for pipeline5 and its fleetbench re-run to finish.
# Started as a transient systemd unit (thp-pipeline6-e9) with CAP_BPF/CAP_PERFMON.
set -u
export HOME=/home/advos2026-1 USER=advos2026-1
export PATH=$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
B=$HOME/benchmarks
P=$HOME/gregory/CS477-Proj-THP_Benchmarking
PY=$HOME/gregory/.venv-thp/bin/python
STATUS=$B/PIPELINE_STATUS.md
status() { echo "- \`$(date '+%F %T')\` $*" | tee -a "$STATUS"; }
cd "$P" || exit 1

while [ ! -e "$B/PIPELINE5_DONE" ]; do sleep 60; done
sleep 120   # the re-run unit starts on the same marker
while systemctl is-active --quiet thp-pipeline5-rerun.service; do sleep 60; done
case "$(uname -r)" in *bpf-fault*) ;; *) status "E9: not on the bpf_fault kernel, nothing done"; exit 0 ;; esac

status "**E9 (6.17, handlers without policy: thresholds = 1 page)**: start (60 runs, ~2.5-3 h)"
t0=$SECONDS
E6_SET=eager617 E6_EXP=E9_eager python3 -B thp_study/run_external.py
rc=$?
status "**E9**: $([ $rc -eq 0 ] && echo OK || echo "finished with failures rc=$rc") after $(( (SECONDS - t0) / 60 )) min"
E6_EXP=E9_eager "$PY" -B thp_study/summarize_e6.py > /dev/null
status "**E9 summary**: $([ $? -eq 0 ] && echo 'OK -> thp_study/E9_SUMMARY.md' || echo FAILED)"
status "E9 finished. Host: kernel $(uname -r) enabled=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/enabled) defrag=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/defrag) proactiveness=$(cat /proc/sys/vm/compaction_proactiveness)"
