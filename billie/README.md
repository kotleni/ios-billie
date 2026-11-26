# iOS on OnePlus Nord N10 5G (billie, SM6350) — port status

Fork of the sweet (Redmi Note 10 Pro, SM7150) bring-up on branch
`billie-bringup`. Goal: same milestone path — shim → XNU → UFS root →
SpringBoard — on billie hardware.

**Status 2026-11-26: scaffolding only. Nothing has booted on billie yet.**
All billie MMIO addresses below are UNCONFIRMED placeholders copied from
sweet until real dumps arrive. Do not build a phone image from them.

## Layout

- `HARDWARE.md` — sweet vs billie SoC/board deltas, what carries over.
- `BRINGUP.md` — ordered milestones + acceptance checks.
- `dump.sh` — collect the live FDT, iomem, interrupts, stock boot.img
  from the phone (nothing is flashed by this script).
- `billie.conf.example` — address table to fill from the dumps.
- `mkadt_billie.py` — ADT builder parameterized by that table
  (refuses to emit an ADT while any required field is UNKNOWN).

## How to use (once you have the phone)

1. `bash billie/dump.sh` from recovery/fastboot-adb, save outputs.
2. Copy `billie.conf.example` → `billie.conf`, fill every UNKNOWN.
3. `python3 billie/mkadt_billie.py billie/billie.conf out.adt --dump`.
4. Continue per `BRINGUP.md` milestone 1 (shim colour band via
   `fastboot boot`, nothing flashed).
