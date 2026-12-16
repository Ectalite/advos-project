#!/usr/bin/env bash
# Test the bpf_fault kernel in a QEMU guest without rebooting the host (virtme-ng).
#   vng.sh setup            venv with virtme-ng + a test-only kernel tree (linux-vng: vng config + bpf_fault)
#   vng.sh run <cmd...>     boot that kernel (4 vCPU, 6 GiB, root) and run <cmd>; the host filesystem is shared
set -euo pipefail; source "$(dirname "$0")/../lib.sh"
K=$BENCH_DIR/bpf-fault-kernel
case "${1:-}" in
setup)
    apt_install qemu-system-x86 busybox-static
    [ -x "$VNG_VENV/bin/vng" ] || { python3 -m venv "$VNG_VENV"; "$VNG_VENV/bin/pip" install -q virtme-ng; }
    [ -d "$K/linux" ] || die "run bpf_fault_build.sh first"
    [ -d "$K/linux-vng" ] || git clone -q --shared "$K/linux" "$K/linux-vng"
    cd "$K/linux-vng"; PATH=$VNG_VENV/bin:$PATH vng --kconfig > ../vngconfig.log 2>&1
    scripts/config --enable BPF_FAULT --enable USERFAULTFD --enable PTE_MARKER_UFFD_WP --enable TRANSPARENT_HUGEPAGE \
        --enable BPF_SYSCALL --enable BPF_JIT --enable DEBUG_INFO_BTF --enable DEBUG_INFO_DWARF5 --disable DEBUG_INFO_NONE \
        --enable COMPACTION --enable MIGRATION
    make olddefconfig > /dev/null; make -j"$JOBS" bzImage > ../vngbuild.log 2>&1 || die "see $K/vngbuild.log"
    log "test kernel: $K/linux-vng/arch/x86/boot/bzImage" ;;
run)
    shift; [ $# -gt 0 ] || die "usage: vng.sh run <command...>"
    sudo env PATH="$VNG_VENV/bin:/usr/sbin:/usr/bin:/sbin:/bin" "$VNG_VENV/bin/vng" \
        --run "$K/linux-vng/arch/x86/boot/bzImage" --memory 6G --cpus 4 --user root --rwdir "$PWD" -- "$@" ;;
*) die "usage: vng.sh setup | run <command...>" ;;
esac
