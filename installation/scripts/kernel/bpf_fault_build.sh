#!/usr/bin/env bash
# Build the bpf_fault kernel (Linux 6.17 + BPF_FAULT, github.com/bpf-fault/linux-bpf-fault) as Debian packages,
# then the bpf_fault interposer of the THP project against that tree. ~45 min at -j14. Does not install or reboot.
# Config: the running kernel's config reduced to the loaded modules (localmodconfig), + BPF_FAULT and BTF.
set -euo pipefail; source "$(dirname "$0")/../lib.sh"
K=$BENCH_DIR/bpf-fault-kernel; mkdir -p "$K"
apt_install bison flex libelf-dev libssl-dev dwarves llvm libcap-dev libbpf-dev debhelper libdw-dev
[ -d "$K/linux/.git" ] || git clone -q https://github.com/bpf-fault/linux-bpf-fault.git "$K/linux"
[ -z "$BPF_FAULT_LINUX_COMMIT" ] || git -C "$K/linux" checkout -q "$BPF_FAULT_LINUX_COMMIT"
cd "$K/linux"; log "kernel $(make -s kernelversion) at $(git rev-parse --short HEAD)"
cp "/boot/config-$(uname -r)" .config
make olddefconfig > ../config.log 2>&1
yes '' | make localmodconfig >> ../config.log 2>&1 || true
scripts/config --set-str LOCALVERSION "-bpf-fault" --set-str SYSTEM_TRUSTED_KEYS '' --set-str SYSTEM_REVOCATION_KEYS '' \
    --enable BPF_FAULT --enable DEBUG_INFO_BTF --enable USERFAULTFD --enable TRANSPARENT_HUGEPAGE
make olddefconfig >> ../config.log 2>&1
grep -q '^CONFIG_BPF_FAULT=y' .config || die "CONFIG_BPF_FAULT not set (see $K/config.log)"
log "building (log: $K/build.log)"
make -j"$JOBS" bindeb-pkg KDEB_PKGVERSION=6.17.0-bpffault-1 > ../build.log 2>&1 || die "build failed (see $K/build.log)"
make -j"$JOBS" vmlinux >> ../build.log 2>&1   # the interposer generates vmlinux.h from this tree's vmlinux
ls -la "$K"/linux-image-*.deb
[ -d "$PROJECT/src/interpose/bpf" ] && make -C "$PROJECT/src/interpose/bpf" KDIR="$K/linux" && log "bpf interposer built"
log "next: kernel/bpf_fault_install.sh"
