<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 28: KISS_Find_channel_trans 0x156 (blez taken)

Reviewer: independent Claude subagent, 2026-12-18. Archive `libsmartconfig.a`, sha256
`ed4b637c1cbeb2167132dd7ca960660c8db33fd1ff2cfbbfacfda96617ac9caf`, member `sc_airkiss.o`,
section `.text.KISS_Find_channel_trans`, offset 0x156. Default sdkconfig assumed.

**Verdict: APPROVE (infeasible).** I reached this verdict independently before reading the proof
(`reviewer/verdicts-before-proofs.txt`). The proof's conclusion holds. Its text has one factual
error and two gaps, listed below. None of them changes the result.

## Independent analysis (summary)

- **Object.** `.LANCHOR0` in sc_airkiss.o is section 39, `.bss.pAKGuideGlob`. That pointer
  holds `_wifi_calloc(34, 1)` from `KISS_Init_guide_glob` (osi slot 368 on C3, where the
  ESP32-only clock slots are absent; zero-filled). The count is the int16 at +8, and its
  array runs from +10. `KISS_Find_channel_direct` keeps a second int16 count at +0, with its
  array starting at +2.
- **Writers to +8..+9.** These are calloc, trans 0x146 (the increment), trans 0x212 (reset)
  and End 0xc0 (unconditional reset).
  - Two variable-index stores could alias: trans 0x14e (needs a count of -1 at entry) and
    direct 0x12c (needs its +0 count at 4; that count is reset at 0x19a on every path past
    its own blez). Both are excluded by the same invariant.
  - `sc_channel_timer_cb_local` stores only at +29. `smartconfig_get_status` only reads.
  - Only sc_airkiss.o and sc_sniffer.o mention the symbol. No other C3 blob references it,
    and no data relocation takes its address.
- **Paths.** Every non-taken path from 0x15a reaches 0x20e/0x212. Nothing writes +8/+9
  between 0x146 and the 0x152 reload, and there is no call in that window.
- **Task context.**
  - The promiscuous RX callback `sc_PackCallback` is reached via `ppProcessRxPktHdr`, which
    is called only from `ppTask`.
  - start/stop/restart and the channel timer go through `esp_wifi_ipc_internal` to
    `ieee80211_ioctl`. That runs inline when `current_task_is_wifi_task()` is true and
    calls `pp_post(6, ...)` otherwise.
  - So all writers are serialized on the Wi-Fi task. A queued restart frees the block and
    then allocates a fresh zeroed one.

## Controls

I patched bytes in copies of the extracted members (`reviewer/tools/mutate.py`) and checked
each copy with `reviewer/tools/check.py`. The checker does a relocation-aware taint scan of
stores through `pAKGuideGlob` in every member, plus a path check from the increment to the
reset.

| case | mutation | result |
|---|---|---|
| baseline | none | PASS: expected writers, 0 escaping paths |
| skip-reset-one-path | trans+0x3ba `c.j .L317` changed to `c.j .L312` | FLAG: escape via 0x2b6 (tail memset, no reset) |
| timer-writer | sc_channel_timer_cb_local+0xba `sb a3,29(a4)` changed to `sh a3,8(a4)` | FLAG: unexpected writer at glob+8 |

Reproduce with:

```sh
cd ~/scratch/infeasible-review-28/reviewer
. ~/esp/esp-idf/export.sh
python3 -I tools/check.py ar
for k in skip-reset-one-path timer-writer; do
  python3 -I tools/mutate.py ar mut-$k $k
  python3 -I tools/check.py mut-$k
done
```

## Disagreements with the proof text

1. **Wrong allocation (factual error).** The proof says `_wifi_calloc(1, 216)` and claims
   the 0x14e store is bounded "inside the 216-byte allocation". `KISS_Init_guide_glob` calls
   `_wifi_calloc(34, 1)` (`li a0,34; li a1,1`), so the block is 34 bytes. The 216-byte
   allocation is `pAkTrans`, made in `KISS_Init_Glob_Trans`. The bound still holds,
   because +10..+11 lies inside 34 bytes, but the text should be fixed.
2. **Aliasing not covered (gap).** The proof says "KISS_Find_channel_direct: none" for
   stores at +8. Direct has a variable-index store, `sh s0,0(a5)` with a5 = glob + 2·cnt,
   which hits +8 if direct's +0 count reaches 4. That cannot happen: the same reset-on-every-
   path argument applies to direct, at 0x19a. The proof should still state it.
3. **Log hook not covered (gap).** The proof says the log writer "does not touch
   pAKGuideGlob". The osi `_log_write` path, enabled only when `SnifGlob+24==1`, can run an
   application vprintf hook (`esp_log_set_vprintf`) on the Wi-Fi task. That hook could call
   `esp_smartconfig_stop()`/`start()` inline. Both outcomes are covered:
   - stop leaves the pointer NULL, so 0x20e/0x212 stores to NULL+8 and faults;
   - stop followed by start yields a fresh zeroed block.

   Neither reaches the arm, and the window from 0x146 to 0x152 contains no call.
4. **Minor points.**
   - The proof cites `pp_post(13)` for RX. I verified the RX callback call site via
     `ppProcessRxPktHdr` in `ppTask`, not the signal number.
   - The proof is dated 2026-12-19, while this review is dated 2026-12-18.

## Side observations (memory safety; not reachability of this arm)

These are in scope under allocation failure, are static only, and were not run on hardware.

- **A. NULL write on OOM in `KISS_Find_channel_end`.**
  1. `KISS_Init_Glob_Trans` calls calloc(216, 1). On failure it logs and tail-calls
     `sc_smartconfig_restart(0)`.
  2. On the Wi-Fi task that restart runs inline: stop, then start. Neither allocates
     `pAkTrans`.
  3. Init then returns. End reloads `pAkTrans`, which is NULL, and runs `sb s0,24(s1)` at
     End+0xb8 and then more stores (+4, the memcpy to +5/+11, `sw` at +0).

  The result is a store fault, a DoS on OOM, with no attacker-controlled address.
  `KISS_Find_channel_direct` has the same shape after `KISS_Init_Glob_Diret`: it logs on
  NULL, then `sb zero,24(s0)` at +0x184. I did not disassemble `KISS_Init_Glob_Diret`
  itself; I assume it is symmetric.
- **B. NULL guide block on OOM (not fully traced).** If `KISS_Init_guide_glob`'s calloc fails,
  it calls restart and leaves `pAKGuideGlob` NULL, while `esp_smartconfig_start_local` has
  already enabled promiscuous RX. A later AirKiss frame would make trans load from NULL+30
  at 0x40. Whether this is reachable depends on the restart recursion and
  `get_delay_restart_flag`.

## Files

- `reviewer/verdicts-before-proofs.txt`: verdict written before reading the proof
- `reviewer/tools/check.py`, `reviewer/tools/mutate.py`: checker and mutant generator
- `reviewer/ar/`: the extracted members. `reviewer/net/`: libnet80211/libpp members used
  for the task-context checks.
