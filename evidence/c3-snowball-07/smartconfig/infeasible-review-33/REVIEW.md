<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 33: libsmartconfig.a infeasibility claims (A, B, C)

Reviewer: independent subagent, 2026-12-19. Archive
`~/esp/esp-idf/components/esp_wifi/lib/esp32c3/libsmartconfig.a`, sha256
`ed4b637c1cbeb2167132dd7ca960660c8db33fd1ff2cfbbfacfda96617ac9caf` (ESP-IDF v6.1.1).
I extracted the members myself (`reviewer/ex/`, plus `reviewer/net/`, `reviewer/netall/` and `reviewer/pp/`
for libnet80211 and libpp) and disassembled them with `objdump -dr --no-show-raw-insn`, either per
function or for the whole member. I wrote my verdicts in `reviewer/verdicts-before-proofs.txt` before
I opened `proofs/`.

| Site | Verdict | Notes |
|---|---|---|
| A `sc_try_to_sync_pos`+0x10c `blt 8,ra` never taken | **APPROVED** | Same argument as the author's. |
| B `sc_try_to_sync_pos`+0x14c `beq a2,t4` never taken | **APPROVED** | The conclusion holds. The author's "s2+9 cannot overflow" is false for arbitrary arguments, but harmless (see below). |
| C `sc_recv_callback_broadcast`+0x69a taken arm never reached | **APPROVED, conditional** | Valid only if the NULL-base case stays outside the proof basis, as the brief directs. The author's stop+start bullet overstates what a hook restart guarantees, and names the wrong osi slot. |

## A: 0x10c

- `ra` is defined between the `sc_get_data_len` call (0x1a) and the `memset` call (0x1e0) only at 0x62
  `li ra,0` and at 0xba `mv ra,a2`. 0xba runs only when a2 > ra (0xae).
- a2 is reset at 0x8a. It is incremented on the exclusive paths 0xa0 (s4≠0) and 0xd8 (s4=0), at most
  once per iteration of .L72.
- .L72 runs for t5 = 1..8. It exits at t5 == s7 == 9 (0x56, 0xaa), or earlier via 0xd0.
- So 0 ≤ a2 ≤ 8 and 0 ≤ ra ≤ 8. No signedness or overflow issue arises.
- 0x10a is reached only along 0x198/0x202 → 0x19e → 0x1a0 → 0xfa → 0xfc, and ra is unchanged on the way.

## B: 0x14c

- .L77 (0x124) is the only setup. The back edge 0x196 goes to 0x148, and the loop exits only to .L84,
  which returns.
- s3₀ ∈ {8 (0x42), t5−1 (0xb2), 8 (0x1b8)}.
  - At 0xb2, t5 ∈ [1,8] via 0xd0, or t5 = 9 via the fall-through at 0xaa. So s3₀ ∈ [0,8].
- The loop body runs only when a2 ≤ s3₀+s2 (0x148) and a2 < a0 (0x150). a0 is `sc_get_data_len`'s
  result, at most 311. So a2+1 never wraps, and a2 == s2+9 would first fail 0x148.
- **Disagreement (minor):** the author says that s2 is −1, a non-negative position, or a group start,
  "so s2+9 cannot overflow".
  - The proof also claims "no input restriction is assumed, the arguments … are arbitrary". Under
    that claim, arg a4 = INT_MAX or INT_MIN+1 gives s2 = a4−8 ≥ 0 near INT_MAX (the second by
    wrapping). Then s2+9 and s3₀+s2 do overflow.
  - The conclusion still holds:
    - if s3' wraps negative, 0x148 exits at once;
    - otherwise t4 is negative while a2 stays positive and unwrapped, and 0x150 exits.
  - With the real callers it never comes up. The two calls are in `sc_recv_callback_broadcast`
    (0x2f4 with a4 = −1, and 0x5c2 with a4 = `sc_get_group_index`, a u8). So s2 ≤ 247.
  - The author should either restrict the domain to the real callers or replace the overflow
    sentence with the wrap argument.

## C: 0x69a

1. **The slot tested is X.**
   - 0x688 compares `lbu 20(s3)` with s0 = zext(s5) (0x48e). s5 is the pass index, 0 then 1.
   - s3 is written only at 0x4, and on the sync-frame path (0x9c, 0x16e), which exits through
     .L136 and never reaches the region.
   - Every access through s3 in the function is a load. s3 is never passed to a callee.
   - The frame is `sc_recv_callback`'s local at sp+8.
   - frame[20] is `(FC.flags & 3) == 1` (`sc_ieee80211_data_extract` 0x1a8..0x1b6), so X ∈ {0,1}.
     This also rules out an out-of-bounds `20·X` slot for peer frames.
