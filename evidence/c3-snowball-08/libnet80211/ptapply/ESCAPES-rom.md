<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Escape rows that ESCAPES-gic.md never enumerated: ROM-originated and outside libnet80211 (APPROVED, infeasible review 68)

Author: pt-apply (claude/pt-apply), 2026-12-22, after review 68 §3 items 2–3. ESCAPES-gic.md's 81 rows
come from the flash `globflow.py` census of libnet80211. Two kinds of row were missing:

- **ROM-originated rows:** a `g_ic`-derived register at a call, or a `g_ic`-derived value stored to
  memory, inside a ROM body. Source: [romflow.py](romflow.py) (review 68's flow-sensitive tracker),
  output [rom-gic16.txt](rom-gic16.txt). These rows are independent of the target range.
- **Rows in other archives:** the only direct `g_ic` references outside libnet80211 in the 17 pinned
  archives (relocations naming `g_ic` or `g_ic_ptr`; the per-archive listing grep is in Reproduce) are
  libpp `pm_tx_null_data_done_process` 0xdc (loads +16), libpp `trc_update_ifx_phy_mode` 0xc/0x46
  (loads +468) and libespnow `mt_set_peer_rate_config` 0x36 (loads +16/+20). None stores to `g_ic`.
  One is an escape row.

The classes are ESCAPES-gic.md's: NL (register dead at the callee's entry, `../proofs2/livein.py`
with ROM-bound callees on their ROM bodies), NS (the slot's prototype does not take the register,
`../proofs2/osi_arity.txt`), T (the `ETSTimer` at +588/+700), R (the callee only reads through it and
keeps no copy). One new class, **TQ**, for the retained tail pointer.

## ROM rev3 (the default image's ROM)

| Function | Address | Register(s) / store | Callee | Class | Why |
|---|---|---|---|---|---|
| `ieee80211_output_pending_eb` | 0x40043c80 | a3 = `g_ic`+420 | `pp_wdev_funcs`+172 = `ppTxPkt` | NL | `ppTxPkt`: live-in a0 a1. Slot identity: `wdev_funcs_init` stores `ppTxPkt` at table+128+44 (its +0x24c, base set by `addi a4,a5,128` at +0x1da, a5 = the allocated table stored in `pp_wdev_funcs`); the flash twin calls `ppTxPkt` directly at the same point |
| `ieee80211_output_pending_eb` | 0x40043ca6 | stores `g_ic`+420 into `g_ic`+424 | (retained) | TQ | +420/+424 is the cached-eb queue head/tail. The ROM user of the tail, `ieee80211_output_process` (0x40044196..0x400441a2), stores through it only at offset 0 (`*tail = eb`, then tail = eb+40), so a write through the retained value lands at `g_ic`+420..423. The flash twins do the same and globflow's pointer cells model them (no census row at +16..19, +116..119) |
| `ieee80211_output_process` | 0x40044064 | a4 = `g_ic` | OS-adapter slot 84 `_mutex_lock(a0)` | NS | one parameter |
| `check_bss_queue` | 0x40044ad0 | a5 = `g_ic` | ROM `memcmp(a0, a1, a2)` | NS | three parameters; `memcmp` writes no memory |
| `sta_input` | 0x40045140 | a5 = `g_ic` | ROM `memcmp` | NS | as above |
| `ieee80211_ampdu_start_age_timer` | 0x4004546c | a0 = `g_ic`+588; a5 = `g_ic` | slot 240 `_timer_arm_us(a0, a1, a2)` | T; NS | writes the 20-byte `ETSTimer` at +588..607 only |
| `wifi_rf_phy_enable` | 0x400457b6 | a4 = `g_ic` | slot 200 `_wifi_pm_sleep_lock_acquire()` | NS | no parameters |
| `wifi_rf_phy_disable` | 0x40045868 | a4 = `g_ic` | `pp_wdev_funcs`+600 = `ic_mac_deinit` | NL | live-in a1 a2 a6 a7 (a4 dead). Slot identity: `wdev_funcs_init` +0x710, table+512+88 |
| `ieee80211_crypto_decap` | 0x40045968 | a4 = `g_ic` | cipher +0x14 (`ccmp/tkip/wep/gcmp/sms4_decap`, [datawords-cipher.txt](datawords-cipher.txt)) | NL | a4 dead in all five (the flash row 0x9e a4 is NL for the same reason) |

The other ten rev3 functions that derive `g_ic` have no call row, no retained value and no store in
+16..19 or +113..119 (rom-gic16.txt).

## ROM rev0 and rev101 (non-default chip revisions)

- **rev0** has the same rows as rev3 at its own addresses (0x400434d8 and 0x400434fe in
  `ieee80211_output_pending_eb`, 0x400438c8, 0x400442a2, 0x40044c40, 0x40044f86, 0x4004503c,
  0x4004513c), without the `sta_input` row. Same classes.
- **rev101** has the rev3 rows at its addresses (`ieee80211_output_pending_eb` passes `g_ic`+420 in a4,
  NL by the same `ppTxPkt` live-in; the tail store; `ieee80211_output_process` slot 84; `sta_input`
  `memcmp` with a3, NS; the timer, T/NS; `wifi_rf_phy_disable` slot 600, NL; `ieee80211_crypto_decap`
  a4, NL), plus two:
  - `wifi_get_macaddr` 0x400463dc: `memcpy(dst = the caller's buffer, src = g_ic+520 or +526, 6)`,
    with a4/a5 also `g_ic`-derived: R (source only) and NS (memcpy takes a0..a2);
  - `ieee80211_crypto_encap` 0x40047574: a4 = `g_ic` at the cipher encap call: NL (a4 dead in all five
    encap functions; [PROOF-esc-crypto_encap.md](PROOF-esc-crypto_encap.md)).

