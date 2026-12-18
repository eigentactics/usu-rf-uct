<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 15: `pm_coex_separate_connectionless_window` 0x13a and the ppTask-only `slice_end` writers

Reviewer: independent subagent, 2026-12-18. Archive `libpp.a` sha256 `cc2a0cf5…6b8c4b16333`
(checked against `analysis/c3-radio-archives.sha256`; all 17 pins OK). Member `pm.o`.
Section `.text.pm_coex_separate_connectionless_window` (S). `g_pm` = `.LANCHOR0` (pm.o symtab: section 327 `.bss.g_pm`).

I worked independently first. I fixed my verdicts in `reviewer/verdicts-before-proofs.txt`
before I opened `proofs/`. The tools are my own: `stores.py`, `cg.py`, `roots.py`, `path.py`,
`romscan.py`, `romstore.py`, `emu.py` and `fuzz.py`. I used review-13's `romflow-wdevf` output
only to cross-check ROM `pp_wdev_funcs` slot reads. Its tool found one read that my linear
ROM scan missed (rev101 slot 764), which is noted below.

## Verdicts

| Item | Verdict |
|---|---|
| Claim 1: 0x13a fall-through never happens | **Agree (strong)** |
| Claim 2: every write to `slice_end` (+112..119) runs in `ppTask` | **Agree** |
| Implicit lemma: S itself runs only in `ppTask` | Agree, with a stated residual |

## 1. Predecessors of `.L396` and `s6:s5`

`.L396` (0x134) has exactly two predecessors:

- the fall-through from 0x132;
- `j 134` at 0x2ba.

No branch targets 0x134, 0x136 or 0x13a. There is no jump table. The other indirect jumps are
the OS-adapter calls (`jalr a5`/`s8`) and the tail `jr t1` to `pm_wake_done`.

The OS-adapter slots come from parsing `wifi_osi_funcs_t` for C3. They check against known
positives: slot 264 is `esp_timer_get_time`, and slots 228/240 are disarm/arm, matching how the
calls pass their arguments.

| Slot | Function |
|---|---|
| 400 | `coex_status_get` |
| 228 | `timer_disarm` |
| 240 | `timer_arm_us` |
| 264 | `esp_timer_get_time` |
| 408 | `coex_wifi_request` |
| 440 | `coex_schm_interval_get` |

### Path (i): 0x10c–0x132

`s6:s5` = RELOAD(`slice_end` at 0x10c/0x110) − now. The guard at 0x100–0x108 compares now
against the SNAPSHOT `s3:s1` loaded at 0xae/0xb2.

- The 64-bit compare is unsigned and exact. So is the subtraction: the borrow is
  `sltu a4,a4,s0new`, which is correct.
- So if reload equals snapshot, the result is ≥ 1 for every value. This includes `slice_end` near
  2^64 and differences of 2^32 or more, because the test is the `or` of both words.
- now (`s0:s7`) is callee-saved and is not rewritten between 0x56 and 0x116.

**The real obligation is reload == snapshot.** The brief's summary of the claim leaves this out,
but `PROOF-0x13a.md` states it and argues it. Between the two loads, S calls:

- disarm(`g_pm`+316);
- `pm_coex_schm_overall_period_get` (slots 444/468);
- slot 440;
- arm(`g_pm`+316).

None of these stores to +112..119 or calls a writer. Two of the getters take `coex_schm_lock`
and can block. That is harmless, because every writer runs in `ppTask` (section 3).

### Path (ii): from 0x2ba

`s6:s5` = Y + W − X (mod 2^64) = W − d.

- W is the window time loaded at 0xa6/0xaa. It is nonzero because of 0xba, and nothing writes it
  on 0xc0 → `.L351` → `.L354` → `.L372`.
- X ≥ Y ≥ 0, both clamped; d = X − Y < 2^63.
- 2d is computed as a 64-bit shift without overflow, and 2d < W is checked as a 64-bit compare.
- So W − d > W/2 ≥ … ≥ 1. The `mv s6,a2` at `.L357` reaches `.L397`, not `.L396`.

Path (ii) does not need W < 2^32.

## 2. Controls (`reviewer/emu.py`, listing interpreter of the retail body)

`emu.py` resolves relocations symbolically, uses Python hooks for the OS-adapter slots, and
checks that the callee-saved canaries are restored.

| Scenario | State | Result at 0x13a |
|---|---|---|
| P1 | path (i), `slice_end` = now + 1 | taken |
| P2 | path (i), `slice_end` = 2^64 − 1 | taken |
| P3 | path (i), `slice_end` = now + 2^32 | taken |
| P4 | path (ii), W = 1, d = 0 | taken |
| P5 | path (ii), W = 2^32 − 1, d = 2^31 − 1 | taken |
| P6 | path (ii), W = 3, d = 1 | taken |
| **C1 (control)** | path (i), and the `timer_arm_us` hook (inside the 0xae..0x10c window) stores `slice_end` := now | **falls through to `.L349`** |
| C2 | same, but stores now + 2^32 (low word zero) | taken |