2. **Dominance.**
   - .L152 (0x3ca) has the single predecessor 0x344. All branch targets in 0x3ca..0x6a4 are inside
     the region.
   - The 0x6a4 back edge returns to 0x332 with the flag now 1, so it takes 0x346 → 0x3a0 and leaves.
   - The flag of X is 0 at 0x340 on every path to 0x696.
3. **Stores.** These are offsets from base B. The pass p ∈ {0,1}. s11 = s9+byte2 ∈ [1,263], and 0x464
   also requires s11−1 ≤ 310.

   | Site | Offset |
   |---|---|
   | 0x3f4 | 20X+7 |
   | 0x3fa | 20X+10..11 |
   | 0x478 | 20X+3 |
   | 0x4d4 | 20p+6 |
   | 0x6c2 | 20p+7 |
   | 0x4be / 0x656 / 0x67e | 1248p+4·s11+42 |
   | `sc_pkg_save` (`sh a4,0(a0)`) | 1248p+4·s11+40..41 |
   | `sc_try_to_replace_same_pos` 0x68 (`sh s2,8(a3)`, a3 = B+4·(312p+s11+8)) | 1248p+4·s11+40..41 |

   - `sc_pkg_cmp` and `sc_get_data_score` make no stores. `sc_get_data_len` → `sc_get_encode_len`
     makes no stores either.
   - The largest offset is 2342, which is below the 2824-byte allocation (0xb08).
   - Nothing writes byte 8 or byte 28. This matches the author's §3 table exactly.
4. **The indirect calls.**
   - I computed the osi table offsets with `offsetof` against the v6.1.1 header, using
     `CONFIG_IDF_TARGET_ESP32C3`.
     - +340 is `_log_timestamp`, which is `esp_log_timestamp` and runs no hook.
     - +332 is `_log_write`, which is `esp_log_write_wrapper` → `esp_log_writev` → the app's vprintf
       hook. The calls are guarded by `SnifGlob+24 == 1`.
   - The hook runs on ppTask. `esp_smartconfig_stop` → `internal_stop` → `esp_wifi_ipc_internal`
     (a1=1) → `ieee80211_ioctl`.
     - `current_task_is_wifi_task` (s_wifi_task_hdl = `ic_get_pp_hdl()`) holds, so it calls
       `ieee80211_ioctl_process` inline.
     - That reaches `esp_smartconfig_stop_local` → `TOUCH_v2_free_glob`, which frees B and stores 0.
   - `esp_smartconfig_start_local` → `TOUCH_v2_init_glob` allocates through **osi+368 =
     `_wifi_calloc`** (`calloc`). The author says `_calloc_internal`; that is osi+352. Both zero the
     memory, so the verdict is unaffected.
   - The region reloads B at 0x46e, 0x488 and, per pass, at 0x4aa. No B-derived register survives the
     hook.
   - **Gap in the author's §4:** "stop+start → zeroed buffer" is not the only outcome of a hook
     restart. In each of the cases below, g_config_data stays NULL, which is exactly the stop-only
     case:
     - `start_local` calls `TOUCH_v2_init_glob` only on the ESPTOUCH_V2 branch (0x248). A hook that
       calls `set_type` first, or a start that fails early, never reaches it. The early failures
       are a wrong mode, an `esp_wifi_disconnect` error, or an `esp_wifi_set_promiscuous` error.
     - The calloc of 0xb08 can fail. Allocation failure is in the domain.
     - With a non-faulting NULL model, my emulator reaches the taken arm: 818 of 60,000 trials in
       stop-only mode.
     - On hardware this is a NULL load or store, which is "fault first".
     - The brief says that stop-only is not a proof basis either way. **C is approved only under
       that ruling.** If the coordinator later decides that "fault first is not a basis" applies to
       the NULL case, C must be rejected.
     - Either way, the author's text should say that only a *successful* v2 restart yields a zeroed
       buffer.
