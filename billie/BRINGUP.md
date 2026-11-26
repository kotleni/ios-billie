# billie bring-up order (same gates as sweet)

One change per boot. Log every boot (what changed / what happened).
Do not proceed past a failing milestone.

0. Backups (destructive-gate). Boot OrangeFox/temp recovery, pull at
   minimum `persist, modemst1, modemst2, fsg, fsc, boot, dtbo, vbmeta`.
   Keep off git (.gitignore already excludes backup/, dtb/, recovery/).
   Dump live FDT + iomem + interrupts + cmdline via `dump.sh`.
1. Shim visibly runs. `fastboot boot` a colour-band shim; nothing flashed.
   Billie-specific risks: boot-img version/vendor_boot quirks, watchdog
   reset in seconds, EL2 entry. PASS = colour/text you built on the panel.
2. Picture + log path. Confirm cont-splash address; video- vs command-mode
   panel (command-mode needs a DSI refresh kick). Plan the persistent-log
   pull (userdata ring + OrangeFox) before needing it.
3. ADT + single core. `mkadt_billie.py` from a filled `billie.conf`.
   PASS = kernel messages scroll, stop at "waiting for root device"
   (RAM/GIC/timer right). Start `cpus=1`.
4. UFS root. PASS = `BSD root: ufsroot0`, HFS mount, Apple logo, launchd.
   If ABL shut the controller down, cold bring-up is needed (Pixel 6a
   precedent); UFSHCI base comes from the dump.
5. Lock screen. Identity D22AP (product copied from real D22AP tree),
   display-scale 3, daemon trimming per sweet-root-tweaks. PASS = swipe to
   unlock, Settings opens. Slow first boot (~4-5 min) is normal.
6. SMP. PSCI CPU_ON for the six A55; keep A77 offline until stable.
   Verify 16K-granule support per core first.
7. Touch + keys. New Himax SPI driver + SPMI keys + RPMh rail vote.
   PASS = edge-marked touches (48 px rule), lock/wake, KTA test
   (lock → unlock keeps touch alive via firmware re-download).
