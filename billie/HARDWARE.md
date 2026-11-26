# billie hardware vs sweet — deltas that drive the port

Legend: CONFIRMED = from public specs / mainline / LineageOS trees.
GUESS = inferred, must be confirmed from the live FDT before use.
UNKNOWN = must be dumped from the phone (see dump.sh).

## SoC (CONFIRMED public)

- billie: Qualcomm SM6350 (Snapdragon 690 5G, 8 nm Samsung).
  CPU 2x Kryo 560 Gold (Cortex-A77) @ 2.0 GHz + 6x Kryo 560 Silver
  (Cortex-A55) @ 1.7 GHz. ARMv8.2-A, no PAC (GUESS: same XNU arch flags
  as sweet; verify ID_AA64MMFR0 per core — 16K granule needed).
- sweet: SM7150 (SD 732G), 2x Kryo 470 (A76) + 6x A55. Also ARMv8.2, no PAC.
- GPU: billie Adreno 619L vs sweet Adreno 618. Irrelevant at first
  (CPU rendering via AppleCLCD copy, same as sweet milestones 0046-0056).
- RAM 6 GB LPDDR4x; storage 128 GB UFS 2.1 (+microSD, ignored by XNU).
- Panel 6.49" 1080x2400 IPS LCD, 90 Hz (same pixel count as sweet;
  present 1125x2436 iPhone X logical size like sweet patch 0061).
- Touch: Himax HX83112F, `chip-name = "hx83112f"`, on SPI (`spi0.0` in the
  mainline port), in-cell (shares panel rail). sweet used Goodix GT9896 on
  I2C — driver NOT reusable; needs a new GENI-SPI + Himax protocol driver
  plus firmware reload on panel unblank (drm_panel notifier pattern).
- PMICs: pm6150l / pm6350 / pm7250b / pmk8350 family (mainline status).
  Same RPMh vote mechanism as sweet patch 0062; new regulator ID for the
  touch/panel rail (UNKNOWN — find the LDO in downstream regulator nodes).
- Boot: ABL, `fastboot boot` works (OnePlus/LineageOS flow). Same shim
  packing; verify boot-image version / vendor_boot behaviour on billie
  before first boot (Redmi Note 12 precedent: payload hidden in kernel
  image when the bootloader drops the ramdisk).

## Address table (OBSERVED 2026-11-26 from live FDT unless noted)

| Symbol | sweet (reference) | billie (OBSERVED) | Source |
|---|---|---|---|
| FB (cont splash) | 0x9c000000, 1080x2400, stride 4320 | **0xa0000000, 0x2300000 (35 MB), 1080x2400, video mode** | `cont_splash_region` + `hx83112_fhd_video_tianma` (`dsi_video_mode`, DSC) |
| RAM banks | 0x80000000+2G, 0x100000000+0xfcc00000 | **0x80000000+0x3cc00000, 0x100000000+0x100000000, 0xc0000000+0x40000000**; XNU window **0x100000000+0xf6000000** (ends 0x1f6000000, 11 MB below reserved 0x1f6b00000; sweet's 0xfcc00000 would overlap ~56 MB) | `/memory` + `/reserved-memory` + `/proc/iomem` |
| GICD / GICR | 0x17a00000 / 0x17a60000 | **0x17a00000 / 0x17a60000, stride 0x20000, 1 region — identical** | `interrupt-controller@17a00000` |
| Timer freq / vtimer INTID | 19.2 MHz / INTID 19 (Group 1) | **19200000 Hz / INTID 19 — identical** (`arch_timer` live on GICv3 IRQ 19) | `arm,armv8-timer` + `/proc/interrupts` |
| UFSHCI (`ufshc`) + PHY | 0x01d84000 + phy | **0x1d84000 (+ICE 0x1d90000), bootdevice=1d84000.ufshc — identical** | `ufshc@1d84000` + cmdline |
| Touch SPI SE + IRQ/GPIO | GENI SE7 I2C 0xa84000, slave 0x5d (sweet) | **GENI `spi@880000` (se 0x880000), `himax_ts@0` hx83112f, in-cell, 1080x2400, irq TLMM 0x16, reset 0x15, cs 0x03, 10 MHz cpha** | `spi@880000/himax_ts@0`, `qcom,spi-touch-active="himax,hxcommon"` |
| Keys (PON/GPIO, SPMI SID) | PM6150 PON 0x810 SID0, PM6150L GPIO2 SID4 0xc110 | **PM6350 SID0 `power-on@800` (kpdpwr/resin); volume via `gpio-keys` (TLMM; vol_down code 0x72)** | `qcom,pm6350@0` + `gpio-keys` |
| RPMh touch-rail vote | PM6150L LDO11 (sweet) | **TBD — in-cell, no Vreg in himax node; panel-powered via pm6150l@5 amoled lab/ibb**; resolve from downstream kernel source | gap, not ADT-blocking |
| MPIDR Aff1 map | 0x81000n00 (sweet, 8 cores) | UNKNOWN | `/cpus` `reg` values |

## What carries over unchanged (OBSERVED in repo)

- Toolchain / SWEET machine / non-PAC arm64 (0001-0009), early fbcon core,
  PRNG, HFS/mockfs/AMFI stubs, entitlements, sandbox-permissive, HID
  plumbing, IOSurface/AppleCLCD core, Hactivation + root-tweak logic.
- Patch count is 81 on main as of 2026-11-26 (README's "0069" table is
  stale; see `xnu/patches/` + NOTES handoff 2026-10-18 for 0070-0081:
  pid_hibernate fix, edge-touch flag, USB CDC-ECM + ue0, 8-core SMP,
  display power, net trace, USB link state).
