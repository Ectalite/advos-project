#!/usr/bin/env bash
# Download (sha256 + signature check), configure and build mainline Linux 7.3.8 as `7.3.8-thp73` Debian packages
# (no bpf_fault). Config: the bpf_fault kernel's config if installed (already reduced to this machine), else the
# running one; THP, userfaultfd, compaction on, debug info off. ~1 h. Does not install or reboot.
set -euo pipefail; source "$(dirname "$0")/../lib.sh"
VER=$LINUX73_VERSION; LV=-thp73; K=$BENCH_DIR/linux-7.3; URL=https://cdn.kernel.org/pub/linux/kernel/v7.x
apt_install bison flex libelf-dev libssl-dev dwarves debhelper libdw-dev gpg
mkdir -p "$K"; cd "$K"
[ -e "linux-$VER.tar.xz" ] || curl -fsSL --retry 3 -o "linux-$VER.tar.xz" "$URL/linux-$VER.tar.xz"
curl -fsSL --retry 3 -o sha256sums.asc "$URL/sha256sums.asc"
grep " linux-$VER.tar.xz\$" sha256sums.asc | sha256sum -c - || die "sha256 mismatch"
export GNUPGHOME=$K/gnupg; mkdir -p -m 700 "$GNUPGHOME"
if gpg --batch --auto-key-locate clear,wkd --locate-keys autosigner@kernel.org > /dev/null 2>&1; then
    gpg --batch --verify sha256sums.asc 2>&1 | grep -q 'Good signature' && log "signature good" || die "bad signature"
else
    log "could not fetch kernel.org keys: checksum checked over https only"
fi
rm -rf "linux-$VER"; tar xf "linux-$VER.tar.xz"; cd "linux-$VER"
base=$(ls /boot/config-6.17.0-bpf-fault+ 2>/dev/null || echo "/boot/config-$(uname -r)")
cp "$base" .config; log "config from $base"
scripts/config --disable BPF_FAULT --set-str LOCALVERSION "$LV" --disable LOCALVERSION_AUTO \
  --set-str SYSTEM_TRUSTED_KEYS '' --set-str SYSTEM_REVOCATION_KEYS '' \
  --enable TRANSPARENT_HUGEPAGE --enable TRANSPARENT_HUGEPAGE_MADVISE --disable TRANSPARENT_HUGEPAGE_ALWAYS \
  --enable USERFAULTFD --enable PTE_MARKER_UFFD_WP --enable COMPACTION --enable MIGRATION \
  --enable BPF_SYSCALL --enable BPF_JIT \
  --disable DEBUG_INFO_BTF --disable DEBUG_INFO_DWARF5 --disable DEBUG_INFO_DWARF4 \
  --disable DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT --enable DEBUG_INFO_NONE
make olddefconfig > ../config.log 2>&1
for sym in TRANSPARENT_HUGEPAGE USERFAULTFD COMPACTION MIGRATION; do
    grep -q "^CONFIG_$sym=y" .config || die "CONFIG_$sym not set"
done
log "building (log: $K/build.log)"
make -j"$JOBS" bindeb-pkg LOCALVERSION= KDEB_PKGVERSION="$VER-thp73-1" > ../build.log 2>&1 || die "build failed (see $K/build.log)"
ls -la "$K"/linux-image-*.deb
log "next: kernel/linux73_install.sh"
