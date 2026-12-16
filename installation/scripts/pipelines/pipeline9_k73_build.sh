#!/bin/bash
# Build and install mainline Linux 7.3.8 (kernel.org stable, NO bpf_fault) as `7.3.8-thp73`, to check what
# the THP changes since 6.17 do to our results (khugepaged scan/mTHP collapse 7.1-7.2, persistent huge
# zero folio 6.18, ...). Benchmarks run after the reboot: pipeline10_k73.sh (boot unit thp-pipeline10-k73).
# Transient unit thp-pipeline9-k73-build; waits for the perf re-run (pipeline8) to finish first.
# Does NOT reboot. GRUB: default = 6.8 (generic), 7.3.8 armed for the NEXT boot only (grub-reboot).
set -u
export HOME=/home/advos2026-1 USER=advos2026-1
export PATH=$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
B=$HOME/benchmarks
K=$B/linux-7.3                       # work dir: tarball, source tree, .deb packages, logs
VER=7.3.8
LV=-thp73
REL=$VER$LV
STATUS=$B/PIPELINE_STATUS.md
status() { echo "- \`$(date '+%F %T')\` $*" | tee -a "$STATUS"; }
fail() { status "**K73 build**: FAILED: $* (logs in $K)"; exit 1; }

while [ ! -e "$B/PIPELINE8_DONE" ] || systemctl is-active --quiet thp-pipeline8-perf.service; do sleep 60; done
status "**K73 build** (Linux $VER, no bpf_fault): start (~1 h)"
mkdir -p "$K" && cd "$K" || fail "mkdir $K"

# 1. download + verify (sha256 from kernel.org's signed sha256sums.asc; the signature is checked when gpg can
#    fetch the release keys by WKD, otherwise only the checksum over https)
URL=https://cdn.kernel.org/pub/linux/kernel/v7.x
if [ ! -e "linux-$VER.tar.xz" ]; then
  curl -fsSL --retry 3 -o "linux-$VER.tar.xz.part" "$URL/linux-$VER.tar.xz" && mv "linux-$VER.tar.xz.part" "linux-$VER.tar.xz" \
    || fail "download $URL/linux-$VER.tar.xz"
fi
curl -fsSL --retry 3 -o sha256sums.asc "$URL/sha256sums.asc" || fail "download sha256sums.asc"
grep " linux-$VER.tar.xz\$" sha256sums.asc | sha256sum -c - > verify.log 2>&1 || fail "sha256 mismatch (verify.log)"
sig=unchecked
if GNUPGHOME=$K/gnupg; mkdir -p -m 700 "$GNUPGHOME" && export GNUPGHOME \
   && gpg --batch --auto-key-locate clear,wkd --locate-keys autosigner@kernel.org torvalds@kernel.org gregkh@kernel.org >> verify.log 2>&1; then
  # sha256sums.asc is signed by the "Kernel.org checksum autosigner" key; a missing key is "unchecked", only BADSIG is BAD
  st=$(gpg --batch --status-fd 1 --verify sha256sums.asc 2>> verify.log); echo "$st" >> verify.log
  case "$st" in *"[GNUPG:] GOODSIG "*) sig=good ;; *"[GNUPG:] BADSIG "*) sig=BAD ;; *) sig=unchecked ;; esac
fi
[ "$sig" = BAD ] && fail "sha256sums.asc signature BAD (verify.log)"
status "  K73: linux-$VER.tar.xz sha256 ok, signature $sig"

# 2. source tree + config: the 6.17 config (already localmodconfig-reduced to this machine's modules),
#    minus bpf_fault and debug info; new 7.x symbols take their defaults (olddefconfig)
rm -rf "linux-$VER"
tar xf "linux-$VER.tar.xz" || fail "untar"
cd "linux-$VER" || fail "cd"
cp /boot/config-6.17.0-bpf-fault+ .config
scripts/config --disable BPF_FAULT \
  --set-str LOCALVERSION "$LV" --disable LOCALVERSION_AUTO \
  --set-str SYSTEM_TRUSTED_KEYS '' --set-str SYSTEM_REVOCATION_KEYS '' \
  --enable TRANSPARENT_HUGEPAGE --enable TRANSPARENT_HUGEPAGE_MADVISE --disable TRANSPARENT_HUGEPAGE_ALWAYS \
  --enable USERFAULTFD --enable PTE_MARKER_UFFD_WP --enable COMPACTION --enable MIGRATION \
  --enable BPF_SYSCALL --enable BPF_JIT \
  --disable DEBUG_INFO_BTF --disable DEBUG_INFO_DWARF5 --disable DEBUG_INFO_DWARF4 \
  --disable DEBUG_INFO_DWARF_TOOLCHAIN_DEFAULT --enable DEBUG_INFO_NONE
make olddefconfig > ../config.log 2>&1 || fail "olddefconfig (config.log)"
for sym in TRANSPARENT_HUGEPAGE USERFAULTFD COMPACTION MIGRATION; do
  grep -q "^CONFIG_$sym=y" .config || fail "CONFIG_$sym not set after olddefconfig"
done
grep -E '^CONFIG_(TRANSPARENT_HUGEPAGE|THP_|USERFAULTFD|PTE_MARKER|HAVE_ARCH_USERFAULTFD|READ_ONLY_THP|PERSISTENT_HUGE_ZERO)' .config > ../config_thp.txt

# 3. build the Debian packages (bpf-fault took ~45 min at -j14)
t0=$SECONDS
make -j14 bindeb-pkg LOCALVERSION= KDEB_PKGVERSION=$VER-thp73-1 > ../build.log 2>&1 || fail "build (build.log)"
status "  K73: built in $(( (SECONDS - t0) / 60 )) min"
cd "$K" || fail "cd"
img=$(ls linux-image-${REL}_*.deb 2>/dev/null | grep -v dbg | head -1)
[ -n "$img" ] || fail "no linux-image-$REL package"

# 4. install the image only (postinst builds the initramfs and runs update-grub)
sudo -n dpkg -i "$img" > install.log 2>&1 || fail "dpkg -i $img (install.log)"
[ -e "/boot/vmlinuz-$REL" ] && [ -e "/boot/initrd.img-$REL" ] || fail "/boot/vmlinuz-$REL or initrd missing"

# 5. GRUB: keep 6.8 as the default (the saved entry pointed at a removed 6.8.0-151), boot 7.3.8 once
g68=$(ls /boot/vmlinuz-6.8.0-*-generic | sort -V | tail -1); g68=${g68#/boot/vmlinuz-}
sudo -n grub-set-default "Advanced options for Ubuntu>Ubuntu, with Linux $g68" >> grub.log 2>&1 \
  && sudo -n grub-reboot "Advanced options for Ubuntu>Ubuntu, with Linux $REL" >> grub.log 2>&1 \
  || fail "grub-set-default / grub-reboot (grub.log)"
sudo -n grub-editenv list >> grub.log 2>&1
sudo -n grep -q "with Linux $REL'" /boot/grub/grub.cfg || fail "no GRUB entry for $REL"

# 6. arm the post-reboot benchmark unit (runs once, only on $REL)
sudo -n systemctl enable thp-pipeline10-k73.service > /dev/null 2>&1 || fail "enable thp-pipeline10-k73.service"
status "**K73 build**: OK. Installed $REL; GRUB default = $g68, next boot (once) = $REL. thp-pipeline10-k73 enabled: **reboot to run the 7.3 benchmarks** (~4 h)."
touch "$B/K73_BUILT"
