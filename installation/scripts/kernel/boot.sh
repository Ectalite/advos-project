#!/usr/bin/env bash
# GRUB helper. Never reboots.
#   boot.sh list            installed kernels, the default and the one-time entry
#   boot.sh once <release>  keep the newest 6.8 generic kernel as default, boot <release> on the next boot only
#   boot.sh default <rel>   make <release> the default (e.g. back to 6.8.0-155-generic)
set -euo pipefail; source "$(dirname "$0")/../lib.sh"
entry() { echo "Advanced options for Ubuntu>Ubuntu, with Linux $1"; }
ensure_saved() {
    grep -q '^GRUB_DEFAULT=saved' /etc/default/grub && return
    sudo cp /etc/default/grub /etc/default/grub.before-thp
    sudo sed -i 's/^GRUB_DEFAULT=.*/GRUB_DEFAULT=saved/' /etc/default/grub
    sudo update-grub
}
case "${1:-list}" in
list)
    ls /boot/vmlinuz-* | sed 's|/boot/vmlinuz-||'; echo "running: $(uname -r)"; sudo grub-editenv list ;;
once)
    rel=${2:?release}; sudo grep -q "with Linux $rel'" /boot/grub/grub.cfg || die "no GRUB entry for $rel"
    ensure_saved
    g68=$(ls /boot/vmlinuz-6.8.0-*-generic | sort -V | tail -1); g68=${g68#/boot/vmlinuz-}
    sudo grub-set-default "$(entry "$g68")"; sudo grub-reboot "$(entry "$rel")"
    log "default: $g68; next boot only: $rel. Reboot when ready: sudo reboot" ;;
default)
    rel=${2:?release}; ensure_saved; sudo grub-set-default "$(entry "$rel")"; log "default: $rel" ;;
*) die "usage: boot.sh list | once <release> | default <release>" ;;
esac
