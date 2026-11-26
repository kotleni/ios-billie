#!/bin/bash
# Build the bare-metal shim for billie (OnePlus Nord N10 5G, SM6350).
# Same sources as sweet; only board constants differ (all OBSERVED 2026-11-26):
#   FB 0xa0000000 (sweet 0x9c000000); GIC/UFS identical, no override needed.
# Output: billie/out/shim-boot-billie.img — boot ONLY via `fastboot boot`
# (temporary; nothing is flashed). Needs aarch64-linux-gnu-gcc + mkbootimg.
set -euo pipefail
cd "$(dirname "$0")"
SHIMDIR=../shim
OUT=out
mkdir -p "$OUT"
CC=aarch64-linux-gnu-gcc
OBJCOPY=aarch64-linux-gnu-objcopy
CFLAGS="-O2 -ffreestanding -nostdlib -fno-pic -mgeneral-regs-only -mstrict-align -fno-stack-protector -Wall -Wextra"
# billie board overrides (sweet defaults stay in the headers)
BCFLAGS="$CFLAGS -DFB_BASE=0xa0000000UL -DFB_PHYS=0xa0000000UL -DUFS_PROBE_WAIT_MS=15000"
for f in start.S shim.c console.c mmu.c fdt.c loader.c ufs.c; do
	$CC $BCFLAGS -c $SHIMDIR/$f -o $OUT/${f%.*}.o
done
# The image runs wherever ABL puts it with no relocation pass: only the
# header's image_size (start.o, linked at 0) may be an absolute address.
abs=$(aarch64-linux-gnu-readelf -r $OUT/shim.o $OUT/console.o $OUT/mmu.o $OUT/fdt.o $OUT/loader.o $OUT/ufs.o | grep -c ABS64 || true)
[ "$abs" = 0 ] || { echo "error: $abs absolute relocations in C objects" >&2; exit 1; }
$CC $BCFLAGS -static -T $SHIMDIR/shim.ld -Wl,--build-id=none -Wl,--no-warn-rwx-segments -Wl,-N \
	$OUT/start.o $OUT/shim.o $OUT/console.o $OUT/mmu.o $OUT/fdt.o $OUT/loader.o $OUT/ufs.o -o $OUT/shim.elf
$OBJCOPY -O binary $OUT/shim.elf $OUT/Image
# ABL copies the file; pad to image_size so .bss/stacks exist as zeroed bytes.
size=$(aarch64-linux-gnu-nm $OUT/shim.elf | awk '$3=="_end"{print strtonum("0x"$1)}')
truncate -s "$size" $OUT/Image
# No XNU payload yet (milestone 1): empty newc cpio ramdisk -> diagnostics only.
(cd $OUT && rm -rf rd && mkdir rd && cd rd && find . | cpio -o -H newc --quiet | gzip -9 > ../ramdisk.bin)
# Header mirrors billie's own boot_a (v2, pagesize 4096, same offsets);
# os_version is informational for `fastboot boot` (stock field is non-standard).
mkbootimg --header_version 2 --kernel $OUT/Image --ramdisk $OUT/ramdisk.bin \
	--dtb ../backup/billie/boot_unpacked/dtb --base 0 --kernel_offset 0x8000 --ramdisk_offset 0x1000000 \
	--tags_offset 0x100 --dtb_offset 0x1f00000 --pagesize 4096 \
	--os_version 11.0.0 --os_patch_level 2023-01-01 \
	--cmdline "console=null" -o $OUT/shim-boot-billie.img
ls -l $OUT/Image $OUT/shim-boot-billie.img
