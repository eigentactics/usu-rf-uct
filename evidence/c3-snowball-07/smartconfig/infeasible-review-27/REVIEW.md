<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Review 27: libsmartconfig infeasibility claims A and B (independent reviewer)

Date: 2026-12-18. Inputs: pinned `libsmartconfig.a` (ed4b637c), `libnet80211.a` (ce1d11b7) and
`libpp.a` (cc2a0cf5), plus the other pinned esp32c3 archives under `~/esp/esp-idf/components`. ROM:
`esp-rom-elfs/20260528/esp32c3_rev3_rom.elf` and `esp32c3_rev101_rom.elf`. Default sdkconfig is
assumed (`ESP32C3_REV_MIN_3`), so `rom.ld` and `rom.eco3.ld` are linked and `rom.eco7.ld` is not.

Proof refresh: during my work the coordinator updated `proofs/PROOF-glob-null-rechecks.md`. The
refreshed file is byte-identical to `9bdb4263:evidence/.../PROOF-glob-null-rechecks.md` (checked
with diff). The B approvals below apply to that refreshed file; the earlier (987fdd48) text did not
qualify.

Process: I worked blind first. My disassembly and tools are in `reviewer/`, and my verdicts were
written to `reviewer/verdicts-before-proofs.txt` before I opened `proofs/`. I then compared them
with the two proofs and replayed the B fault cases from the amended proof's commit.

## Verdicts

| Site | Verdict |
|---|---|
| sc_is_sync_frame 0x292 (taken) | **APPROVE** |
| sc_is_sync_frame 0x1b4 (fall-through) | **APPROVE** |
| TOUCH_Init_guide_glob 0x64 (taken) | **APPROVE only with the 9bdb4263 amendment** (FAULT_TARGETS case). The snapshot text alone does not qualify. |
| sc_init_sniffer_glob 0x34 (fall-through) | same as above |
| sc_init_sniffer_glob 0x3e (both arms) | same as above; both arms are only reachable inside the 0x34 NULL arm |
| sc_init_sniffer_glob 0x44 (both arms) | same as above |

## A. sc_is_sync_frame: RX channel 0

**Path of a4.** The chain is: ROM `ppProcessRxPktHdr` (bound, `rom.ld:744`) calls
`pTxRx->+944`, which is `sc_PackCallback`, registered only in `sc_wifi_scan_done`. That leads to
`sc_pack_handle`, then `sc_sniffer_cb`, then `sc_recv_callback`.
- In `sc_recv_callback`, `lhu 10(pkt) & 15` is stored to info+21. That nibble is
  `wifi_pkt_rx_ctrl_t.channel:4`.
- `sc_ieee80211_data_extract` stores only at info +0, 2, 4, 8, 12, 16, 20 and 22.
- `sc_recv_callback_broadcast` passes `lbu 21` as a4. This is the only call site.

**Both arms need a4 == 0.**
- 0x292 is `beqz s1`.
- At 0x1b4, cfg+0xa36 holds a non-zero value on the 0x19c path and on the 0x25a path. Both store a
  value equal to ap+84, which was checked non-zero on the same task. `sc_set_dst_chan` is a bare
  `ret`. The memcpy into cfg+0xa30 is 6 bytes long and stops before 0xa36. Only the 0x292-taken
  path reaches 0x1a8 without a store.

**Where the channel byte comes from.** libpp `wDev_ProcessRxSucData+0x34` writes
`rx[10] = (wDevCtrl[45]<<4) | (wDevCtrl[44]&15)` before both `wDev_SnifferRxData` calls.
`SnifferRxData` copies the first 44 bytes of the same buffer.
- The only `pp_post(13, …)` producers are `wDev_SnifferRxData` and `wDev_SnifferRxAmpdu`. I checked
  constant event ids in pp, net and the ROM. Variable-id posts are `ic_pp_post` (no callers),
  `ieee80211_timer_process` (always called with 7) and `lmacTxFrame` (queue id, buffer 0).
