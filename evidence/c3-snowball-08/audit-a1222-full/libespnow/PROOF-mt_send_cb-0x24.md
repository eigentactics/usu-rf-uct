<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# mt_send_cb 0x24 (and 0x62): the NULL-buffer arms

Status: for independent review. Author: a1222-wifi-small (Claude). Audit A-1222-full WRONG
(mt_send_cb; fork-espnow_mt WRONG 6).

Sites (retail libespnow.a `manatick.o`, `.text.mt_send_cb`):
- 0x24 `bnez s0, 0x60`: arm 0x24 -> 0x26 is `eb == NULL` (only witness: case 12);
- 0x62 `bnez a5, 0x8e` after 0x60 `lw a5, 44(s0)`: arm 0x62 -> 0x64 is `eb->desc (+44) == NULL`
  (only witness: case 13).

## 1. How the body is entered

mt_send_cb is address-taken: its only references in the 17 pinned archives are HI20/LO12 at
`mt_init` +0x38/+0x40, passed to `pp_register_tx_cb(mt_send_cb, 7, 0)` (tail call to
`ppRegisterTxCallback`), which stores it at `pTxRx`+12+4·(212+7) = `pTxRx`+888 (+0x2e..+0x36).

Readers of that slot. Syntactic census of `addi ..,212` index forms and constant `888(`
offsets: flash libpp has `addi ..,212` only in `ppRegisterTxCallback`,
`ppUnregisterTxCallback` and `ppProcTxCallback`; the ROM (`esp32c3_rev3_rom.elf`) has it only in
ROM `ppProcTxCallback` (0x40041646). The constant-888 loads found (ROM
`r_llc_*_con_upd_proc_continue`, libbtdm_app) use BLE function-table bases (`r_ip_funcs_p`,
`r_modules_funcs_p`), not `pTxRx`. This census is syntactic, not CFG-based; a CFG tracer run
(review 56 tools) is still owed for the ROM.

Which copy runs: the default `ESP32C3_REV_MIN` is 3, so `esp32c3.rom.eco3.ld` is linked and
binds `ppProcTxCallback` to ROM 0x40001b30 (jump to 0x40041610). Flash callers
(`ppProcTxDone` +0x86, `lmacTxDone` +0x14, and the `pp_wdev_funcs` slot +732 stored by
`wdev_funcs_init` +0x434) then reach the ROM copy. The flash copy has the same entry sequence.

## 2. The invoker dereferences eb and eb->desc first

Both copies of `ppProcTxCallback` begin `lw a5, 44(a0)` then `lw ..., 20(a5)` (ROM 0x40041610,
0x40041616; flash +0x0, +0x6), before any callback call (ROM 0x40041656 `jalr a5` with
`mv a0, s3`, s3 = the entry a0).

- eb == NULL: the first load is from 0x2c.
- eb->desc == NULL: the second load is from 0x14.

Both addresses are below 0x20000000, so by [P-abort-PMP] (`PROOF-P-abort-pmp-null.md`, approved
in review 70) the execution ends there, before mt_send_cb runs.

Independently of [P-abort-PMP], the flash `ppProcTxDone` tests the dequeued eb (`bnez a0` at
+0x4c) before its call at +0x86. `lmacTxDone` loads `44(a0)` at entry.

## Claim

- 0x24: mt_send_cb is never entered with eb == NULL in domain. This needs both [P-abort-PMP]
  and a flow-sensitive census of the readers of the pTxRx callback slot (+888) that feed a
  `jalr`, over flash libpp/libnet80211 and ROM rev3 and rev101, with ppProcTxCallback (every
  copy) as the positive control (review 72). [P-abort-PMP] covers only invokers known to
  dereference eb first; the census must show ppProcTxCallback is the only invoker. The caller
  census of ppProcTxDone is then not needed. Status: census run (below); escape rows still to class.
- 0x62: closes only with [P-abort-PMP] and a stability premise. That premise is that eb+44 is
  not cleared between `ppProcTxCallback`'s load and mt_send_cb's reload at 0x60. Both run
  synchronously on the TX-done task, but eb is a heap object, so a points-to lemma for eb+44 is
  owed. Until then 0x62 stays debt; a case built from a real TX-done eb cannot witness its
  NULL arm.

Cases 12 and 13 are labelled. 0x24 goes to `tools/infeasible_sites.json` after approval.
0x62 stays one-way and the body stays partial until the premise is shown.

## Slot-reader census (review 72 condition; `txcbflow.py`, results in `txcbflow-results.txt`)

`txcbflow.py` is a forward may-analysis over each function's CFG (romflow style), with these
inputs:
- flash: all 12 pinned C3 Wi-Fi/PHY/BT archives (`objdump -dr`);
- ROM: esp-rom-elfs rev0, rev3 and rev101 (`objdump -d`).

**What it tracks.** The address of `pTxRx` comes from relocations (flash) or from lui/addi to
0x3fcdf968 (ROM); `TxRxCxt` is tracked too. From there it follows the object pointer P = `*pTxRx`
plus constants, widening to "unknown" after add/sub/or or past ±4096. It records every load from
P+[860, 960) or P+unknown, and whether the loaded word reaches a `jalr`/`jr` target.

**Controls.**
- `--self-test` passes: a load of +888 through `pTxRx` is caught, and the same load through a
  register reloaded from another global is rejected.
- The positive control holds: ppProcTxCallback has a `jalr` row in flash libpp, in ROM rev3
  (0x40041656) and in ROM rev101 (0x40043bc0).

**Result.** In every listing, the only functions whose `jalr` target comes from the callback array
are:

| Function | Load | `jalr` target |
|---|---|---|
| ppProcTxCallback (flash, rev3, rev101) | P+956, the bitmap | P+unknown, indexed by the set bit |
| ppRxPkt | P+936 and P+940 (slots 19 and 20) | fixed offsets, not +888 |
| ppProcessRxPktHdr | P+944 (slot 21) | a fixed offset, not +888 |
| ppProcTxDone, rev0 only | — | — |

The rev0 ppProcTxDone row does not apply to a default build (minimum revision 3).

No other archive derives P at all.

**Residual: escape rows.** P-derived values are stored to memory or passed to calls: 157 rows in
flash libpp, 33 in rev3 and 28 in rev101. These are the transmit/receive queue manipulations
(ppDequeueTxQ, ppSearchTxQueue, ppCalTxAMPDULength, …). An interior pointer that escapes this
way and is later used to load slot +888 and call through it would not be seen. These rows still
have to be classed; until then 0x24 stays one-way.
