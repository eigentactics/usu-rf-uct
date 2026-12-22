<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# mt_get_key_idx.constprop.0 0x3a -> 0x3e: an in-domain state with all 25 key indices masked

Status: **superseded** by `CONSTRUCTION-mt_get_key_idx-0x3a-v2.md` (mask-bit leak; approved by review 70's
re-review, 2026-12-22), which restores the six witnessing cases (labels removed). Earlier: **rejected** by review 70 (CHANGES, `../REVIEW-70.md` item 4): as written the schedule reaches at most
23 adds with the default encrypt limit 7, not the 26 needed. The six witnessing cases (1, 5, 9, 15, 16, 17)
are now labelled beyond domain (`label_key_idx.py`, `oracle/rv32/domain_overrides.json`) and the body is
partial. Review 70 names three candidate constructions for a future review (a hand-written
`espnow_max_encrypt_num` >= 9, nested aborted adders, and a mask-bit leak through `esp_now_del_peer`
preempting `ieee80211_mt_key_set_mask`). The text below is the original, kept for the record. Author: a1222-espnow (Claude). Audit A-1222 WRONG #4 asked for
either an invariant proof (the arm is infeasible) or an in-domain construction. The invariant does
**not** hold in the domain; this file gives the construction, so the witnessing cases stay counted.

## The arm

`mt_get_key_idx.constprop.0` scans key indices 24..0 and returns the first index free on both
interfaces: for each index k it calls `ieee80211_mt_key_is_mask(0, k)` and, if that is 0,
`ieee80211_mt_key_is_mask(1, k)`; any 1 continues the loop (0x1a/0x28 -> 0x38). The arm
0x3a -> 0x3e (loop exhausted) needs every k in 0..24 masked on interface 0 or 1. The witnessing
cases (1, 5, 9: every `is_mask` call answers 1; 15..17: per-call patterns) model mask words with
those bits set.

`ieee80211_mt_key_is_mask(i, k)` reads bit k of the word at `g_ic + 456 + 4*i`;
`ieee80211_mt_key_set_mask(i, k)` ORs it in (libnet80211 `ieee80211_supplicant.o`). The only call of
`set_mask` is `mt_set_lmk` +0x50, with i = the peer's interface byte (+9) and k = the index
`mt_get_key_idx` just returned; `mt_set_lmk` (with a2 = 0) is called from `mt_add_peer` +0x2b6 for
every encrypted peer it adds, and from `mt_mod_peer`.

## Why the sequential bound fails

Without concurrency the mask has at most one bit per encrypted peer, and `mt_add_peer` refuses a
21st peer (`g_mt+36` peer count > 19, 0x5c..0x64) and an encrypted peer at the menuconfig limit
(`g_mt+40` encrypted count vs `g_wifi_menuconfig+80`, CONFIG_ESP_WIFI_ESPNOW_MAX_ENCRYPT_NUM,
0x1da..0x1e4). Both bounds are below 25.

Both counters are updated by plain read-modify-write after the node is linked:

```
0x3d2 lw   a5, 36(s2)   ; peer count
0x3d8 addi a5, a5, 1
0x3da sw   a5, 36(s2)
0x3de lw   a5, 20(s0)   ; key state present (encrypted)?
0x3e0 beqz a5, return
0x3e4 lw   a5, 40(s2)   ; encrypted count
0x3e8 addi a5, a5, 1
0x3ea sw   a5, 40(s2)
```

They are protected only by `g_espnow_lock`, taken by the public wrapper through the adapter's
`_mutex_lock` (+84) with portMAX_DELAY and its result ignored (esp_now_add_peer +0x7e..0x80).

## Construction (in domain by the 2026-12-18 rulings)

Ruling (COORDINATOR-NOTES, 2026-12-18): `xTaskAbortDelay()` is enabled (INCLUDE_xTaskAbortDelay 1)
and an application may apply it to any task, so a portMAX_DELAY take can return failure in domain;
concurrent esp_now_* writers are in domain (the mt_add_peer HANG_TARGETS cases model their list
states). Application tasks at any priority are in domain.

Default sdkconfig (encrypt limit 7), after esp_now_init, one application task L at priority p and
helper tasks H (priority p+1) and A (priority p+2):

1. L calls `esp_now_add_peer` for an encrypted STA peer (ifidx 0) and holds `g_espnow_lock`. It runs
   up to 0x3e4 (its node linked, its key index set in the interface-0 mask at mt_set_lmk, encrypted
   count e loaded into a5) and is preempted there (any interrupt, e.g. the tick that readies A).
2. H calls `esp_now_add_peer` for another encrypted STA peer and blocks on the lock (L inherits
   p+1). A calls `xTaskAbortDelay(H)`: H's take returns failure, H proceeds without the lock (the
   wrapper ignores the result), runs at p+1 above L, and completes a whole add: the checks see
   peer count c+1 ≤ 19 and encrypted count e < 7, `mt_get_key_idx` returns an index not yet masked,
   `mt_set_lmk` masks it, the node is linked at the tail, and both counters are stored (e+1). H's
   unlock of a mutex it does not hold fails without effect (the adapter's `_mutex_unlock`,
   `esp32c3/esp_adapter.c:201`, is `xSemaphoreGiveRecursive`, which returns pdFAIL for a non-holder). Repeat with further H calls while the encrypted count stays below 7.
3. L resumes and stores e+1 at 0x3ea: every H's encrypted-count increment is lost.

One round adds 1 + (7 - e) encrypted peers and raises the encrypted count by one. The same
interleaving at 0x3d2..0x3da (preempting L between the peer-count load and store) loses the
peer-count increments of the H adds run there. Alternating rounds keep both counters below their
limits while the list grows by several encrypted peers per round, each with its own key index on
interface 0 (every H add calls `mt_get_key_idx` after all earlier adds' `mt_set_lmk` stores). After
25 encrypted peers indices 0..24 are all set in the interface-0 mask, and the next encrypted
`esp_now_add_peer` (counters still below the limits) calls `mt_get_key_idx`, whose every
`is_mask(0, k)` answers 1: cases 1, 5 and 9 exactly. The same schedule with SoftAP peers (ifidx 1)
fills the interface-1 mask instead (case 15: `is_mask(0, k)` 0, `is_mask(1, k)` 1 for every k), and a
mix of the two gives the other per-call patterns. The arm 0x3a -> 0x3e is then taken and returns
0xffff ("no key index").

No step needs undefined behaviour: no node is freed or reused (no delete runs), the list stays
well-formed (H appends after L's linked node), the interface bytes are 0, and the key buffers are
fresh allocations. The interleavings are data races in the C sense, but they are exactly the
concurrent esp_now_* writer executions the 2026-12-18 ruling admits.

## Result

The 12-19 consistency rule is met: the all-masked answer set is produced by an in-domain state. The
cases stay unlabelled; mt_get_key_idx keeps 3/5 with its two approved class A/B sites (pre-init:
PROOF-pre-init-espnow.md). If the reviewer rejects this construction, the cases that only take the
arm (1, 5, 9, 15, 16, 17) should be labelled and the body lowered to partial (3 of 5 sites one-way
without proof) until an invariant proof exists.
