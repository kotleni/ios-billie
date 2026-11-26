#!/bin/bash
# Collect billie hardware description. Read-only: flashes nothing.
# Run with the phone in Android or temp recovery with adb root.
set -euo pipefail
OUT="${1:-billie/dumps}"
mkdir -p "$OUT"
adb shell cat /sys/firmware/fdt > "$OUT/live-billie.dtb" 2>/dev/null || \
  echo "WARN: /sys/firmware/fdt unreadable in this boot state"
adb shell cat /proc/iomem > "$OUT/iomem.txt" || true
adb shell cat /proc/interrupts > "$OUT/interrupts.txt" || true
adb shell cat /proc/cmdline > "$OUT/cmdline.txt" || true
if command -v dtc >/dev/null; then
  dtc -I dtb -O dts "$OUT/live-billie.dtb" -o "$OUT/live-billie.dts" 2>/dev/null || \
    echo "WARN: dtc decode failed"
fi
echo "dumps in $OUT (keep out of git: device-specific)"
ls -l "$OUT"
