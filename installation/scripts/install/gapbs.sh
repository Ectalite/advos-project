#!/usr/bin/env bash
# GAPBS (bfs / pr / cc) and the Kronecker graph the study uses (2^25 vertices, ~4.4 GB, saved as graphs/kron25.sg).
# GRAPH_SCALE=22 makes a small graph for quick tests.
set -euo pipefail; source "$(dirname "$0")/../lib.sh"
clone_at https://github.com/sbeamer/gapbs "$BENCH_DIR/gapbs" "$GAPBS_COMMIT"
make -C "$BENCH_DIR/gapbs" -j"$JOBS"
mkdir -p "$BENCH_DIR/gapbs/graphs"
for scale in ${GRAPH_SCALE:-25}; do
    g=$BENCH_DIR/gapbs/graphs/kron$scale.sg
    [ -e "$g" ] || { log "generating $g"; "$BENCH_DIR/gapbs/converter" -g "$scale" -b "$g"; }
done
log "done"
