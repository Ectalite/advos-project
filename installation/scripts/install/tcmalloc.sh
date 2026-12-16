#!/usr/bin/env bash
# Google TCMalloc as a shared library for LD_PRELOAD (E10), built from fleetbench's pinned copy.
# --symlink_prefix=/ keeps bazel from repointing fleetbench's bazel-bin (the fleetbench binaries live there).
set -euo pipefail; source "$(dirname "$0")/../lib.sh"
[ -d "$BENCH_DIR/fleetbench" ] || die "install fleetbench first (make fleetbench)"
mkdir -p "$BENCH_DIR/fleetbench/thp_tcmalloc_so" "$BENCH_DIR/tcmalloc"
cp "$FILES/fleetbench/thp_tcmalloc_so/BUILD" "$BENCH_DIR/fleetbench/thp_tcmalloc_so/BUILD"
cd "$BENCH_DIR/fleetbench"
bazel build -c opt --symlink_prefix=/ --jobs="$JOBS" //thp_tcmalloc_so:libtcmalloc.so
cp -f "$(bazel info -c opt bazel-bin)/thp_tcmalloc_so/libtcmalloc.so" "$BENCH_DIR/tcmalloc/libtcmalloc.so"
log "$BENCH_DIR/tcmalloc/libtcmalloc.so"