- **The AMPDU path does not write the channel, but it is dead in the default build.**
  - `wDev_IndicateAmpdu` is ROM-bound (`rom.ld:799`) to a `ret` stub in both the rev3 and rev101
    ROMs.
  - No pinned archive calls `wDev_IndicateAmpdu`.
  - No ROM Wi-Fi code reads `pp_wdev_funcs[484]` (SnifferRxAmpdu).

  *The proof does not mention this path.*
- ROM `wDev_ProcessRxSucData` is not bound and has no direct ROM callers. ROM
  `wdevProcessRxSucDataAll` dispatches through table[500], which holds the libpp body.

**Writers of wDevCtrl+44.** `wDevCtrl` is `.LANCHOR2` in wdev.o. Among all pinned archives, only
libpp references it.
- My store scan (`reviewer/tools/storescan.py`) finds exactly one writer, `wDev_SetCurChannel`.
- `changuard.py` follows its callers: `wDev_SetCurChannel` ← `ic_set_current_channel` (only caller)
  ← `chm_set_current_channel` (only caller), which rejects `ch-1 > 13`. So it only stores 1..14.
  Channel 14 with JP gives nibble 14, which is still non-zero.
- The address escapes only through `wdev_data_init` into ROM `wDevCtrl_ptr`. In the rev3 and rev101
  ROMs, no function that loads `wDevCtrl_ptr` stores at +41..45. The proof's residual only says
  that no ROM-bound *name* writes `wDevCtrl`. That does not cover ROM access through the pointer;
  this scan does.

**Initial value 0.** `.data.wDevCtrl` byte 0x2c is 0. Both the proof and my blind pass handle this:
- `sc_PackCallback` is registered only in `sc_wifi_scan_done`. That runs after `esp_wifi_start`
  (`chm_init`), after a completed smartconfig scan (chm channel operations) and after
  `esp_wifi_set_channel` at `sc_wifi_scan_done+0x334`. Each of these sets the channel through
  `chm_set_current_channel`.
- No writer ever returns the byte to 0.

Serialisation: RX callbacks (pp_post 13) and IPC handlers run on the single Wi-Fi task
(`ieee80211_ioctl`: `current_task_is_wifi_task`, else `pp_post(6)`).

No other promiscuous-callback source reaches `sc_is_sync_frame`: there is one registration and one
call chain.

## B. NULL re-checks in TOUCH_Init_guide_glob and sc_init_sniffer_glob

The two heads are `pCHListHead` (sc_esptouch `.LANCHOR2`) and `pAPListHead` (sc_sniffer `.LANCHOR3`).
- **Writers** (store scan over every libsmartconfig member; no other archive references either
  symbol): `TOUCH_Init_guide_glob+0x5c`, `TOUCH_Free_guide_glob+0x4c`, `sc_init_sniffer_glob+0x2c`
  and `sc_free_sniffer_glob+0x2e`.
- **Contexts** (`ctxcheck.py`): the writers are reached only from `esp_smartconfig_start_local` and
  `esp_smartconfig_stop_local`. Their addresses are taken only in `esp_smartconfig_internal_*`,
  which passes them to `esp_wifi_ipc_internal`, so they run on the Wi-Fi task.
  - The public `esp_smartconfig_start` and `esp_smartconfig_stop` (`smartconfig.c`) go through
    `internal_*`.
  - The timer callbacks `sc_smartconfig_restart` and `sc_channel_timer_cb` are IPC trampolines.
  - `restart_local` calls `internal_*` on the Wi-Fi task.
  - No public API writes a head directly.

  No call or yield separates the store from the re-load. **(ii) is excluded, and I agree.**
- **(i) NULL calloc.** Allocation failure is in domain, and the real `_wifi_calloc` returns NULL.
  The body then executes `sw zero,12(NULL)` (TOUCH) or `sw zero,88(NULL)` (sniffer), which is a
  store access fault on the C3.
  - **The snapshot proof in `proofs/` (987fdd48) does not rely on a fault-outcome test.** It cites
    the FAULT_TARGETS approval and `verify.py`'s FAULT_REGION model, but names no graded case for
    these bodies. Under the rules ("it would fault first" is not enough by itself), that text does
    not qualify.
  - **The amended proof at c3-coex 9bdb4263 does rely on one.** It puts both bodies in
    `verify.FAULT_TARGETS` and adds `targets.w49_alloc_fail_cases`, case 12 of 13 for each body:
    - `sc_init_sniffer_glob`: the head is NULL and the calloc fails.
    - `TOUCH_Init_guide_glob`: both guide globals are NULL, the first allocation succeeds and the
      second fails.

