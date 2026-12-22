<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libpp desk 2: hal_pwr.o (2026-12-21)

The scope is the 55 libpp.a ledger entries in member `hal_pwr.o` whose coverage is not `whole`.
They are all of the member's bodies, all `candidate`. This is a desk pass only: no board round and
no ledger change.

**Result: 55 no-c3-caller, 0 board proposals, 0 held.** The coordinator ruled every one of them
no-c3-caller on 2026-12-19. They are among the 193 unreferenced libpp candidates
(`dispositions.json`, `refscan-dead.json`, `romidf-dead.json`,
`reach-20261219T0840/classification.json` "unlinked_no_reference"). This pass checks them again,
independently of `refscan.py`. It changes no disposition. The record is in `desk-2.json`, in the
format of `libnet80211/dispositions.json`.

## The check (`desk2_hal_pwr_check.py` → `desk-2-hal_pwr-check.json`)

1. **The member has no relocation at all.** It has no undefined symbol, no data and 55 global
   `T` symbols, each in its own `.text.<name>` section. So no hal_pwr body calls another or takes
   an address.
   - A reference from any other object would have to name the global, because section symbols and
     `.LANCHORn` labels are local to their object.
   - So a symbol-name scan is complete here, which is not true for members that use anchors (the
     writer-census trap in the fan-out brief).
2. **No archive a C3 build can link names them.** `nm` covered every `.a` in the ESP-IDF tree
   whose path names no suffixed chip other than esp32c3: 42 archives, a superset that also takes
   the plain esp32 and esp32_host libraries.
   - No object other than hal_pwr.o names any of the 55, undefined or defined.
   - **Positive control:** the same filter on the esp32c6 `libpp.a` finds 34 undefined references,
     from its `pm.o`.
3. **They are not ROM-bound.**
   - No esp32c3 ROM linker-script line names them.
   - No rev0, rev3 or rev101 ROM symbol names them. Control: `ppTxPkt` is found in all three.
   - So the 12-18 ROM caller-set ruling does not apply. No ROM function-pointer slot can hold their
     address either: a flash address reaches a ROM slot only through a flash-side store that
     carries a relocation, and step 1 finds none. The romslots2 census is therefore not needed.
4. **No C3-relevant ESP-IDF source names them** (`.c .h .S .ld .lf`). Only the esp32c5, c6, c61 and
   s31 ROM `pp` linker scripts do.

**Why no-c3-caller rather than disabled-by-esp-idf.** These are register wrappers for the
modem-state, beacon-filter and TBTT power block of the newer MACs. C5, C6, C61 and S31 call them
from `pm.o`. The C3's `pm.o` calls none of them. No Kconfig option, and no runtime setting such as
`esp_wifi_set_ps` or `CONFIG_PM_ENABLE` light sleep, can link a body that nothing references. The
power-management domain question therefore doesn't arise.

## Reproduce

    . $IDF_PATH/export.sh      # ESP-IDF v6.1.1; libpp.a must match the pinned sha256
    python3 -B evidence/c3-snowball-08/libpp/desk2_hal_pwr_check.py /tmp/desk-2-hal_pwr-check.json

Expected output: 55 bodies, 0 relocations, 0 archive references in 42 archives (c6 control: 34),
0 ROM linker-script lines, 0 ROM ELF symbols, 0 C3-relevant ESP-IDF files and 4 other-chip ROM
linker scripts.
