#!/usr/bin/env bash
# vMitosis GUPS: the static binary (bench_gups_st) and a dynamic one (bench_gups_st_dyn) that LD_PRELOAD
# (interposer, TCMalloc) can reach.
set -euo pipefail; source "$(dirname "$0")/../lib.sh"
W=$BENCH_DIR/vmitosis-workloads
clone_at https://github.com/mitosis-project/vmitosis-workloads "$W" "$VMITOSIS_COMMIT"
mkdir -p "$W/bin"; make -C "$W" gups
gcc -I"$W/common" -DDISABLE_SIGNAL_IN_MAIN -O3 -march=native -no-pie "$W/common/main-st.c" "$W/gups/libgups.a" \
    -o "$W/bin/bench_gups_st_dyn" -lrt -ldl -lnuma -lpthread -lm
ls -la "$W/bin"
