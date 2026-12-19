<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ppTxPkt: 3 one-way sites infeasible (for review)

`libpp.a` (sha256 `cc2a0cf5…6b8c4b16333`) `pp.o` `ppTxPkt(void *eb, uint32_t kick)`. Ledger: 7/12, partial.

This proof covers 3 of the 5 open sites:

| Site | Arm not taken in domain | Argument |
|---|---|---|
| 0x130 | taken to 0x132 (kick == 0) | **K** |
| 0x16c | taken to 0x1ae (ppMapTxQueue result == 2) | **M'** |
| 0x1b0 | both arms (reached only from 0x1ae) | **M'** |

0x16c and 0x1b0 were approved earlier (review 12, `PROOF-txmap`). That argument used review 09's
lemma M (`g_mesh_is_started` always 0), which is false: `ieee80211_mesh_quick.o` writes the flag
through its section anchor. Those entries are withdrawn, and **M'** re-argues the two sites with the
mesh branch in domain.

Not covered here: 0x6c not-taken to 0x88, and the 0x8c assert-hang. Both need a TID >= 8, or a
TID/AC pair no TX-descriptor writer produces. Snowball 07's `strength/audit-A.md` could not rule out
a frame that reaches ppTxPkt without passing `ieee80211_set_tx_desc`.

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

## M': ppMapTxQueue never returns 2, mesh branch included

`ppMapTxQueue` (flash; its ROM binding is commented out) returns s1. On every path that is the
constant 0, the constant 1, or the result of `pm_on_data_tx` (+0x150). `pm_on_data_tx` (flash only,
with no ROM binding) returns the result of `pm_tx_data_process` (flash only).

`pm_tx_data_process` returns the byte at 15(sp), loaded at +0x44 on every exit:
- **+0x18** stores 0.
- **+0x192 and +0x21a** store the constant 1.
- **+0x1a8** stores s2, which equals 1 on that path: `g_pm`+1, loaded at +0x128 and tested against
  s4 = 1 at +0x12e.
- **+0x238** stores s4, which equals 1 on that path: it is set by +0x12c, and its other definition
  (+0x148) lies on a disjoint path.
- **+0x3e..+0x42** call the word at `esp_mesh_quick_funcs`+0x80 with `&15(sp)`. This runs when
  `g_mesh_is_started` is non-zero, `g_mesh_is_root` is zero and `g_mesh_init_ps_type` is non-zero,
  which is in domain while a mesh runs.
  - The writers of that word are `esp_mesh_quick_funcs_init` (libmesh) and
    `esp_mesh_quick_funcs_deinit`. The scan counts relocation addends, and the anchor `.LANCHOR0` of
    the table's own section in `ieee80211_mesh_quick.o` has no store.
  - `_init` sets a4 = base + 128 (+0xce) and stores `esp_mesh_pm_tx_data_process` at 0(a4) (+0x168).
    `_deinit` memsets the whole 176-byte table to 0.
  - `esp_mesh_pm_tx_data_process` stores to its argument only the constant 0 (+0x12/+0x16) or the
    constant 1 (+0x2c), depending on `pm_check_state` and `pm_is_waked`.

So `pm_tx_data_process`, and with it `ppMapTxQueue`, returns 0 or 1 on every path.

In ppTxPkt, 0xf2 sends result 0 to 0xf4. 0x16c's `bne a0,s2` (s2 = 1 from +0xcc, callee-saved
across the calls) sends result 1 to 0x170. So 0x16c never goes to 0x1ae, and 0x1b0, reached only
through 0x1ae, is never executed.

## Reproduce

Run with the ESP-IDF environment (`source $IDF_PATH/export.sh`). No retail listings are shipped.

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    for a in $L/*.a; do riscv32-esp-elf-objdump -dr --no-show-raw-insn $a; done > all.s
    grep -B4 -E "R_RISCV_CALL\S*\s+ppTxPkt$" all.s
    grep -E "slot=172" evidence/c3-snowball-07/strength/wdevslots/out/scan3x-*.tsv
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=pm_tx_data_process --disassemble=ppMapTxQueue $L/libpp.a
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=esp_mesh_quick_funcs_init \
      --disassemble=esp_mesh_quick_funcs_deinit --disassemble=esp_mesh_pm_tx_data_process $L/libmesh.a
    grep -E "\bieee80211_output_(process|pending_eb)\s*=" \
      $IDF_PATH/components/esp_rom/esp32c3/ld/esp32c3.rom*.ld
