#!/usr/bin/env bash
# GraphBench (GraphSAGE on PyTorch CPU): venv in $GB_ENV, workload scripts and datasets in $BENCH_DIR/graphbench.
# The study needs bluesky_quotes and topologicalorder_easy; DATASETS="..." loads others (files/graphbench/datasets.txt
# lists every one that loaded here; ~73 GB in total). Each load runs alone, memory-capped (one needs > 26 GiB at once).
set -euo pipefail; source "$(dirname "$0")/../lib.sh"
[ -x "$GB_ENV/bin/python" ] || python3 -m venv "$GB_ENV"
"$GB_ENV/bin/pip" install -q --upgrade pip
"$GB_ENV/bin/pip" install -q torch --index-url https://download.pytorch.org/whl/cpu
"$GB_ENV/bin/pip" install -q torch_geometric graphbench-lib
"$GB_ENV/bin/python" -c "import torch, torch_geometric, graphbench; print('torch', torch.__version__, 'pyg', torch_geometric.__version__)"
G=$BENCH_DIR/graphbench; mkdir -p "$G"
cp "$FILES"/graphbench/gb_*.py "$G/"
cd "$G"
for ds in ${DATASETS:-bluesky_quotes topologicalorder_easy}; do
    log "dataset $ds"
    sudo systemd-run --scope -q -p MemoryMax=26G -p MemorySwapMax=0 -- \
        sudo -u "$USER" timeout 1800 "$GB_ENV/bin/python" gb_load.py "$ds" > "logs_load_$ds.txt" 2>&1 \
        || die "loading $ds failed (see $G/logs_load_$ds.txt)"
    tail -1 "logs_load_$ds.txt"
done
[ -e datasets_smoke.txt ] || echo bluesky_quotes > datasets_smoke.txt   # what run/smoke_test.sh trains on
