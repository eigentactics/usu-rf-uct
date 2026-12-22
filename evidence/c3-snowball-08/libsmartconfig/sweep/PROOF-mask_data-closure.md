<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# PROOF: mask_data holds a value in {0, 2, 8, 10, 16, 18, 24, 26} (sc-sweep, 2026-12-22)

Status: approved by review 77 (2026-12-22). It backs the screen fact `mask_data+0:1` in
`oracle/rv32/w49_global_facts.json`. A wrong fact can only label more cases (the screen admits
fewer values), never admit a value, so the screen uses it before review; no one-way site rests on it.

## Object and writer

- `mask_data` is `sc_esptouch_v2.o` `.bss.mask_data`, one byte, reached through `.LANCHOR5`.
- The libsmartconfig census (`oracle/rv32/w49_global_writers.json`, anchor- and addend-aware over
  the 17 pinned archives) gives one writer, `sc_set_mask_status`, no escape, and reports the field
  `non_constant` because the stored value is computed.
- `sc_set_mask_status(clear, set)` stores `(mask & ~clear) | set` (one byte load, one byte store).

## Callers

Every relocation naming `sc_set_mask_status` in the pinned archives is a CALL inside
`sc_esptouch_v2.o` (`tools/dead_writers.py`'s scan refuses it, listing the first; the full list is
from the member's relocations). At each call both arguments are immediates set in the call's
block:

| Caller | Call at | clear | set |
|---|---|---|---|
| TOUCH_v2_init_glob | +0x9a | 255 | 0 |
| TOUCH_v2_free_glob | +0xa4 | 255 | 0 |
| sc_get_ssid_passwd | +0x192 | 0 | 16 |
| sc_get_ssid_passwd | +0x214 | 0 | 2 |
| sc_get_ssid_passwd | +0x356 | 0 | 8 |
| sc_get_ssid_passwd | +0x450 | 255 | 0 |
| sc_get_ssid_passwd | +0xae2 | 0 | 2 |

No ESP-IDF source names it, and no ROM script does.

## Closure

From the initial 0, the reachable values are the closure of {0} under x -> 0 and x -> x | s for
s in {2, 8, 16}: the eight subsets of {2, 8, 16}. Concurrent read-modify-write calls (from different
tasks) can lose an update, but every stored value is still (v & ~c) | s for some earlier stored v, so
it stays in the set.

## Use

`sc_get_ssid_passwd` reads the byte at +0x60 (bit 2), +0x16a (bit 16) and +0x250 (bit 8). Its audit
DOUBT arms 0x256 -> 0x392 and 0x398 -> 0x3e0 need bit 8 set on entry to +0x250 (value 10 or 26 is the
in-domain way: +0x214 then +0x356 in an earlier call). With the fact, a case whose fixture byte is
outside the set is labelled and gets twins at admitted values; the regrade keeps in-domain witnesses
for both arms.
