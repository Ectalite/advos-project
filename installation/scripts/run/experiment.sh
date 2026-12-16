#!/usr/bin/env bash
# Run one experiment of the THP study by name, on the kernel it was measured on.
#   experiment.sh list          the table below
#   experiment.sh <name>...     run each in turn (resumable: runs that already have a DONE.json are skipped)
# Every run journals the host's THP / khugepaged / sysctl settings and restores them at the end.
# Results land in $PROJECT/thp_study/results/<experiment>; summaries: run/analyse.sh <name>.
set -euo pipefail; source "$(dirname "$0")/../lib.sh"

#   name     kernel  needs  command (run from $PROJECT)
TABLE='
E1       6.8     -      run_study.py E1                           | enabled x defrag x use_zero_page sweep, 3 workloads x 4 patterns, 512 MiB
E2       6.8     -      run_study.py E2                           | working-set scaling 32 MiB - 2 GiB
E3       6.8     -      run_study.py E3                           | khugepaged tunables
E4       6.8     -      run_study.py E4                           | mTHP sizes 16 kB - 1 MiB
E5       6.8     -      run_fragmented.py                         | defrag modes on fragmented memory
E6       6.8     -      E6_SET=kernel run_external.py             | external benchmarks x kernel THP configurations (378 runs, ~10 h)
E6i      6.8     -      E6_SET=interpose run_external.py          | external benchmarks under the userfaultfd handler (interposer, 60 runs)
E7       6.8     swap   run_study.py E7                           | selective_reclaim (temporary swap file)
E13      6.8     -      SWEEP                                     | promotion-threshold sweep (promo_threshold_sweep, 9,120 samples)
E13c     6.8     swap   run_study.py E13c                         | selective_reclaim after the shrink-rule fix (the requeue sweep: pipelines/pipeline_e13c.sh)
E14      6.8     -      run_study.py E14                          | E1 setup at thresholds 256/64 vs 384/256 (external part: E14ext)
E14ext   6.8     -      E6_SET=newpol E6_EXP=E14_external run_external.py | external benchmarks at thresholds 256/64 vs 384/256
K617     6.17    -      STUDY_KERNEL_TAG=k617 run_study.py E4 E3 E2 E1 | E1-E4 again on the bpf_fault kernel
E8       6.17    bpf    E6_SET=bpf617 E6_EXP=E8_bpf_fault run_external.py | external benchmarks, userfaultfd vs bpf_fault handler
E8perf   6.17    bpf    E6_SET=bpf617 E6_EXP=E8perf_clean run_external.py | E8 again with perf counters
E9       6.17    bpf    E6_SET=eager617 E6_EXP=E9_eager run_external.py | handlers without policy (promote at the first fault)
E10      6.17    bpf    run_study.py E10                          | allocation workload, glibc vs TCMalloc
E10ext   6.17    bpf    E6_SET=alloc617 E6_EXP=E10_external run_external.py | GUPS + GAPBS, glibc vs TCMalloc
E11      6.17    bpf    run_study.py E11                          | pop_bench 1-8 threads
E11ext   6.17    bpf    E6_SET=threads617 E6_EXP=E11_external run_external.py | GAPBS 1-8 threads
K73      7.3     -      STUDY_KERNEL_TAG=k73 run_study.py E4 E3 E1 | E1, E3, E4 again on mainline 7.3.8
K73ext   7.3     -      E6_SET=k73 E6_EXP=K73ext_clean run_external.py | external benchmarks on 7.3.8
E12      7.3     -      STUDY_KERNEL_TAG=k73 run_study.py E12     | khugepaged collapse to mTHP sizes (7.2+)
'

row() { awk -v n="$1" '$1 == n' <<< "$TABLE"; }
if [ "${1:-list}" = list ]; then
    printf '%-8s %-7s %-6s %s\n' NAME KERNEL NEEDS DESCRIPTION
    awk -F'|' 'NF > 1 {split($1, a, " "); printf "%-8s %-7s %-6s%s\n", a[1], a[2], a[3], $2}' <<< "$TABLE"
    exit 0
fi

sudo -n true 2>/dev/null || die "passwordless sudo is required (the harness changes /sys/kernel/mm settings)"
for name in "$@"; do
    r=$(row "$name"); [ -n "$r" ] || die "unknown experiment $name (experiment.sh list)"
    read -r _ kernel needs rest <<< "$r"; cmd=$(sed 's/ *$//' <<< "${rest%%|*}")
    case "$(uname -r)" in
        6.8.*)   have=6.8 ;;
        6.17.*bpf-fault*) have=6.17 ;;
        7.3.*)   have=7.3 ;;
        *)       have=$(uname -r) ;;
    esac
    [ "$have" = "$kernel" ] || die "$name needs kernel $kernel, running $(uname -r) (kernel/boot.sh)"
    if pgrep -f "scripts.evaluation.driver|run_study.py|run_external.py|run_fragmented.py" > /dev/null; then
        die "another benchmark is running"
    fi
    log "$name: $cmd"
    if [ "$cmd" = SWEEP ]; then
        make -C "$SWEEP" run; continue
    fi
    envs=(); args=()
    for w in $cmd; do case "$w" in *=*) envs+=("$w") ;; *) args+=("$w") ;; esac; done
    run=(env HOME="$HOME" USER="$USER" PATH="$PATH" "${envs[@]}" python3 -B "thp_study/${args[0]}" "${args[@]:1}")
    cd "$PROJECT"
    if [ "$needs" = bpf ]; then
        # bpf_fault's struct_ops program needs CAP_BPF + CAP_PERFMON in every benchmark process (ambient).
        sudo setpriv --reuid="$(id -u)" --regid="$(id -g)" --init-groups \
            --inh-caps +bpf,+perfmon --ambient-caps +bpf,+perfmon "${run[@]}"
    else
        "${run[@]}"
    fi
done
