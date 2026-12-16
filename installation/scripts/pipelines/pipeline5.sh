#!/usr/bin/env bash
# Unattended E8 pipeline (bpf_fault kernel): systemd unit `thp-pipeline5.service`, enabled at boot.
# Runs only when booted into the bpf_fault kernel (uname contains "bpf-fault"), and only once
# (marker ~/benchmarks/PIPELINE5_DONE); disables its own unit at the end.
#   0. wait for the system to settle
#   1. build both interposers (userfaultfd: src/interpose, bpf_fault: src/interpose/bpf)
#   2. smoke tests: interpose_test under selective and bpf; pop_bench population microbenchmark
#      (no interposer / userfaultfd selective / bpf_fault) -> thp_study/results/E8_bpf_fault/pop_bench.txt
#   2b. kernel check: the project's workloads E4 E3 E2 E1 again on 6.17 (run_study.py, STUDY_KERNEL_TAG=k617,
#      results/*_k617, ~75 min), then compare_kernels.py -> thp_study/KERNEL_617_COMPARISON.md
#   3. E8 = E6_SET=bpf617 on 6.17: never / always / madvise+opt-in / interpose selective / interpose bpf,
#      clean + fragmented, 5 external benchmarks, 3 reps (150 runs, ~6-7 h).
#      If the bpf smoke test fails, the bpf configurations are skipped and everything else runs.
#   4. summary: E6_EXP=E8_bpf_fault summarize_e6.py -> thp_study/E8_SUMMARY.md; compare_kernels.py again
#      (adds E6 on 6.8 vs E8 on 6.17 for the shared configurations)
# The unit gives this script ambient CAP_BPF + CAP_PERFMON (inherited by every benchmark process);
# bpf_fault's struct_ops program cannot be loaded without them.
# Progress: ~/benchmarks/PIPELINE_STATUS.md, ~/benchmarks/pipeline5.log, thp_study/PROGRESS.md
set -u
export HOME=/home/advos2026-1 USER=advos2026-1
export PATH=$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
B=$HOME/benchmarks
P=$HOME/gregory/CS477-Proj-THP_Benchmarking
PY=$HOME/gregory/.venv-thp/bin/python
STATUS=$B/PIPELINE_STATUS.md
MARK=$B/PIPELINE5_DONE
R=$P/thp_study/results/E8_bpf_fault
status() { echo "- \`$(date '+%F %T')\` $*" | tee -a "$STATUS"; }

case "$(uname -r)" in *bpf-fault*) ;; *) echo "not the bpf_fault kernel ($(uname -r)): nothing to do"; exit 0 ;; esac
[ -e "$MARK" ] && { echo "already done ($MARK)"; exit 0; }

status "**pipeline5 (E8, bpf_fault kernel $(uname -r)) started**; caps: $(grep CapAmb /proc/self/status | awk '{print $2}')"
sleep 120
cd "$P" || exit 1
mkdir -p "$R"

# 1. build
if ! { make -B -C src/interpose all test && make -C src/interpose/bpf; } > "$B/pipeline5_build.log" 2>&1; then
  status "**E8**: BUILD FAILED (see pipeline5_build.log); stopping"
  exit 1
fi

# 2. smoke tests (vm.unprivileged_userfaultfd=1 for the userfaultfd interposer)
echo 1 | sudo -n tee /proc/sys/vm/unprivileged_userfaultfd > /dev/null
bpf_ok=1
for policy in selective bpf; do
  lib=$P/build/interpose/libthp_interpose.so
  [ $policy = bpf ] && lib=$P/build/interpose/libthp_interpose_bpf.so
  res=$(LD_PRELOAD=$lib THP_INTERPOSE_POLICY=$policy THP_INTERPOSE_STATS=$R/smoke_$policy \
        timeout 300 taskset -c 0-2 "$P/build/interpose/interpose_test" 2>&1 | tail -1)
  echo "interpose_test $policy: $res" | tee -a "$B/pipeline5_build.log"
  case "$res" in "ALL OK"*) ;; *) [ $policy = bpf ] && bpf_ok=0 ;; esac
