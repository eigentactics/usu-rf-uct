<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ppTxPkt: 0x130 taken arm infeasible (for review)

`libpp.a` (sha256 `cc2a0cf5…6b8c4b16333`) `pp.o` `ppTxPkt(void *eb, uint32_t kick)`. Ledger: 7/12, partial.

This proof covers 0x130 only: the taken arm to 0x132, which needs kick == 0 (argument **K**).

Not covered here:
- 0x16c and 0x1b0. They need `ppMapTxQueue` to return 2, which comes from the mesh branch of
  `pm_tx_data_process`. That branch is in domain: `g_mesh_is_started` is written by
  `ieee80211_mesh_quick.o` through its section anchor, and review 09's lemma M is withdrawn.
  These are cases.
- 0x6c not-taken to 0x88, and the 0x8c assert-hang. Both need a TID >= 8, or a TID/AC pair no
  TX-descriptor writer produces. Snowball 07's `strength/audit-A.md` could not rule out a frame
  that reaches ppTxPkt without passing `ieee80211_set_tx_desc`.

Sources this proof builds on:
- the review-23-approved slot lemma, `evidence/c3-snowball-07/strength/wdevslots/` (`out/slotmap.txt`,
  `out/scan3x-*.tsv`, `out/escapes-*.tsv`);
- snowball 07's `strength/audit-A.md`, the ppTxPkt section.

## K: kick == 1 at every real call

- **Flash.** The only call relocations to `ppTxPkt` are in five functions:
  - `ieee80211_output_pending_eb`, `ieee80211_output_raw_process`, `ieee80211_output_process` and
    `ieee80211_pm_tx_null_process` (libnet80211);
  - `ic_tx_pkt` (libpp).

  Each sets a1 to 1 immediately before the call. `ic_tx_pkt` is a tail call: a1 = 1, then a jump.
- **Address taken.** The only other relocation is in `wdev_funcs_init`. The slot lemma's
  `out/slotmap.txt` gives `pp_wdev_funcs` **+172** = `ppTxPkt`.
- **ROM readers.** `out/scan3x-{rev0,rev3,rev101}.tsv` list exactly two readers of +172 in each
  revision:
  - **ROM `ieee80211_output_process`** (unbound: commented out in `esp32c3.rom.ld`). It sets a1 to
    1 two instructions before the call.
  - **ROM `ieee80211_output_pending_eb`** (bound at 0x40001864). On its loop, a1 is set to 1 at +0x38
    (rev3), after the `net80211_funcs` call. Nothing writes a1 between there and the slot call at
    +0x30 (+0x28 load, +0x30 `jalr`), and the loop enters the call only through that point.
    `out/escapes-*.tsv` records this site as "ARG-ESCAPE a2=0 … HARMLESS (not a parameter)".
- **Flash table calls.** No flash function that references `pp_wdev_funcs` loads `…,172(reg)` from a
  non-stack base.
- So a1 = 1 on entry and is held in s1 (+0x14). s1 is not rewritten before 0x130, so the `bnez` at
  0x130 always goes to 0x140.

## Reproduce

Run with the ESP-IDF environment (`source $IDF_PATH/export.sh`). No retail listings are shipped.

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    for a in $L/*.a; do riscv32-esp-elf-objdump -dr --no-show-raw-insn $a; done > all.s
    grep -B4 -E "R_RISCV_CALL\S*\s+ppTxPkt$" all.s
    grep -E "slot=172" evidence/c3-snowball-07/strength/wdevslots/out/scan3x-*.tsv
    grep -E "\bieee80211_output_(process|pending_eb)\s*=" \
      $IDF_PATH/components/esp_rom/esp32c3/ld/esp32c3.rom*.ld
