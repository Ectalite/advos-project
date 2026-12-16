#!/bin/bash
# Follow-up to pipeline5: re-run every failed E8 run (rc != 0) - the bpf fleetbench runs that hit the
# libbpf-in-tcmalloc deadlock (fixed 2026-12-08 17:20, BPF_FAULT_INSTALL_NOTES.md §7.3) and fleetbench runs
# that found no binaries while a TCMalloc build had repointed fleetbench's bazel-bin (17:55-17:59) -
# then regenerate E8 summary + kernel comparison.
# Waits for pipeline5 to finish (PIPELINE5_DONE). Started as a transient systemd unit with CAP_BPF/CAP_PERFMON.
set -u
export HOME=/home/advos2026-1 USER=advos2026-1
export PATH=$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
B=$HOME/benchmarks
P=$HOME/gregory/CS477-Proj-THP_Benchmarking
PY=$HOME/gregory/.venv-thp/bin/python
STATUS=$B/PIPELINE_STATUS.md
R=$P/thp_study/results/E8_bpf_fault
OLD=$P/thp_study/results/E8_bpf_fault_failed
status() { echo "- \`$(date '+%F %T')\` $*" | tee -a "$STATUS"; }
cd "$P" || exit 1

while [ ! -e "$B/PIPELINE5_DONE" ]; do sleep 60; done
case "$(uname -r)" in *bpf-fault*) ;; *) status "pipeline5 re-run: not on the bpf_fault kernel, nothing done"; exit 0 ;; esac
sleep 30   # let pipeline5 write its last status line

# failed bpf fleetbench runs: DONE.json with a non-zero rc, or no DONE.json
mkdir -p "$OLD"
moved=()
for d in "$R"/*__r[0-9]*; do
  [ -d "$d" ] || continue
  if "$PY" - "$d/DONE.json" <<'EOF'
import json, sys
try:
    d = json.load(open(sys.argv[1]))
except Exception:
    sys.exit(0)                      # missing / unreadable: re-run
import os
# started before the fixed library was deployed (2026-12-08 17:20): swissmap / tcmalloc hung
if os.path.basename(os.path.dirname(sys.argv[1])) in ("clean__interpose_bpf__fleetbench__r0",
                                                      "frag__interpose_bpf__fleetbench__r0"):
    sys.exit(0)
sys.exit(0 if d.get("metrics", {}).get("rc", 0) not in (0, "0") else 1)
EOF
  then mv "$d" "$OLD/" && moved+=("$(basename "$d")"); fi
done
status "**E8 re-run** (failed runs): ${#moved[@]} runs moved to results/E8_bpf_fault_failed: ${moved[*]:-none}"
if [ ${#moved[@]} -gt 0 ]; then
  E6_SET=bpf617 E6_EXP=E8_bpf_fault python3 -B thp_study/run_external.py   # done runs are skipped
  status "**E8 re-run**: rc=$?"
fi
E6_EXP=E8_bpf_fault "$PY" -B thp_study/summarize_e6.py > /dev/null
status "**E8 summary (after re-run)**: $([ $? -eq 0 ] && echo 'OK -> thp_study/E8_SUMMARY.md' || echo FAILED)"
"$PY" -B thp_study/compare_kernels.py > /dev/null 2>&1
status "**kernel comparison (after re-run)**: $([ $? -eq 0 ] && echo 'OK -> thp_study/KERNEL_617_COMPARISON.md' || echo FAILED)"
