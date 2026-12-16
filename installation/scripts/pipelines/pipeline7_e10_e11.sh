#!/bin/bash
# E10 (allocators) + E11 (threads) on the bpf_fault kernel, after E9 (thp-pipeline6-e9) has finished.
#   E10a run_study E10: allocation workload, glibc vs Google TCMalloc x {disabled, always} x {512 MiB, 2 GiB}
#   E11a run_study E11: pop_bench 1 GiB, 1/2/4/8 threads x {4 KiB, always, selective, bpf} x {dense, random, sparse}
#   E10b run_external E6_SET=alloc617:   GUPS + GAPBS, glibc vs TCMalloc x {never, always, madvise, selective}
#   E11b run_external E6_SET=threads617: GAPBS 1/2/4/8 threads x {never, always, selective}
# ~5 h in total. Started as a transient systemd unit (thp-pipeline7) with CAP_BPF/CAP_PERFMON.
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
sleep 300
while systemctl is-active --quiet thp-pipeline5-rerun.service || systemctl is-active --quiet thp-pipeline6-e9.service; do sleep 60; done

status "**E10/E11 (allocators, threads)** on $(uname -r): start (~5 h)"
t0=$SECONDS
"$PY" -B thp_study/run_study.py E10 E11 > thp_study/run_study_e10_e11.out 2>&1
status "  E10a allocation + E11a pop_bench threads: rc=$? -> results/E10_alloc, results/E11_threads/pop_bench.csv"
E6_SET=alloc617 E6_EXP=E10_external python3 -B thp_study/run_external.py
status "  E10b external allocators: rc=$?"
E6_EXP=E10_external "$PY" -B thp_study/summarize_e6.py > /dev/null; status "  E10 summary: rc=$? -> thp_study/E10_SUMMARY.md"
E6_SET=threads617 E6_EXP=E11_external python3 -B thp_study/run_external.py
status "  E11b gapbs threads: rc=$?"
E6_EXP=E11_external "$PY" -B thp_study/summarize_e6.py > /dev/null; status "  E11 summary: rc=$? -> thp_study/E11_SUMMARY.md"
status "**E10/E11** finished after $(( (SECONDS - t0) / 60 )) min. Host: enabled=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/enabled) defrag=$(grep -o '\[[a-z+]*\]' /sys/kernel/mm/transparent_hugepage/defrag) uffd=$(cat /proc/sys/vm/unprivileged_userfaultfd)"
