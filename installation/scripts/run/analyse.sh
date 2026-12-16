#!/usr/bin/env bash
# Regenerate the summaries and figures of the THP study from the saved results (no benchmark runs).
#   analyse.sh              everything that has results
#   analyse.sh <name>...    only these (E1-E7, E6, E8, E9, E10, E11, K617, K73, K73ext, E13, E14, verdict, report)
set -uo pipefail; source "$(dirname "$0")/../lib.sh"
PY=$THP_VENV/bin/python; S=thp_study; R=$PROJECT/$S/results
cd "$PROJECT" || die "no project at $PROJECT"
want() { [ $# -eq 0 ] && return 0; local x; for x in "${WANT[@]}"; do [ "$x" = "$1" ] && return 0; done; return 1; }
WANT=("$@"); [ $# -eq 0 ] && WANT=(all)
any() { [ "${WANT[0]}" = all ] || want "$@"; }
has() { [ -d "$R/$1" ]; }
run() { log "$*"; "$@" > /dev/null || log "  failed: $*"; }
ext() { E6_EXP=$1 run "$PY" -B $S/summarize_e6.py; }

any E1 E2 E3 E4 E7 report && run "$PY" -B $S/analyze.py
any E5 && has E5_fragmentation && run "$PY" -B $S/summarize_e5.py
any E6 && has E6_external && ext E6_external
any E8 && has E8_bpf_fault && ext E8_bpf_fault
any E8 && has E8perf_clean && ext E8perf_clean
any E9 && has E9_eager && E6_REF=E8_bpf_fault E6_REF_CONFIGS=clean__never,clean__always ext E9_eager
any E10 && has E10_external && ext E10_external
any E11 && has E11_external && ext E11_external
any K617 && has E1_sweep_k617 && run "$PY" -B $S/compare_kernels.py
any K73 K73ext && has K73ext_clean && { ext K73ext_clean
    run "$PY" -B $S/compare_kernels.py k73 7.3 k617 6.17 K73ext E8perf
    run "$PY" -B $S/compare_kernels.py k73 7.3 "" 6.8 K73ext E6; }
any verdict && run "$PY" -B $S/verdict.py
any E13 && [ -d "$SWEEP" ] && run make -C "$SWEEP" analyse
any E13 && run "$PY" -B $S/plot_e13.py
any E14 && has E14_external && { ext E14_external; run "$PY" -B $S/summarize_e14.py; }
log "summaries: $PROJECT/$S/*_SUMMARY.md, E14_COMPARISON.md, VERDICT_5PCT.md; figures: $PROJECT/$S/plots"
