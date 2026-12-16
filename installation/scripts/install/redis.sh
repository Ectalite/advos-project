#!/usr/bin/env bash
# Redis (Ubuntu package): the harness starts its own redis-server and redis-benchmark per run.
set -euo pipefail; source "$(dirname "$0")/../lib.sh"
command -v redis-server > /dev/null || apt_install redis-server redis-tools
sudo systemctl disable --now redis-server || true
log "$(redis-server --version)"
