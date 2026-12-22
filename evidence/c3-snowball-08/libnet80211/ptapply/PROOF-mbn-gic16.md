<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ieee80211_max_bandwidth_negotiation_process: the nine g_ic+16 re-tests (COMPLETE given premise E, for review)

Author: pt-apply (claude/pt-apply), 2026-12-21. **Status: approved (infeasible review 68, second pass, 2026-12-22; REVIEW-68.md).** The proof is closed except
for what it shares with [../proofs2/PROOF-wcp-gic116.md](../proofs2/PROOF-wcp-gic116.md), which is
itself under review: the classification of the 79 settled escape rows in
[../proofs2/ESCAPES-gic.md](../proofs2/ESCAPES-gic.md), and Corollary P1 of
[../proofs2/PROOF-wcp-menuconfig97.md](../proofs2/PROOF-wcp-menuconfig97.md). The two rows that were
open there are settled in [PROOF-esc-free.md](PROOF-esc-free.md) and
[PROOF-esc-crypto_encap.md](PROOF-esc-crypto_encap.md); the rows ESCAPES-gic.md never enumerated (ROM-originated,
and one in libespnow) are classed in [ESCAPES-rom.md](ESCAPES-rom.md). Revised after review 68. One domain question is flagged in §5 (an
application log hook running in interrupt context); the proof assumes the answer stated there.

Archive: the pinned C3 `libnet80211.a` (sha256 `ce1d11b7…1290`), member `wl_cnx.o`,
`.text.ieee80211_max_bandwidth_negotiation_process`. Offsets are from the function. Ledger: whole, partial, 14/23; the nine sites below are its only one-way sites
(strength-cnx/census.json, class debt).

| Site | Test | Arm never taken | Claim |
|---|---|---|---|
| 0x86 | re-load of `g_ic`+16 (0x80) equals the vap | fall-through | infeasible |
| 0xa6 | the same re-load (0x80) | fall-through | infeasible |
| 0xc6 | re-load at 0xc0 | fall-through | infeasible |
| 0xd0 | reached only after 0xc6 falls through | both | unreachable |
| 0xf4, 0x10a, 0x12c | re-load at 0xee | fall-through | infeasible |
| 0x142 | re-load at 0xee (`bne`) | taken | infeasible |
| 0x154 | re-load at 0x14e | fall-through | infeasible |

## 1. The window

- s0 = `&g_ic` (HI20/LO12 pair at 0x4/0x2a), s1 = `ni->vap` (word at a0+0, loaded at 0x10). Both are
  callee-saved and are not written again in the body.
- 0xe loads word `g_ic`+16; 0x18 returns unless it equals s1. Every later instruction therefore runs
  with `g_ic`+16 = s1 at 0xe.
- The body re-loads `g_ic`+16 at 0x80, 0xc0, 0xee and 0x14e. Each site in the table compares one of
  those re-loads with s1. The arm in the table needs `g_ic`+16 to differ from s1 at the re-load, i.e.
  a store to `g_ic`+16..19 between 0xe and that re-load (window W).
- **Calls in W.** The only call on any path from 0xe to a re-load is `ieee80211_is_40mhz_valid_bw`
  (0x66). Its direct-call closure (`cg.py desc`) is `ieee80211_regdomain_get_country`,
  `ieee80211_get_regdomain`, `memcmp` (ROM libc), `get_channel_max_bandwidth`,
  `chm_get_band_from_chan`, `ieee80211_regdomain_min_chan` and one `wifi_log`. None of them is bound to
  ROM (`esp32c3.rom*.ld`), none calls through a function pointer or an OS-adapter slot, and none
  stores anywhere but its own stack frame. The `wifi_log` (ERROR) in `get_channel_max_bandwidth` runs
  only when its second argument is NULL; `ieee80211_is_40mhz_valid_bw` calls it only after
  `ieee80211_get_regdomain` returned non-NULL (its `beqz a0` at 0x18 skips the call). So W runs no
  application code and has no [P-abort] point.
