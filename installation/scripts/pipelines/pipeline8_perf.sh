#!/bin/bash
# E8_perf (6.17 bpf_fault kernel): re-run the clean-memory E8 subset with working perf counters
# (E8-E11 had none: Ubuntu's perf wrapper refused the custom kernel; run_external.py now falls back to
# the installed linux-tools perf). Configs clean__{never,always,madvise_optin,interpose_selective,interpose_bpf}
# x 5 external benchmarks x 3 reps = 75 runs (~3 h). Transient unit thp-pipeline8-perf, CAP_BPF/CAP_PERFMON.
set -u
export HOME=/home/advos2026-1 USER=advos2026-1
export PATH=$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
B=$HOME/benchmarks
P=$HOME/gregory/CS477-Proj-THP_Benchmarking
PY=$HOME/gregory/.venv-thp/bin/python
STATUS=$B/PIPELINE_STATUS.md
status() { echo "- \`$(date '+%F %T')\` $*" | tee -a "$STATUS"; }
cd "$P" || exit 1
case "$(uname -r)" in *bpf-fault*) ;; *) status "E8_perf: not on the bpf_fault kernel, nothing done"; exit 0 ;; esac

# perf must count dTLB events in this unit's context, otherwise the re-run is pointless
PERF=$(cd thp_study && python3 -B -c 'import sys; sys.argv=["x"]; import run_external as r; print(r.PERF_BIN)')
if ! "$PERF" stat -x, -e dTLB-loads,dTLB-load-misses -- python3 -c 'a=bytearray(64<<20)' 2>&1 | grep -q '^[0-9]*,,dTLB-load-misses'; then
    status "**E8_perf**: perf ($PERF) does not count dTLB events in the unit, aborted"; exit 1
fi

status "**E8_perf (6.17, clean subset with perf, $PERF)**: start (75 runs, ~3 h)"
t0=$SECONDS
E6_SET=bpf617 E6_EXP=E8perf_clean python3 -B thp_study/run_external.py \
    clean__never clean__always clean__madvise_optin clean__interpose_selective clean__interpose_bpf
rc=$?
status "**E8_perf**: $([ $rc -eq 0 ] && echo OK || echo "finished with failures rc=$rc") after $(( (SECONDS - t0) / 60 )) min"
E6_EXP=E8perf_clean "$PY" -B thp_study/summarize_e6.py > /dev/null
status "**E8_perf summary**: $([ $? -eq 0 ] && echo 'OK -> thp_study/E8perf_SUMMARY.md' || echo FAILED)"
status "E8_perf finished. Host: enabled=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/enabled) perf_event_paranoid=$(cat /proc/sys/kernel/perf_event_paranoid)"
touch "$B/PIPELINE8_DONE"
