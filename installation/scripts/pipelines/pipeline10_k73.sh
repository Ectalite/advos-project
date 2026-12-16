#!/usr/bin/env bash
# K73: does mainline Linux 7.3.8 change our THP results? Boot unit thp-pipeline10-k73.service (enabled by
# pipeline9_k73_build.sh). Runs only on the 7.3.8-thp73 kernel and only once (marker ~/benchmarks/K73_DONE);
# disables its own unit at the end. Kernel THP + the userfaultfd handler only (no bpf_fault on 7.3).
#   1. smoke test: interpose_test under the userfaultfd selective handler
#   2. project workloads, same configurations as on 6.8/6.17: E4 (mTHP), E3 (khugepaged), E1 (full sweep,
#      incl. use_zero_page and the selective policy) -> results/*_k73 (~70 min)
#   3. external benchmarks: clean never / always / madvise+opt-in / interposer selective, 5 cases, 3 reps
#      (E6_SET=k73, 60 runs, ~2.5 h, with perf counters) -> results/K73ext_clean
#   4. summaries: K73ext_SUMMARY.md; KERNEL_K73_vs_K617_COMPARISON.md (7.3 vs 6.17, externals vs E8perf)
#      and KERNEL_K73_vs_K68_COMPARISON.md (7.3 vs the original 6.8 runs, externals vs E6)
set -u
export HOME=/home/advos2026-1 USER=advos2026-1
export PATH=$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
B=$HOME/benchmarks
P=$HOME/gregory/CS477-Proj-THP_Benchmarking
PY=$HOME/gregory/.venv-thp/bin/python
STATUS=$B/PIPELINE_STATUS.md
MARK=$B/K73_DONE
LOG=$B/pipeline10_k73_detail.log
status() { echo "- \`$(date '+%F %T')\` $*" | tee -a "$STATUS"; }

case "$(uname -r)" in *-thp73*) ;; *) echo "not the 7.3 kernel ($(uname -r)): nothing to do"; exit 0 ;; esac
[ -e "$MARK" ] && { echo "already done ($MARK)"; exit 0; }
status "**K73 (kernel $(uname -r)) started**"
sleep 120
cd "$P" || exit 1
t0=$SECONDS

# 1. smoke test of the userfaultfd handler on this kernel
echo 1 | sudo -n tee /proc/sys/vm/unprivileged_userfaultfd > /dev/null
mkdir -p thp_study/results/K73ext_clean
res=$(LD_PRELOAD=$P/build/interpose/libthp_interpose.so THP_INTERPOSE_POLICY=selective \
      THP_INTERPOSE_STATS=$P/thp_study/results/K73ext_clean/smoke_selective \
      timeout 300 taskset -c 0-2 "$P/build/interpose/interpose_test" 2>&1 | tail -1)
status "  K73 smoke: interpose_test selective: $res"
ext_filter=()
case "$res" in "ALL OK"*) ;; *) ext_filter=(clean__never clean__always clean__madvise_optin)
                               status "  K73: handler smoke test failed, external runs without the handler" ;; esac

# 2. project workloads (run_study journals and restores every host setting it touches)
STUDY_KERNEL_TAG=k73 "$PY" -B thp_study/run_study.py E4 E3 E1 >> "$LOG" 2>&1
status "  K73 E4 E3 E1: rc=$? after $(( (SECONDS - t0) / 60 )) min"

# 3. external benchmarks
E6_SET=k73 E6_EXP=K73ext_clean python3 -B thp_study/run_external.py "${ext_filter[@]}" >> "$LOG" 2>&1
status "  K73 external: rc=$? after $(( (SECONDS - t0) / 60 )) min"

# 4. summaries + kernel comparisons
E6_EXP=K73ext_clean "$PY" -B thp_study/summarize_e6.py > /dev/null 2>> "$LOG"
status "  K73 summary: rc=$? -> thp_study/K73ext_SUMMARY.md"
"$PY" -B thp_study/compare_kernels.py k73 7.3 k617 6.17 K73ext E8perf >> "$LOG" 2>&1
status "  K73 vs 6.17: rc=$? -> thp_study/KERNEL_K73_vs_K617_COMPARISON.md"
"$PY" -B thp_study/compare_kernels.py k73 7.3 "" 6.8 K73ext E6 >> "$LOG" 2>&1
status "  K73 vs 6.8: rc=$? -> thp_study/KERNEL_K73_vs_K68_COMPARISON.md"

touch "$MARK"
sudo -n systemctl disable thp-pipeline10-k73.service > /dev/null 2>&1
status "**K73 finished** after $(( (SECONDS - t0) / 60 )) min; unit disabled. Host: kernel $(uname -r) enabled=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/enabled) defrag=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/defrag). A normal reboot returns to the 6.8 default."
