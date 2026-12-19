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
| 0x16c | taken to 0x1ae (ppMapTxQueue result == 2) | **M** |
| 0x1b0 | both arms (reached only from 0x1ae) | **M** |

The other two are left open. Both need a TID >= 8, or a TID/AC pair no TX-descriptor writer produces:
- 0x6c not-taken to 0x88;
- 0x8c to 0x90, the assert-hang.

Snowball 07's `strength/audit-A.md` could not rule out a frame that reaches ppTxPkt without passing
`ieee80211_set_tx_desc`, which would still carry `esf_buf_alloc`'s TID 15 / AC 0.

Sources this proof builds on:
- the review-23-approved slot lemma, `evidence/c3-snowball-07/strength/wdevslots/` (`out/slotmap.txt`,
  `out/scan3x-*.tsv`, `out/escapes-*.tsv`);
- snowball 07's `strength/audit-A.md`, the ppTxPkt section and the domain facts;
- `PROOF-lmacSetTxFrame.md` P2, which shows `g_mesh_is_started` is always 0.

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

## M: ppMapTxQueue never returns 2

`ppMapTxQueue` (flash; its ROM binding is commented out) returns s1. On every path that is the
constant 0, the constant 1, or the result of `pm_on_data_tx` (+0x150). `pm_on_data_tx` (flash only,
with no ROM binding) returns the result of `pm_tx_data_process` (flash only).

`pm_tx_data_process` returns the byte at 15(sp), loaded at +0x44 on every exit:
- **+0x18** stores 0.
- **+0x192 and +0x21a** store the constant 1 (a5 = 1).
- **+0x1a8** stores s2. On that path s2 is `g_pm`+1, loaded at +0x128 and required to equal s4 = 1 at
  +0x12e, so the store is 1.
- **+0x238** stores s4. That path enters through +0x1ae, the `g_pm`+1 == 2 branch, after +0x12c set
  s4 = 1. s4's only other definition (+0x148) lies on the +0x132 path, which never reaches +0x1ae, so
  the store is 1.
- **+0x3e** passes `&15(sp)` to a mesh function pointer, so the byte could become anything. That call
  runs only when the `g_mesh_is_started` byte loaded at +0x4 is non-zero: +0x20 branches to +0x5a
  when it is 0.

By P2 of `PROOF-lmacSetTxFrame.md`, `g_mesh_is_started` is always 0. So `pm_tx_data_process` returns
0 or 1, and so does `ppMapTxQueue`. `tools/stub_retsets.py` on `pm_tx_data_process` agrees: 0, or the
byte at 15(sp).

In ppTxPkt, 0xf2 sends result 0 to 0xf4, and 0x16c's `bne a0,s2` (s2 = 1, +0xcc) sends result 1 to
0x170. So 0x16c never goes to 0x1ae. 0x1b0 is reached only through 0x1ae, so both its arms are
infeasible.

## Reproduce

Run with the ESP-IDF environment (`source $IDF_PATH/export.sh`). No retail listings are shipped.

    L=$IDF_PATH/components/esp_wifi/lib/esp32c3
    for a in $L/*.a; do riscv32-esp-elf-objdump -dr --no-show-raw-insn $a; done > all.s
    grep -B4 -E "R_RISCV_CALL\S*\s+ppTxPkt$" all.s
    riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=pm_tx_data_process --disassemble=ppMapTxQueue $L/libpp.a
    grep -E "slot=172" evidence/c3-snowball-07/strength/wdevslots/out/scan3x-*.tsv
    grep -E "\b(ppMapTxQueue|pm_on_data_tx|pm_tx_data_process|ieee80211_output_(process|pending_eb))\s*=" \
      $IDF_PATH/components/esp_rom/esp32c3/ld/esp32c3.rom*.ld
    IDF_PATH=$IDF_PATH python3 tools/stub_retsets.py pm_tx_data_process