- **Stores in W by the body itself.** `sw 324(s1)` at 0x7a and 0xe8 (the vap's +324 word) and nothing
  else before a re-load (the byte stores at `g_ic`+666/667/670/671 are each followed directly by the
  return). Neither store is in the census of §2, so neither can reach `g_ic`+16..19 (that would need
  s1 = `g_ic`−308, a `g_ic`-derived value that the census would list).

## 2. Every writer of g_ic+16..19

`globflow.py` (anchor- and addend-aware), in the order-independent version of claude/pp-refresh
397ec7fd (`../globals/rerun-20261222/README.md` there), libnet80211.a + `esp32c3.rom.ld` names, targets
`g_ic:16-19` and `g_ic:116-119`; [census-gic16.txt](census-gic16.txt) is the union of 12 orders (4 hash
seeds, 8 seeded worklist orders), in which the writer rows and the escape sites are identical in every
order (42 writer sites, 178 escape sites, no step limit hit). The union is complete for sites; its escape
offsets are the union over the 12 runs and cover other orders only by subsumption, which is enough here
because every escape row is classed whatever its offset. Both targets have the same writer rows and
the same 38 escape groups (110 sites). Compared with the 2026-12-21 single-order run it has 6 more
escape sites (classed in [ESCAPES-rom.md](ESCAPES-rom.md), "Rows the single-order census missed") and
one fewer INDEXED row (`esp_wifi_set_ap_key_internal` 0x66, now bounded; its row below stays as
written).

| Row | Address written | Settled by |
|---|---|---|
| STORE `wifi_create_sta` 0x4c, 0x120 | +16 | runs only under `wifi_set_mode_process` / `wifi_start_process` (IPC handlers) |
| STORE `wifi_destroy_sta` 0x4c | +16 | runs only under `wifi_set_mode_process` / `wifi_start_process` / `wifi_stop_process` (IPC) |
| BULK `wifi_init_process` 0x4c memset 760 | +0..+759 | IPC handler |
| BULK `scan_profile_check` 0x640, `wifi_connect_process` 0x2b6 | from +492, from +720 | destination above +19 |
| INDEXED `esp_wifi_set_ap_key_internal` 0x66 | +320 + 4·s0, s0 a byte | at least +320 (PROOF-wcp-gic116 §2) |
| INDEXED `ieee80211_mt_key_set_mask` 0x1a / `_clear_mask` 0x1e | +456 + 4·a0, a0 a byte | at least +456 (PROOF-wcp-gic116 §2) |
| INDEXED `ieee80211_ccmp_decrypt` 0x194/0x196, `ieee80211_set_appie` 0x13a, `wifi_station_set_config_local_2.constprop.0` 0x456 | base + unbounded index | settled by task, as in PROOF-wcp-gic116 §2 (receive dispatch / the `ieee80211_ampdu_age_handle` timer; IPC; IPC) |

Roots by `cg.py ctx` over the 17 pinned archives ([roots-gic16.txt](roots-gic16.txt)). The classes
(IPC handler, ieee80211 timer, receive dispatch) are PROOF-started §C's
(`evidence/c3-snowball-07/strength/started/`): IPC handlers run on ppTask, inline when the caller is
ppTask and otherwise posted with `pp_post(6, …)`; the timers and receive slots are dispatched by ppTask.

So every writer that can reach `g_ic`+16..19 runs only on ppTask. No writer runs in the
`esp_wifi_init`/`esp_wifi_deinit` caller task: the census lists none in `esp_wifi_init_internal`,
`wifi_init_in_caller_task`, `esp_wifi_deinit_internal` or `wifi_deinit_in_caller_task`.

**Scope beyond libnet80211.** In the 17 pinned archives the only direct `g_ic` references outside
libnet80211 (relocations naming `g_ic` or `g_ic_ptr`) are libpp `pm_tx_null_data_done_process` 0xdc
(loads +16), libpp `trc_update_ifx_phy_mode` 0xc/0x46 (loads +468) and libespnow
`mt_set_peer_rate_config` 0x36 (loads +16/+20) (review 68 §3 item 2; the grep is in Reproduce). None of
them stores to `g_ic`. The one escape among them (`mt_set_peer_rate_config` 0x52, a5 = `g_ic` at a
call of `chm_get_current_channel`) is classed in [ESCAPES-rom.md](ESCAPES-rom.md) (NL).

**ROM.** [romflow.py](romflow.py) (review 68's flow-sensitive tracker; it replaces romgic.py, which
review 68 showed unsound: it missed the `addi …,-1952` / `lw …,0(…)` form and folded offsets, and did
not check that the `lui` register still held its value) finds 18, 18 and 17 functions deriving `g_ic`
in rev0, rev3 and rev101, and **no store to `g_ic`+16..19 (or +113..119) in any revision**
([rom-gic16.txt](rom-gic16.txt)). Controls ([controls/run-romflow.sh](controls/run-romflow.sh)): on a
synthetic listing the `lw -1952`, `addi -1952`/`lw 0` and folded-`addi` store forms are all found and a
different-global load through a recycled `lui` register is rejected; on the real rev0 and rev3 listings
the known writers of `g_ic`+582 (`wifi_rf_phy_enable`/`_disable`) and +583
(`ieee80211_ampdu_start_age_timer`) are found. The tracker is intraprocedural; every place where a
ROM body passes or stores a `g_ic`-derived value is a row of [ESCAPES-rom.md](ESCAPES-rom.md).

## 3. Premise E: the escape rows

The single-order census's 30 escape groups are the 81 (site, register) rows of ESCAPES-gic.md; the
6 sites the fixed census adds are classed in ESCAPES-rom.md (UR, TQ, P/V, V). Every settled class carries
over from +116 to +16: T writes +588..+607 or +700..+719, M writes +520..+531, and NL, NS, NR, NJ, V, R
and K do not write through the address. The P rows are ppTask-only functions with synchronous callees.
The two rows that were open:

- `free_bss_info` 0x54: settled by Lemma F, [PROOF-esc-free.md](PROOF-esc-free.md) (no context or
  provenance needed);
- `ieee80211_crypto_encap` 0x72: [PROOF-esc-crypto_encap.md](PROOF-esc-crypto_encap.md), re-anchored to
  the ROM rev3 body that the default image runs.

Rows ESCAPES-gic.md never enumerated (review 68 §3 item 3): the ROM-originated rows (8 rev3 functions,
including `ieee80211_output_pending_eb`'s store of `g_ic`+420 into the +424 queue tail) and the one
libespnow row. [ESCAPES-rom.md](ESCAPES-rom.md) lists and classes all of them (NL, NS, T, R, and TQ for
the tail, whose users write only +420..423). None reaches +16..19.

## 4. Concurrency

The body runs only on ppTask: its 11 direct-call roots ([roots-gic16.txt](roots-gic16.txt)) are all
receive-dispatch slots, the ppRxPkt receive callback and one ieee80211 timer (PROOF-started §C
classes).

- Writers on ppTask cannot run inside W: W contains no call that runs application code or a writer
  (§1), and Corollary P1 (one ppTask instance runs handlers at a time, re-justified after review 62)
  excludes a second ppTask. The review-62 trace (aborted waits, deinit and re-init while a surviving
  ppTask is inside a handler) does not change this: the re-init's `wifi_init_process` runs on the new
  ppTask, which exists only after the survivor is deleted.
- Other tasks (application tasks at any priority, the esp_timer task, ESP-IDF tasks) and the two
  interrupt handlers run no census row: the rows are all ppTask-only, and the handlers
  (`wDev_ProcessFiq`, `bb_intr_handl`) reach only interrupt-status registers, the `pp_post` event flags
  and its queue slots (`cg.py desc`: 15 functions and 1).

## 5. Flagged: an application log hook in interrupt context

`wDev_ProcessFiq` calls `pp_post`, which contains a WARNING `wifi_log`. With the default
`LOG_VERSION_1`, `esp_log_writev` calls the application's vprintf hook even in an ISR. A hook that
called a Wi-Fi API from there would see `current_task_is_wifi_task()` true when the interrupt arrived
on ppTask, and `ieee80211_ioctl` would run the IPC handler inline, inside W.

This proof takes such an execution as out of domain: every Wi-Fi API takes `wifi_api_lock` (a
FreeRTOS mutex) before it posts or runs a handler, and FreeRTOS forbids calling non-`FromISR` API
functions from an ISR. The named window is **W-ISR-API**: "executions after an application callback
running in interrupt context calls a FreeRTOS blocking API". The coordinator accepted W-ISR-API as a named UB window (COORDINATOR-NOTES, 2026-12-21);
PROOF-wcp-gic116 and PROOF-started now carry a note naming it.

## 6. Conclusion

Given the review of ESCAPES-gic.md's 79 rows, Corollary P1, the two row proofs and ESCAPES-rom.md here,
and W-ISR-API,
`g_ic`+16 does not change inside W, so the nine arms in the table are infeasible (0xd0 unreachable),
and the body can move to strong (23/23 counting the infeasible arms).

## Reproduce

```sh
# listings as in ../globals/README.md "Commands" (lst/: objdump -dr and readelf -rW of the 17 archives;
# not committed). The ROM listings: objdump -d of esp32c3_rev{0,3,101}_rom.elf (esp-rom-elfs 20260528).
G=../globals    # globflow.py / order_sweep.py / report.py as of claude/pp-refresh 397ec7fd
python3 -B $G/order_sweep.py $G/globflow.py out16 --lst lst --idf $IDF_PATH \
  --archives $IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a \
  --rom-ld $IDF_PATH/components/esp_rom/esp32c3/ld/esp32c3.rom.ld \
  --target g_ic:16-19 --target g_ic:116-119
python3 -B $G/report.py out16-union.json > census-gic16.txt
for a in lst/*.s; do python3 -B cell/cellread.py $a g_chm 3fcdf864 0; python3 -B cell/cellread.py $a g_scan 3fcdf868 64; done
python3 -B ../proofs2/cg.py lst ctx wifi_create_sta wifi_destroy_sta wifi_init_process \
  ieee80211_max_bandwidth_negotiation_process > roots-gic16.txt
python3 -B ../proofs2/cg.py lst desc ieee80211_is_40mhz_valid_bw wDev_ProcessFiq bb_intr_handl
for r in rev0 rev3 rev101; do python3 -B romflow.py lst/rom_$r.s 16 19; python3 -B romflow.py lst/rom_$r.s 113 119; done
controls/run-romflow.sh lst
for f in lst/*.s; do grep -nE 'R_RISCV_\S+\s+g_ic(_ptr)?([+-]0x[0-9a-f]+)?$' $f; done   # direct g_ic references, all archives
riscv32-esp-elf-objdump -dr --no-show-raw-insn \
  --disassemble=ieee80211_max_bandwidth_negotiation_process libnet80211.a   # not tracked
```
