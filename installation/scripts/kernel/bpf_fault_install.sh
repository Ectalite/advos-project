#!/usr/bin/env bash
# Install the bpf_fault kernel image, keep the current 6.8 kernel as the GRUB default and arm the bpf_fault
# kernel for the NEXT boot only. Does not reboot: run `sudo reboot` yourself (the machine comes back on 6.8 after).
set -euo pipefail; source "$(dirname "$0")/../lib.sh"
K=$BENCH_DIR/bpf-fault-kernel
img=$(ls "$K"/linux-image-*bpf-fault*_amd64.deb | grep -v -- -dbg | head -1) || die "no image package; run bpf_fault_build.sh"
sudo DEBIAN_FRONTEND=noninteractive dpkg -i "$img" | tee "$K/install.log"
rel=$(dpkg-deb -f "$img" Package | sed 's/^linux-image-//')
"$(dirname "$0")/boot.sh" once "$rel"
