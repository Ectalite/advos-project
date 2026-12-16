#!/usr/bin/env bash
# The THP project: its workloads, the LD_PRELOAD interposer, and the analysis venv used by thp_study.
# The bpf_fault interposer (src/interpose/bpf) is built by kernel/bpf_fault_build.sh, it needs that kernel tree.
set -euo pipefail; source "$(dirname "$0")/../lib.sh"
[ -d "$PROJECT" ] || die "clone the project to $PROJECT first (or set PROJECT=...)"
make -C "$PROJECT" evaluation-build
make -C "$PROJECT/src/interpose" all test
[ -x "$THP_VENV/bin/python" ] || python3 -m venv "$THP_VENV"
"$THP_VENV/bin/pip" install -q matplotlib numpy pandas tabulate
if [ -d "$SWEEP" ]; then make -C "$SWEEP" build; fi
log "project built; analysis venv: $THP_VENV"
