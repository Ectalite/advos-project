#!/usr/bin/env bash
# file: run_khugepaged_reference.sh
#
# khugepaged reference for the promotion sweep, run separately from the main sweep:
# the main sweep uses wait_ms=0, which gives khugepaged no time to collapse anything,
# and a 3 s wait for every one of its ~9,000 samples would add ~8 h.
#
# This run schedules only the `khugepaged` and `disabled` references (overlap timing),
# waits 3 s after population, and sets khugepaged to the study's E3 "fast" settings
# (scan every 100 ms, 65,536 pages per scan). The original khugepaged values are saved
# first and restored on exit, including on Ctrl-C or failure. THP enabled/defrag/zero page
# are handled by the managed supervisor as in the main sweep.
#
# Usage: scripts/run_khugepaged_reference.sh [extra driver args...]

set -euo pipefail
package_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
kh=/sys/kernel/mm/transparent_hugepage/khugepaged
knobs=(scan_sleep_millisecs pages_to_scan max_ptes_none defrag alloc_sleep_millisecs)
declare -A saved

for knob in "${knobs[@]}"; do
    saved[$knob]="$(cat "$kh/$knob")"
done

restore() {
    for knob in "${knobs[@]}"; do
        echo "${saved[$knob]}" | sudo -n tee "$kh/$knob" > /dev/null || echo "RESTORE FAILED: $kh/$knob=${saved[$knob]}" >&2
    done
    echo "[KHUGEPAGED_REFERENCE] khugepaged settings restored: $(for k in "${knobs[@]}"; do printf '%s=%s ' "$k" "$(cat "$kh/$k")"; done)"
}
trap restore EXIT

echo "[KHUGEPAGED_REFERENCE] saved: $(for k in "${knobs[@]}"; do printf '%s=%s ' "$k" "${saved[$k]}"; done)"
echo 100   | sudo -n tee "$kh/scan_sleep_millisecs" > /dev/null
echo 65536 | sudo -n tee "$kh/pages_to_scan" > /dev/null
echo 511   | sudo -n tee "$kh/max_ptes_none" > /dev/null
echo 1     | sudo -n tee "$kh/defrag" > /dev/null

python3 -B "$package_root/scripts/driver.py" --binary "$package_root/build/sweep" \
    --environment managed --references-only --reference-policies khugepaged disabled \
    --timings overlap --wait-ms 3000 "$@"
