#!/usr/bin/env bash
# System packages for every benchmark, the THP project and the analysis (Ubuntu 24.04).
set -euo pipefail; source "$(dirname "$0")/../lib.sh"
sudo apt-get update -q
apt_install build-essential git curl ca-certificates pkg-config autoconf automake libtool make zip unzip \
    clang lld libc++-dev libc++abi-dev zlib1g-dev libbz2-dev liblzma-dev libnuma-dev \
    python3 python3-venv python3-pip \
    redis-server redis-tools \
    linux-tools-common "linux-tools-$(uname -r)" sysstat strace gdb \
    libbpf-dev libelf-dev clang llvm
sudo systemctl disable --now redis-server || true   # the harness starts its own redis-server per run
# bazelisk (fleetbench / TCMalloc builds), installed as ~/.local/bin/bazel
mkdir -p "$HOME/.local/bin"
if ! command -v bazel > /dev/null; then
    curl -fsSL -o "$HOME/.local/bin/bazelisk" https://github.com/bazelbuild/bazelisk/releases/latest/download/bazelisk-linux-amd64
    chmod +x "$HOME/.local/bin/bazelisk"; ln -sf "$HOME/.local/bin/bazelisk" "$HOME/.local/bin/bazel"
fi
log "done: $(bazel --version 2>/dev/null | head -1), $(redis-server --version | cut -d' ' -f3)"
