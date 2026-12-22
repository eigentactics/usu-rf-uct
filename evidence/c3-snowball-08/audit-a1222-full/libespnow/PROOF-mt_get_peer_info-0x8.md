<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# mt_get_peer_info 0x8: the NULL-address arm is infeasible (one residual premise)

Status: for independent review (re-submitted 2026-12-22 by espnow-res with review 72's census; one ruling requested). Author: a1222-wifi-small (Claude); census sections: espnow-res (Claude). Audit A-1222-full WRONG
(mt_get_peer_info; fork-espnow_mt WRONG 4).

Site (retail libespnow.a `manatick.o`, `.text.mt_get_peer_info`): 0x08 `bnez a0, 0x3e`. The
arm 0x08 -> 0x0a is `mac == NULL`. It runs the class A/B guards 0x12/0x18 and returns NULL.
The only witness is generic case 0 (a0 = 0).

## 1. Callers

Relocation scan of the 17 pinned archives (symbol and `.text.mt_get_peer_info`): exactly two
`R_RISCV_CALL`s, at `esp_now_switch_channel_tx` +0xc6 (libespnow `espnow.o`) and
`offchan_txop_start` +0x7c (libnet80211). No data relocation, so it is not address-taken. No
ROM alias, no ESP-IDF source reference.

## 2. esp_now_switch_channel_tx +0xc6: a0 = config + 17

- 0x0e `mv s2, a0` (the public `config` argument).
- 0x20 `beqz s2, 0x4c` returns ESP_ERR_INVALID_ARG; 0x24 `lhu a5, 24(s2)` dereferences it.
- Every path from 0x24 to 0xbc reaches it without writing s2 (the only write, `lw s2, 332(a5)`
  at 0x8c, lies on the create-failed path that jumps to the return at 0x4c).
- 0xbc `addi s1, s2, 17`; 0xc4 `mv a0, s1`.

By the review-16 rule (pointer tested non-zero and dereferenced, plus a constant 17 < 2048),
a0 != 0.

## 3. offchan_txop_start +0x7c: a0 = ctx + 4

`offchan_txop_start` is itself address-taken: its only references are HI20/LO12 at
`offchan_action_tx_sess_handler` +0x14/+0x1e, which pass it as the start callback to
`chm_start_op` together with ctx = `lw 0(msg)` (+0x30). `chm_start_op` stores callback and
context together at `g_chm`+20/+16 (+0x30/+0x38). `chm_change_channel` loads both (+0x36/+0x3a)
and calls `s4(s5, 0)` at +0x90, after `beqz s4`.

ctx is msg+0, which `offchan_action_tx_req` stores at +0x232 (`sw s2, 0(s1)`): s2 is the
allocation result of +0x10c, tested `bnez` at +0x116 and written through at +0x1ee
(`sb s3, 36(s2)`) and by the memcpy at +0x1d0. msg (s1) is itself an allocation tested at
+0xe6. In `offchan_txop_start`, s0 = a0 is unchanged from +0x20 to +0x78 (`addi a0, s0, 4`).
So a0 = ctx + 4 with ctx a non-NULL, dereferenced pointer (review 16).

## Residual premise (superseded 2026-12-22, espnow-res): census for review 72's conditions

Review 72 approved §1 and §2 and made §3 conditional on (a) the anchor-aware writers of `g_chm`,
(b) the writer set of bytes +16..+19 of the object `g_chm` points to, and (c) the context value at
all five `chm_start_op` call sites, including the message's provenance through the direct call and
the `pm_offchan_ready_or_defer` deferred slot. This section answers them. It uses the reviewer's
**weaker premise**: in `offchan_txop_start`, a0 = ctx + 4 and ctx is never dereferenced before
+0x7c, so a0 == 0 only if ctx == 0xFFFFFFFC. A torn read gives some other value +16 can hold, so it
is enough that **no value +16 can hold when `chm_change_channel` loads it is 0xFFFFFFFC**. No
serialisation lemma is used.

### The object is a global, not a heap allocation

`g_chm` is a ROM data word (`esp32c3.rom.ld`: 0x3fcdf864); no archive defines it. It points to
`gChmCxt`, a 592-byte object in its own section (`wl_chm.o`, `.bss.gChmCxt`, global). The only
reference to `gChmCxt` in the 17 archives is `net80211_data_ptr_init` (HI20/LO12), which stores its
address into `g_chm`. So "+16 of the object" is the global field `gChmCxt`+16, and globflow can
census it directly.

### (a) Writers of `g_chm` and (b) writers of `gChmCxt`+16..+19

[census-gchm.txt](census-gchm.txt): `globflow.py` (order-independent, main 713cab7d) over
libnet80211.a and libespnow.a (the only archives that reference `g_chm` by name or section; checked
by a relocation scan of all 17 listings) with the C3 ROM linker-script names, union of 12 orders
(`order_sweep.py`: writer rows, escape sites and escape offsets identical in every order; limits 0).

- **`g_chm`+0..3:** one writer, `net80211_data_ptr_init` +0x3a (stores &gChmCxt). One escape:
  `wifi_log` 0x98 ESC_STK (the va_list handed to the log hook; class V, 2026-12-21 console-text
  ruling, as in review 68).
- **ROM:** `ptapply/romflow.py` (review 68's tracker; this lane adds an optional fourth argument, the
  pointer-cell address, default unchanged; its controls still pass) with cell 0x3fcdf864 over rev0, rev3
  and rev101: in each revision only `chm_is_at_home_channel` derives the object. It has no store, no
  retention and no call with the object, over the whole object (0..591) as well as +16..19. No ROM
  instruction addresses the cell with a store (the only offset -1948 forms are loads).
- **`gChmCxt`+16..19:** exactly
  - STORE `chm_start_op` +0x38 (its a5 argument);
  - BULK `chm_end_op` +0x26 and `chm_change_channel` +0xa0: memset of +4..+27 to 0;
  - and the zero of `.bss` at start-up.

  The census's escape rows for this range (20 sites, 5 groups) are classed below. None can write
  +16..19.

| Escape group (census-gchm.txt) | Object offset passed | Class |
|---|---|---|
| ESC_EXT `ic_set_current_channel` (`chm_set_current_channel` +0x64) | +4, +80 | **R (read-only).** It tail-calls `wDev_SetCurChannel`, which reads bytes 0 and 1 of a0 and stores them into its own libpp global. Neither is ROM-bound (no C3 ROM-script name). |
| ESC_EXT `pm_wake_up` (`offchan_action_tx_req` +0x25c, `offchan_roc_req` +0x1e6) | +82 | **NL (dead).** `livein.py`: a0 is not live-in at `pm_wake_up` (live-in set empty). |
| ESC_EXT `ic_mac_deinit` (`wifi_hw_stop` +0xc4) | +56 | **NL.** `livein.py`: a0 is not live-in. |
| ESC_IND "a0 via" (12 sites) | +36, +56 | **T (timer).** Each call goes through a `g_osi_funcs_p` slot at +224, +228, +232 or +236: `_timer_arm`, `_timer_disarm`, `_timer_done`, `_timer_setfn` (`proofs2/osi_arity.txt`). a0 is the embedded ETSTimer at +36 or +56. The adapter writes only that 20-byte timer (+36..+55, +56..+75; ESP-IDF `ets_timer_legacy.c`, the basis of ptsto's `--osi-timer-extent`). `_timer_setfn`'s argument (a2) is the constant 0 or 1 at both `chm_init` sites, never the object. |
| ESC_IND "jr a5" `chm_change_channel` +0x14e, `chm_deinit` +0x3a | +56 | **T.** These are tail calls through the same timer slots (+224 `_timer_arm`, +232 `_timer_done`). |
| ESC_IND "jr a5" `chm_cancel_op` +0x5e | +0 in a4 | **NL.** The tail call goes through the cancel callback at `gChmCxt`+28, with a0 = word +32 and a1 = 4. The census writers of +28 are `chm_acquire_lock` +0x42 (its a1) and `chm_release_lock` +0xc (0). The four `chm_acquire_lock` callers pass `roc_op_end`, `offchan_txop_end`, `scan_done` and `cnx_connect_op`. `livein.py`: a4 is dead in all four. A 0 slot is skipped by the guard before the jump. |

`livein.py` (proofs2) ran over the 15 flash listings with the ROM-bound names analysed on their
rev0/rev3/rev101 bodies: `pm_wake_up:a0`, `ic_mac_deinit:a0`, `roc_op_end:a4`, `offchan_txop_end:a4`,
`scan_done:a4` and `cnx_connect_op:a4` are dead. `wDev_SetCurChannel:a0` is live, hence class R.

So the values +16 can hold are 0 and the a5 arguments of `chm_start_op`.

### (c) a5 at the five `chm_start_op` call sites

Relocation scan of all 17 archives: the five R_RISCV_CALLs below are the only references. There is
no data relocation, and the name is in no C3 ROM script.
`chm_change_channel`'s only caller is `chm_start_op` +0x3c; it reads +16 into s5 and +20 into s4.

| Call site | a5 (ctx) | Not 0xFFFFFFFC because |
|---|---|---|
| `scan_next_channel` +0x25e | s0, formed from an HI20/LO12 pair of a libnet80211 `.bss` anchor | a static DRAM address |
| `cnx_probe_rc` +0x4a | s0 = the entry a0, dereferenced at +0x2a (byte +171) on the path to the call | review 16: a dereferenced pointer lies in a C3 memory region |
| `cnx_connect_to_bss` +0x22a | s0 = the entry a0, tested non-zero at +0xea and dereferenced (byte +171) at +0x210 on the path | review 16 |
| `offchan_action_tx_sess_handler` +0x3c | word 0 of its a0 (the message) | see "Deferred slot" below |
| `roc_sess_handler` +0x46 | word +8 of its a0, the remain-on-channel message | **open: see below** |

**Deferred slot (offchan).** `offchan_action_tx_sess_handler` is entered from
`offchan_action_tx_req` +0x28e directly (a0 = the message s1) or from
`pm_offchan_execute_ready_cb`. That function tail-calls the word at `g_offchan_ready_cb` with a0 =
`g_offchan_ready_ctx`, after reloading both and clearing them. These are two `pm.o` locals
(`.bss.g_offchan_ready_cb` / `.bss.g_offchan_ready_ctx`, reached as `.LANCHOR8` / `.LANCHOR10`).
Their only references, by an anchor-aware relocation scan of all 17 archives and the three ROMs, are
these:
- **Writers:** `pm_offchan_ready_or_defer` stores (a0, a1) with no call between; `pm_start` and
  `pm_offchan_execute_ready_cb` store zeros.
- **Readers:** `pm_offchan_execute_ready_cb`, and `pm_offchan_is_waiting`, which reads only the
  callback word.

`pm_offchan_ready_or_defer` has three callers. Their a1 values (the ctx) are:
- `offchan_action_tx_req` +0x276: the message s1, an allocation tested non-zero at +0xe6;
- `offchan_roc_req` +0x204: its message s1, an allocation tested non-zero at +0x112;
- `scan_pm_offchan` +0x26: 0.

A torn pair can therefore give the offchan handler only one of these:
- **0.** The handler's first use, the word-0 load at +0x30, is from address 0. By [P-abort-PMP]
  (approved, review 70) the execution ends there, before `chm_start_op`.
- **An offchan message.** Word 0 is the allocation stored at `offchan_action_tx_req` +0x232
  (tested non-zero, written through), so it is a heap pointer (review 16). If the message has already
  been freed, that is named window W-HEAP.
- **A remain-on-channel message.** Its byte 0 is the request's channel, which `wifi_check_chan_param`
  → `ieee80211_regdomain_check_channel` accepted before the store. So the low byte of word 0 is a
  2.4 GHz channel number, not 0xFC. Bytes 1..3 are not written (uninitialised heap), which does not
  matter because the low byte already differs. A freed message is W-HEAP.

In every case ctx ≠ 0xFFFFFFFC.

**Open: `roc_sess_handler`'s ctx.** `offchan_roc_req` builds the message from its request s0:
word +8 = request word +20, and word +4 = request word +16. In the public `wifi_roc_req_t`
(`esp_wifi_types_generic.h`), +16 is `wait_time_ms` and +20 is `rx_cb`. So the ctx this site stores
is the application's ROC receive-callback pointer, reached through `esp_wifi_remain_on_channel`
(`wifi_roc_process` → `offchan_roc_req`; the FTM initiator callers pass their own structures).
Nothing in retail bounds it. A torn pair (offchan's +20 with roc's +16) would pass it to
`mt_get_peer_info` as rx_cb + 4. That is 0 only if the app's `rx_cb` is 0xFFFFFFFC, which is not a
C3 code address and not NULL.

- **Needs a ruling:** does the review-76 contract ruling extend to a function-pointer field of a
  public request struct? That is, must `rx_cb` be NULL or the address of a function, which would put
  0xFFFFFFFC out of domain?
- **Otherwise** the site needs the reviewer's alternative: a task-context lemma that `chm_start_op`
  and `chm_change_channel` never interleave. The pt context table `proofs2/pt/npN.ctx.json` gives
  `chm_start_op` the contexts {esp_timer, ext, ppTask}, so that lemma is not available from current
  tooling.

## Claim (updated)

- With the ruling, every value `gChmCxt`+16 can hold at `chm_change_channel` +0x3a is 0, a C3
  pointer, a value with a channel-number low byte, or an `rx_cb` function pointer. None is
  0xFFFFFFFC.
- So `mt_get_peer_info` is entered only with a0 ≠ 0, and the arm 0x08 → 0x0a is never taken in
  domain, except in the named windows W-HEAP and [P-abort-PMP].
- 0x08 then goes to `tools/infeasible_sites.json` after independent review. The class A/B sites
  0x12/0x18 lie only on that arm and become unreached. Case 0 is labelled.
- Without the ruling, 0x08 stays debt.