C1 shows how the fall-through could be reached: only through a write that races the window.
C2 shows that the `or` covers the high word.

**Fuzzing (`fuzz.py`).** 40,000 random and edge states, with no injected writes:

- 5,549 runs reached 0x13a: 4,389 through path (i) and 1,160 through path (ii);
- 0 fell through.

**Mutation (`sep-mut.dis`).** Changing 0x108 from `bgeu` to `bltu` gives 569 fall-throughs in
8,000 runs (the now == `slice_end` cases). So the harness catches a realistic wrong comparison.

## 3. Claim 2: stores to `g_pm`+112..119

### Census

`stores.py` is a relocation-aware may-dataflow. It tracks stack slots, widens loop values,
treats tail calls as calls, and takes an `--entry` option for callees that receive a `g_pm`
argument. Known positive: it finds S's own stores at +416/+424.

It covered every object in any archive that references `g_pm`:

- `pm.o`, `pm_coex.o`, `pm_beacon_offset.o`, `hal_tsf.o`, `if_hwctrl.o`, `wdev.o`;
- no other archive references `g_pm`.

**Hits:**

- `pm_coex_schm_process` 0xb2/0xb6;
- `pm_coex_recalculate_wifi_time_slice` 0x118/0x11a;
- `pm_coex_customized_wifi_time_slice` 0x2a/0x2c;
- bulk store: `pm_attach` `memset(g_pm, 0, 584)`.

No store through an unknown offset. The other escapes are harmless:

- `pm_start` `memcpy` to +3, 6 bytes;
- ETSTimer arguments at offsets ≥ 180;
- callees that receive `a0` = `g_pm`, including `ptr_beacon_offset_funcs` targets: rerun with
  `--entry`, no hits;
- the `memset` callee in `pm_beacon_offset_reset` does not receive `g_pm`.

**ROM.** `wdev_data_init` stores `&g_pm` into `g_pm_ptr`. `romstore.py` covered every
`g_pm_ptr` user in rev0, rev3 and rev101. It found many stores at other offsets, which serves as
the known positive. None is at 112..119. One "derived" hit in rev101 `pm_parse_beacon` is a
linear-scan artifact; the register was not `g_pm`.

### Execution contexts

- **`customized` and `recalc`.**
  - Their only caller is `scan_op_end`: 0x294 directly, and 0x310 through `update_state`.
  - The writer region 0x192..0x31a is entered only by 0x13c `beqz s5` (status 0). `s5` = `a1` is
    set once, at 0x3c.
  - `scan_op_end` is reachable only as the op-end callback at `g_chm`+24.
    - `chm_start_op` stores that slot.
    - `chm_end_op` 0x1c is the only reader in the libs.
    - In ROM, `g_chm` (exported at 0x3fcdf864) is read only by `chm_is_at_home_channel` +80/+82.
      This matches the author.
  - `chm_end_op(0)` comes only from `chm_end_op_timeout_process`, which passes 0 on both of its
    paths.
  - That is called only by `ieee80211_chm_dwell`, the `g_timer_info` entry with id 8. I checked
    the id from the `.data` bytes.
  - The table is dispatched by `ieee80211_timer_do_process`, which is registered with
    `ic_register_timer_cb` and runs in `ppTask`. The `esp_timer` stub `chm_end_op_timeout` only
    posts: `ieee80211_timer_process` → `pp_post`.
  - `chm_cancel_op` passes a constant 4.
- **`pm_coex_schm_process`.**
  - Its only caller is `wifi_on_coex_schm_phase_process`.
  - That is referenced only by `esp_wifi_internal_on_coex_schm_phase`, which goes through
    `esp_wifi_ipc_internal` → `ieee80211_ioctl`.
  - `ieee80211_ioctl` either posts with `pp_post`, or runs inline only when
    `current_task_is_wifi_task`. Either way the code runs in `ppTask`.
- **`pm_attach` `memset`.**
  - The chain is `ic_init` ← `wifi_lmac_init` ← `wifi_init_process`.
  - `esp_wifi_init_internal` takes the address of `wifi_init_process` and calls
    `ieee80211_ioctl`, so this also runs in `ppTask`.
  - In any case it writes 0, and a reloaded 0 gives `s6:s5` = −now ≠ 0.
- **Interrupts.** None of the writers is reachable from an ISR.

## 4. S runs only in `ppTask` (needed for path (i), also asserted by the author)

S has three callers:

- `pm_coex_schm_process` (IPC);
- `pm_connectionless_wake_window_timeout_process` (`g_pp_timer_info` table, dispatched in `ppTask`);
- `pm_update_by_connectionless_status`.