done
if [ $bpf_ok -eq 1 ] && ! grep -h '"created": [1-9]' $R/smoke_bpf.* > /dev/null 2>&1; then
  bpf_ok=0   # passed only because every allocation fell back to plain memory (load/attach failure)
  echo "bpf: no container created: $(cat $R/smoke_bpf.* 2>/dev/null | grep -o '"create_failures": [0-9]*\|"bpf_load_errno": [0-9-]*' | tr '\n' ' ')" >> "$B/pipeline5_build.log"
fi
status "  smoke: interpose_test selective + bpf -> bpf_ok=$bpf_ok (see pipeline5_build.log)"

PB=$P/build/interpose/bpf/pop_bench
{
  echo "# pop_bench on $(uname -r), 1 GiB, CPU 4-7, 3 reps each; host enabled=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/enabled) defrag=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/defrag)"
  for mode in none selective bpf; do
    [ $mode = bpf ] && [ $bpf_ok -ne 1 ] && continue
    lib=""; [ $mode = selective ] && lib=$P/build/interpose/libthp_interpose.so
    [ $mode = bpf ] && lib=$P/build/interpose/libthp_interpose_bpf.so
    for pattern in dense random sparse; do
      for threads in 1 4; do
        for rep in 1 2 3; do
          echo -n "mode=$mode "
          LD_PRELOAD=$lib THP_INTERPOSE_POLICY=$mode timeout 300 taskset -c 4-7 $PB 1024 $pattern $threads 500 2>&1 | tail -1
        done
      done
    done
  done
} > "$R/pop_bench.txt" 2>&1
status "  pop_bench -> thp_study/results/E8_bpf_fault/pop_bench.txt"

# 2b. kernel check: does 6.17 change the earlier results? (run_study restores the host settings at the end)
status "**K617 (kernel check)**: E4 E3 E2 E1 on $(uname -r) -> results/*_k617 (~75 min)"
t0=$SECONDS
STUDY_KERNEL_TAG=k617 "$PY" -B thp_study/run_study.py E4 E3 E2 E1 > thp_study/run_study_k617.out 2>&1
rc=$?
"$PY" -B thp_study/compare_kernels.py > /dev/null 2>&1
status "**K617**: $([ $rc -eq 0 ] && echo OK || echo "rc=$rc") after $(( (SECONDS - t0) / 60 )) min -> thp_study/KERNEL_617_COMPARISON.md"

# 3. E8 benchmarks
filter=()
if [ $bpf_ok -ne 1 ]; then
  filter=(clean__never clean__always clean__madvise_optin frag__never frag__always__always frag__madvise_optin__madvise
          clean__interpose_selective frag__interpose_selective)
  status "**E8**: bpf handler smoke test FAILED: running the other configurations only"
fi
status "**E8 (6.17, bpf_fault)**: start (150 runs, ~6-7 h)"
t0=$SECONDS
E6_SET=bpf617 E6_EXP=E8_bpf_fault python3 -B thp_study/run_external.py "${filter[@]}"
rc=$?
status "**E8**: $([ $rc -eq 0 ] && echo OK || echo "finished with failures rc=$rc") after $(( (SECONDS - t0) / 60 )) min"

# 4. summary
E6_EXP=E8_bpf_fault "$PY" -B thp_study/summarize_e6.py > /dev/null
status "**E8 summary**: $([ $? -eq 0 ] && echo 'OK -> thp_study/E8_SUMMARY.md' || echo FAILED)"
"$PY" -B thp_study/compare_kernels.py > /dev/null 2>&1
status "**kernel comparison** (E1-E4 + E6 vs E8): $([ $? -eq 0 ] && echo 'OK -> thp_study/KERNEL_617_COMPARISON.md' || echo FAILED)"
touch "$MARK"
sudo -n systemctl disable thp-pipeline5.service > /dev/null 2>&1
status "pipeline5 finished; unit disabled. Host: kernel $(uname -r) enabled=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/enabled) defrag=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/defrag) proactiveness=$(cat /proc/sys/vm/compaction_proactiveness). To boot 6.8 again: see thp_study/REPORT.md (E8)."
