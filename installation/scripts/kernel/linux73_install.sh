#!/usr/bin/env bash
# Install the 7.3.8-thp73 image, keep 6.8 as the GRUB default and arm 7.3.8 for the NEXT boot only. Does not reboot.
set -euo pipefail; source "$(dirname "$0")/../lib.sh"
K=$BENCH_DIR/linux-7.3; REL=$LINUX73_VERSION-thp73
img=$(ls "$K"/linux-image-"${REL}"_*.deb | grep -v -- -dbg | head -1) || die "no image package; run linux73_build.sh"
sudo DEBIAN_FRONTEND=noninteractive dpkg -i "$img" | tee "$K/install.log"
[ -e "/boot/vmlinuz-$REL" ] && [ -e "/boot/initrd.img-$REL" ] || die "/boot/vmlinuz-$REL or its initrd is missing"
"$(dirname "$0")/boot.sh" once "$REL"
