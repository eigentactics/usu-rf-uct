<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 39: sc_recv_completed infeasibility claims (libsmartconfig.a ed4b637c)

Reviewer: independent subagent, 2026-12-19. Proofs reviewed:
`proofs/evidence/c3-snowball-07/smartconfig/proofs/PROOF-sc_recv_completed-decode.md` and
`PROOF-sc_recv_completed-header-paths.md`. My verdicts were written first, in
`reviewer/verdicts-before-proofs.txt`, before I opened either proof.

| Site | Claim | Verdict |
|---|---|---|
| 0x92 `beqz a0,.L318` | decode failure after the count loop never happens | **APPROVED** |
| 0x472 `bgeu a6,a4,.L118` | taken arm infeasible (band value) | **APPROVED** |
| 0x9b8 `bgeu a6,a4,.L138` | taken arm infeasible (band value) | **APPROVED** |

## 0x92

- `.LANCHOR0` in sc_esptouch_v2.o is `.bss.g_config_data`. g_config_data points to a 2824-byte
  table: `_wifi_calloc(0xb08,1)`; I checked osi offset 368 with offsetof. TOUCH_v2_init_glob
  allocates the table. TOUCH_v2_free_glob frees it and then sets the pointer to NULL.
- Same bytes: 0x48–0x7e tests the bytes at P+1248·s2+46+4j, j=0..7. With a1=1 and a3=0,
  part.0 loops over a5=1..8 and reads P+4·(312·s2+a5)+42, which is the same set of bytes, mod
  2^32. Its only return-0 exit is .L9, taken when one of those bytes is zero. It stores only to
  the caller's stack buffer, and it makes no calls. No store or call occurs between 0x56 and 0x8a.
- Users, found anchor-aware: 19 functions. My scanner (`reviewer/scripts/users.py`) resolves
  local aliases in the defining section and tracks address registers through to the stores. The
  bundled anchorrefs.py finds the same set. No R_RISCV_32 escapes exist. No other pinned archive
  and no ESP-IDF source references the symbol. Outside sc_esptouch_v2.o, every one of the 56
  LO12 uses is an `lw`, so only TOUCH_v2_init/free_glob write the pointer.
- Task roots:
  - The RX chain starts at sc_PackCallback, which runs on ppTask (premise).
  - TOUCH_v2_init/free_glob are reached through start_local/stop_local, then
    esp_wifi_ipc_internal and ieee80211_ioctl. ieee80211_ioctl either calls pp_post or runs inline
    on the Wi-Fi task.
  - I traced that the Wi-Fi task is ppTask. ic_create_wifi_task calls pp_create_task, whose entry
    is ppTask. ieee80211_ioctl_init stores ic_get_pp_hdl() into s_wifi_task_hdl, and
    ic_get_pp_hdl() is ppGetTaskHdl, which returns pp_task_hdl. This closes the proof's §3 "not
    traced byte by byte" assumption.
  - sc_recv_callback_ht40_ctrl and its two callees are unreferenced, so they are dead code.
  - esp_smartconfig_get_rvd_data runs on the app task and only reads the table.
- The proof's OBSS esp_timer caveat is not needed for this site. sc_wifi_scan_done,
  sc_system_init_done and the _local timer and restart bodies reach no g_config_data user through
  direct calls. The verdict therefore does not depend on that coordinator ruling.

## 0x472 / 0x9b8

- At 0x280 and 0x880, a6=1. At 0x2b4 and 0x8b4, the band is computed as (b4>>1)&3 and lies in
  0..3 for every header byte.
- .L117 and .L137 have one predecessor each (0x2ba and 0x8ba). .L119 and .L139 also have one
  each (0x460 and 0x9a6). No block falls through into them, because each is preceded by `j`, and
  the function contains no `jr`.
- At .L119 the band is 0 or 3, so a4 is 255 or 2, and `1>=a4` is false. The taken arm needs a
  band of 1 or 2.
- The fall-through arm is feasible (band 0 or 3).
- `reviewer/scripts/hdrsim.py` interprets the objdump text over all 256 values of b4. The taken
  arm is never reached.

## Controls

- **C1, 0x92 scan.** `reviewer/control/planted.S` is linked with `ld -r` ahead of
  sc_esptouch_v2.o, so `.LPLANT` aliases g_config_data+0. It defines the global
  `esp_smartconfig_planted_poke`, which does lui/addi .LPLANT, then lw, then a computed
  `sb zero,46(a4)`.
  - users.py flags it as reached via .LPLANT, with root NO-CALLER (an app or public entry) and a
    store-through-table at 0x14 (`reviewer/users-planted.txt`).
  - anchorrefs.py lists it too (`reviewer/control/anchorrefs-planted.txt`).
- **C2, header sites** (`reviewer/control/hdr-mutations.txt`).
  - Each of these mutations makes the taken arm feasible at both sites:
    - `li a6,2`: bands 1 and 3 take the arm;
    - `addi a4,a5,-3`: band 3 takes it;
    - guard `bne a5,a6` at 0x460/0x9a6: band 2 now reaches .L119 and takes the arm.
  - Widening the mask to `andi 7` keeps the arm infeasible. This shows the argument does not
    depend only on the mask.

## Disagreements with the proofs

None on the verdicts. Notes:

1. The decode proof's §3 assumption that the Wi-Fi task is ppTask is now traced (see above).
2. That proof's OBSS out-of-domain ruling is not load-bearing for 0x92.
3. On wording in the header proof: a6 is set at 0x280, before 0x2b6. The window to check for
   writes to a6 is therefore 0x280..0x472 (and 0x880..0x9b8). I checked it and found no writes.

## Other findings (outside these claims)

Held (private); see coordinator.