The roots above `pm_update_by_connectionless_status` are all `ppTask` entry points:

- `ioctl` and IPC `_process` handlers (29 of them);
- the `g_timer_info` and `g_pp_timer_info` tables and `s_ioctl_table`;
- the rx function tables;
- the `pp_wdev_funcs` slots.

In the retail ELF, `ppTask` and `pm_on_tbtt` are the ROM versions (A symbols in
`local/cumulative-check/retail/c3_diagnostic.elf`). ROM `ppTask` reads slot 560 (`pm_on_tbtt`),
and `pm_on_tbtt` reads slot 632 (`pm_tbtt_process`). The only read of slot 764 is in rev101 ROM
`pm_tbtt_process`, which the RAM copy shadows. I found that read only by cross-checking
review-13's `romflow`; my own linear scan missed it.

There are 66 `timer_setfn` callbacks across the libs. None has a direct-call path to S or a
writer. The libpp ones only call `pp_timer_process`, which posts.

The `esp_timer` path the author names is `cnx_obss_scan_timeout` → `cnx_obss_scan` →
`scan_start` → `chm_acquire_lock` → `chm_cancel_op`. It runs callbacks with status 4 only. None
of the possible callbacks reaches S or a writer by direct calls:

- op-end callbacks: `scan_op_end`, `roc_op_end`, `offchan_txop_end`, `cnx_probe_rc`;
- lock callbacks: `scan_done`, `cnx_connect_op` (which returns immediately when the status is
  not 0), `roc_sess_handler`, `offchan_action_tx_sess_handler`;
- `scan_done`'s scan callbacks: `cnx_start_handoff_cb`, `cnx_obss_scan_done_cb`,
  `scan_done_restore_mac_wrapper`.

Two ESP-IDF C callers reach S by direct call rather than through `ioctl`:
`esp_wifi_auth_done_internal` and `esp_wifi_deauthenticate_internal`. I traced their callers to
`ppTask` contexts:

- `wpa_neg_complete` is called only from `wpa.c:914`, during EAPOL-Key processing. That runs on
  rx, and `wpa2_ent_rx_eapol` calls `wpa_sm_rx_eapol` inline.
- The EAP task (`wpa2T`) never deauthenticates.
- eloop timers run through `esp_wifi_ipc_internal`.
- `eapol_txcb` is a tx-done callback.

`coexist_debug.c` only compares addresses.

**Residual.** I did not close every indirect call inside the `esp_timer` closures, and I did not
enumerate every `wpa_sm_pmksa_free_cb` trigger. Neither affects Claim 2. They would matter only if
S could run outside `ppTask` and a `ppTask` writer could also store exactly the "now" that S had
read.

## 5. Comparison with `proofs/` (read after the verdicts)

**`PROOF-0x13a.md` agrees with my result on every step.** In particular:

- it handles the snapshot/reload obligation explicitly;
- it states that S runs only in `ppTask`;
- it shows the `coex_schm_lock` blocking is harmless;
- its path (ii) arithmetic matches mine;
- I checked its ROM `g_chm` (+80/+82 only) and `chm_end_op` constants independently.

Minor differences:

- **The status ≠ 0 tail.** The author says status ≠ 0 "returns into `scan_done`". It actually
  tail-calls `scan_done(0, 1)`. This does not change the result.
- **The `pm_attach` `memset`.** `PROOF-timeinv.md` lists it separately, but Claim 2 does not
  mention it. It runs in `ppTask` (posted `wifi_init_process`), and it could not produce a zero
  anyway.

**`PROOF-timeinv.md` invariant (S), "`slice_end` < now + 2^32", is contradicted by the review-13
background.** A peer beacon interval of 65535 can make `recalculate` wrap `slice_end`. The 0x13a
proof does not depend on (S), and neither does my approval. Any site that relies on (S) — 0x190
and the related 0x18c reasoning in `PROOF-timeinv.md` — should stay out of this approval.

## Files

- `reviewer/verdicts-before-proofs.txt`
- `reviewer/sep.dis`
- `reviewer/stores.py`, `reviewer/flow112.txt`
- `reviewer/cg.py`, `reviewer/roots.py`, `reviewer/roots1.txt`, `reviewer/path.py`
- `reviewer/setfn.py`, `reviewer/setfn.txt`, `reviewer/cbs.txt`
- `reviewer/romscan.py`, `reviewer/romstore.py`, `reviewer/romgpm_rev*.txt`
- `reviewer/emu.py`, `reviewer/fuzz.py`, `reviewer/fuzz-mut.py`, `reviewer/sep-mut.dis`
- `reviewer/scan_op_end.dis`, `reviewer/chm_*.dis`, `reviewer/scan_start.dis`