5. **Concurrency.**
   - The RX chain runs on ppTask:
     1. `ppTask` → `ppProcessRxPktHdr` → `pTxRx[944]`, registered by `ppRegisterPromisRxCallback`
        via `ic_register_promis_rx_cb` ← `esp_wifi_set_promiscuous_rx_cb(sc_PackCallback)` in
        `sc_wifi_scan_done`;
     2. → `sc_pack_handle` → `sc_sniffer_cb` → `sc_recv_callback` → here.
   - An app-task stop or start is posted with `pp_post(6)` and the caller waits on a semaphore. The
     request runs on ppTask after this callback returns.
   - The timer callbacks (`sc_channel_timer_cb`, `restart_delay_cb`, `sc_smartconfig_restart`) also
     go through `esp_wifi_ipc_internal`.
   - `esp_smartconfig_get_rvd_data` reads B directly from the app task but never writes it.
   - I agree that no concurrent writer of +8 or +28 exists.

### Smaller notes on the C proof

- §"Regenerating" says that `sc_try_to_sync_pos` 0x5c2 is "after the loop exits at 0x4f2". In fact
  0x5c2 is on the group-frame branch (0x294 → .L147 → .L159), not after the loop. It is still off the
  region's paths, so the conclusion is unaffected.
- cfgq.py imports review-05's `rd.py` from `logguards/tools/review-05/`. That file is not in this
  bundle, so I could not rerun the author's queries. I re-derived every predecessor and definition by
  hand from the disassembly instead. cfgq's `--avoid` treats register-indirect `jr` as unknown and
  ignores calls. The function has no `jr` other than `ret`, so its dominance answer would be sound.

## Controls

These use `reviewer/tools/emu.py`, a small RV32 interpreter over the objdump text, including callee
bodies. Mutants are byte-patched copies of the `.o` (`tools/patch.py`), re-disassembled, and run
through the same harness.

| Target | Mutation | Result |
|---|---|---|
| sync_pos baseline | none | 15,000 trials, including INT_MAX/INT_MIN arguments: 0x10c reached 6,755 times, taken 0; 0x14c reached 13,617 times, taken 0. |
| A | 0x56 `li s7,9` → `li s7,10` (9 inner iterations) | 0x10c taken 1,045/1,353 |
| B | 0xb2 `addi s3,t5,-1` → `mv s3,t5` | 0x14c taken 982/2,635 |
| B | 0x1b8 `li s3,8` → `li s3,9` | 0x14c taken 5/2,714 (a rare path) |
| C baseline, no hook | none | 60,000 trials, region entered 53,435 times, 0x696 reached 905 times, taken 0, 0 writes to +8/+28 |
| C baseline, hook stop+start (zeroed realloc) | none | 0x696 reached 398 times, taken 0 |
| C baseline, hook stop-only (NULL, non-faulting model) | none | taken 818. This documents the gap above. |
| C1 | 0x3f4 `sb a0,7(a6)` → `sb a0,8(a6)` (a store that hits X's flag) | 920 region runs wrote +8/+28; 0x69a taken 451/825 |
| C2 | `sc_try_to_replace_same_pos` 0x68 `sh s2,8(a3)` → `sh s2,-32(a3)` (a callee store onto +8/+28 for s11 = 2/7) | 1,079 runs wrote +8/+28 (from the callee); 0x69a taken 8/825 |
| C3 | 0x478 `sb a4,3(a5)` → `sb a4,20(s3)` (a store through s3 that changes the slot index) | 0x69a taken 4/12 (the flag watch stays silent because this mutant changes the slot rather than the flag; the no-s3-store check catches it) |

The hand method also flags each mutant directly:

- **A mutant:** the inner loop bound becomes 9, so ra can reach 9.
- **B mutants:** s3₀ ≤ 9 gives s3' = s2+9, so a2 can reach t4.
- **C1:** the store-offset table gains 20X+8.
- **C2:** the callee offset becomes 1248p+4·s11, which equals 8 at s11 = 2 and 28 at s11 = 7.
- **C3:** the "no stores through s3" check fails.

The fuzzing is a control, not the proof.

## Memory safety

I found no peer-reachable memory-safety issue on these paths.

- X ∈ {0,1} by construction.
- s11 ≤ 263, so every peer-influenced offset stays below 2,343 in a 2,824-byte buffer.
- The NULL-base dereference after a hook stop, and the unsynchronised `esp_smartconfig_get_rvd_data`
  read of B against a stop, are app-caused, not peer-caused.