**My replay of the amended proof.** Its tree is `git archive 9bdb4263`, extracted to
`reviewer/replay/`; no worktree was touched. I ran
`tools/regress.py sc_init_sniffer_glob TOUCH_Init_guide_glob --archive libsmartconfig.a`.
- Both bodies were accepted with 13 cases each, with negative controls.
- The case-edge dump shows case 12 entering the allocation path (`0x16→0x18` and `0x48→0x4a`) and
  stopping before the re-check.
- **Reviewer mutation.** In the scratch copy I guarded the faulting store with a NULL check
  (`controls/*.mutant`). Both bodies were then **rejected**: `behavior_failure`,
  `band_callback_trace_equal: False`, after 12 passing cases. The fault case is what catches it.
  Restoring the files gave 2/2 accepted again.
- Caveat: the generated `oracle/rv32/calleeargs_{live,slots,links,btdm}.json` are git-ignored, so
  I copied them from the c3-rust worktree (dated Dec 6). They only drive argument-register
  comparison; the fault marker and trace comparison do not depend on them.

0x3e and 0x44 lie only inside the 0x34 NULL arm. Their NULL arms are also out of domain on their
own, as logging guards (`g_osi_funcs_p` / the +332 slot; coordinator ruling 2026-11-29).

## Controls (reviewer/controls/)

| Planted mutation | Flagged by |
|---|---|
| `bad_set_chan_raw`: `sb a0,44(wDevCtrl)` with no guard | storescan (STORE via wDevCtrl) and changuard (ROOT/UNGUARDED-PATH) |
| `chm_set_current_channel_noguard`: calls `ic_set_current_channel` without the 1..14 check | changuard (UNGUARDED-PATH). The real chain stays GUARDED. |
| `sc_bad_timer_cb`: `sw zero` → pAPListHead, registered through the osi timer setfn | storescan (DIRECT-STORE) and ctxcheck (ADDRESS-TAKEN outside IPC) |
| `esp_smartconfig_get_type_bad`: zero → pCHListHead through a held address | storescan (STORE via) and ctxcheck (ROOT entry) |
| C candidates with the faulting store skipped when NULL (both B bodies) | the oracle's FAULT_TARGETS case 12 rejects both |

## Disagreements and gaps in the proofs

1. **B, snapshot vs amendment.** The snapshot handed to review lacks the fault-outcome case and
   does not satisfy the rules. Approval is tied to 9bdb4263. If that commit is dropped, the four B
   sites move to rejected.
2. **A, AMPDU sniffer path not addressed.** `wDev_SnifferRxAmpdu` forwards a buffer whose channel
   byte the driver did not write. The conclusion survives only because that path is dead in the
   default build: a ROM `ret` stub, no callers and no ROM table reader. The proof should say so.
   The dependency is also tied to the ROM revision: rev3 and rev101 were checked; rev0 is excluded
   by the minimum revision.
3. **A, ROM residual is stated by name only.** The ROM reaches `wDevCtrl` through `wDevCtrl_ptr`,
   not by symbol. My offset scan of the rev3 and rev101 ROMs closes this, but the proof's wording
   does not.
4. **A, archive count.** The proof scans "13 pinned C3 Wi-Fi/PHY/BT archives". The pinned list has
   17. Only libpp references `wDevCtrl`, so the result is unchanged.
5. **A, extra closure.** Neither the proof nor I prove the absence of RX before the first channel
   set using `chm_init` alone. The proof relies on the scan. I additionally note the unconditional
   `esp_wifi_set_channel` attempt at `sc_wifi_scan_done+0x334`, made before the callback is
   registered.

Regenerate: `reviewer/tools/*.py` over `reviewer/{ex,ppnet}/*.dis` (whole-member `objdump -dr` of
extracted members) and `reviewer/rom_rev{3,101}.dis`; controls in `reviewer/controls/`; replay in
`reviewer/replay/out/`.
