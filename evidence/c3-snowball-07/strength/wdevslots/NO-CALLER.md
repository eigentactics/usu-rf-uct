<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libpp bodies whose flash copy has no caller in either image

Open ROM-equivalence debt (coordinator rulings, 2026-12-18). These bodies stay partial/candidate.
Their arms are not the question and they get no one-site proofs, because nothing calls the libpp
body: not in retail, and not in the `C3_ROM_OVERRIDE` image.

| Body | Status | Why the flash body has no caller |
|---|---|---|
| `wDev_IndicateAmpdu` | rom-bound (`rom.ld` 0x400017c4) | There is no `pp_wdev_funcs` slot and no flash referrer. No relocation in the 19 esp32c3 archives names it, and in `wdev.o` no relocation outside its own section (`.wifirxiram.19`) names that section, its labels or the function (`LEMMA-wdev-slots.md`). |
| `ppResortTxAMPDU` | rom-bound (`rom.ld` 0x400016fc) and excluded from `C3_ROM_OVERRIDE` (PENDING, triage-02 hazard 5) | `tools/rom-override` keeps the mask-ROM copy, because the archive body and our C differ from ROM on the Block Ack Request start for a lost non-head MPDU. Its ledger reach note reads "reached only in pre-05975e31 override images". In both images the name resolves to the ROM vector. `wdev_funcs_init` stores that resolved address at `pp_wdev_funcs`+200, so the slot's ROM readers (lemma W) also reach the ROM copy. |
