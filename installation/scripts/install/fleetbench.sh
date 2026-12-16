#!/usr/bin/env bash
# fleetbench (Google): the 9 suites the study runs, built with clang + bazel into fleetbench/bazel-bin.
set -euo pipefail; source "$(dirname "$0")/../lib.sh"
clone_at https://github.com/google/fleetbench.git "$BENCH_DIR/fleetbench" "$FLEETBENCH_COMMIT"
cd "$BENCH_DIR/fleetbench"
bazel build --config=clang --config=opt --config=haswell --jobs="$JOBS" \
    fleetbench/proto:proto_benchmark fleetbench/swissmap:swissmap_benchmark fleetbench/libc:mem_benchmark \
    fleetbench/tcmalloc:empirical_driver fleetbench/compression:compression_benchmark \
    fleetbench/hashing:hashing_benchmark fleetbench/stl:cord_benchmark fleetbench/rpc:rpc_benchmark \
    fleetbench/simd:simd_benchmark
log "binaries in $BENCH_DIR/fleetbench/bazel-bin/fleetbench"