## Outside libnet80211

| Function | Site | Register | Callee | Class | Why |
|---|---|---|---|---|---|
| libespnow `mt_set_peer_rate_config` | 0x52 | a5 = `g_ic` | `chm_get_current_channel` | NL | live-in a1 only (livein.py) |

`pm_tx_null_data_done_process` and `trc_update_ifx_phy_mode` only load from `g_ic` and pass no
`g_ic`-derived value to a call (review 68 §3 item 2, re-read here). A `g_ic`-derived value that
libnet80211 code passes into another archive is already one of ESCAPES-gic.md's ESC_EXT rows (the flash
census reports every call leaving libnet80211).

## Rows the single-order census missed (globflow fix, 2026-12-22)

The pp-refresh lane made `globflow.py` order-independent (claude/pp-refresh 397ec7fd; its
`rerun-20261222/missed-rows.tsv`). The union census ([census-gic16.txt](census-gic16.txt), regenerated
with that tool, 12 orders) has 6 escape sites that the 2026-12-21 census lacked, the same 6 for
`g_ic:16-19` and `g_ic:116-119` (18 and 10 table rows in missed-rows.tsv count them per target and per
frame slot). Readers of the cells were found with [cell/cellread.py](cell/cellread.py) and
[cell/tailuse.py](cell/tailuse.py) ([cell-readers.txt](cell-readers.txt)) and read by hand.

| Site | What escapes | Class | Why |
|---|---|---|---|
| ESC_MEM `chm_init` 0xdc | `&g_ic` stored as word 0 of the object `g_chm` points to | **UR** (unread cell) | No function in the 17 archives or in the rev0/rev3/rev101 ROMs loads word 0 of that object (cellread: loads of `g_chm`, then of +0; the ROM reaches `g_chm` at 0x3fcdf864). The object pointer is stored nowhere else and is passed only to `chm_set_home_channel` (in a5) and `chm_change_channel` (in a6), where those registers are dead (livein.py). So the copy is never used |
| ESC_MEM `clear_bss_queue` 0x74 | `g_ic`+304 stored at `g_ic`+308 | **TQ** (bss queue tail) | the base is `&g_ic` on every path (set at 0x3e, callee-saved, untouched until the return path's restore). Every store through a value read from +308 or through the queue's next-links is at offset 0, so a retained +304 is written only at +304..307 |
| ESC_MEM `scan_add_ssid.isra.0` 0x1ce | `g_ic`+304 stored at `g_ic`+308 | **TQ** | as above (base `&g_ic`, set at 0x4c) |
| ESC_MEM `ieee80211_scan_attach` 0x9a | `g_ic`+420 stored at `g_ic`+424 | **TQ** | the cached-eb queue: the same tail as the ROM `ieee80211_output_pending_eb` row above; its 7 flash users and the ROM user store only at offset 0 (+420..423) |
| ESC_MEM `scan_start` 0xe0 | `g_ic`+304 (the scan-done callback argument) stored at word 64 of the object `g_scan` points to | **P/V** (reduces to existing rows) | its only reader is `scan_done` (none in ROM, which reaches `g_scan` at 0x3fcdf868 and reads only +70): it passes the value to the scan-done callback (ESCAPES-gic rows `scan_done` 0x1c8 a0/a5, class P) and to a VERBOSE `wifi_log`; `scan_start_handler` passes it to `wifi_log` as a variadic argument. Log arguments are class V |
| ESC_STK `wifi_log` 0x98 (frame slots 64, 68, 76) | `g_ic`-derived variadic arguments in the `va_list` handed to the OS-adapter log slot | **V** | console/log text only; no `%n` in any pinned archive string (2026-12-21 ruling on console text; the existing `wifi_log` 0x62 a7 row is V for the same reason) |

None of these can write `g_ic`+16..19 or +116..119 (UR: never used; TQ: +304..307 or +420..423; P and
V as in ESCAPES-gic.md).

The two rows the new census drops (`esp_wifi_set_ap_key_internal`'s INDEXED 0x66 row, now bounded,
and the ESC_IND 0x64 row's offset, now 420) only narrow it; their earlier classes still apply.

## Result

Every ROM-originated and outside-libnet80211 escape row has a class, and none can write `g_ic`+16..19,
+116..119 or +509: NL/NS write nothing through the register, T writes +588..607, R writes nothing
through it, and TQ writes +420..423. With ESCAPES-gic.md's 81 flash rows (79 classed there, `free_bss_info`
F and `ieee80211_crypto_encap` W here) and the six sites the single-order census missed (above),
premise E has no unclassed row left.

## Reproduce

```sh
for r in rev0 rev3 rev101; do python3 -B romflow.py lst/rom_$r.s 16 19; done
controls/run-romflow.sh lst          # synthetic controls + the +582/+583 ROM positives
python3 -B ../proofs2/livein.py lst --rom ../proofs2/romnames.txt --rom-listing lst/rom_rev0.s \
  --rom-listing lst/rom_rev3.s --rom-listing lst/rom_rev101.s ppTxPkt:a3 ppTxPkt:a4 ic_mac_deinit:a4 \
  ccmp_decap:a4 tkip_decap:a4 wep_decap:a4 gcmp_decap:a4 sms4_decap:a4 chm_get_current_channel:a5 \
  hostap_input:a5                    # control: a5 dead, as in livein-esc.txt
for f in lst/*.s; do grep -nE 'R_RISCV_\S+\s+g_ic(_ptr)?([+-]0x[0-9a-f]+)?$' $f; done   # direct references
riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=wdev_funcs_init libpp.a   # slots 172, 600; not tracked
```
