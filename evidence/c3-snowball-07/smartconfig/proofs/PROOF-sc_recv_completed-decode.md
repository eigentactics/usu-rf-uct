<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# sc_recv_completed 0x92: the header decode cannot fail

Author: C3 snowball 07 lane (claude/c3-coex), 2026-12-19. Draft for independent review. Archive:
the pinned C3 `libsmartconfig.a` (`sdk/c3-radio-archives.sha256`). Offsets are from the named
function; `sc_recv_completed` and `sc_decode_data.part.0` are in `sc_esptouch_v2.o`.

## Claim

0x92 `beqz a0,.L318` (to 0x5c), right after the call of `sc_decode_data.part.0` at 0x8a, is never
taken.

## 1. The two tests read the same eight bytes

Let g be the word at `g_config_data` (loaded at 0x36, into a5) and a0 the argument (s2, 0xa).
0x48..0x7e loop over k = 1..8 (a4 from 1 at 0x50, `bne a4,a3` with a3 = 9 at 0x7e), with a5
starting at g + 1248·a0 (0x4c/0x54) and stepping by 4 (0x7c). Each pass loads `lbu a2,46(a5)`
(0x56), the byte at g + 1248·a0 + 4k + 42, and leaves for 0x5c (return 0) when it is 0 (0x5a).
So 0x82 runs only when all eight bytes are non-zero.

0x8a calls `sc_decode_data.part.0(a0 = s2, a1 = 1, a2 = sp+40, a3 = 0)` (0x82..0x88 set only these
registers). That body:
- loops over entry index a5 = 8·a1 − 7 .. 8·a1, which is 1..8 (0x8..0x1a; the bound test at 0x2c);
- on each pass reloads `g_config_data` (0x34, `lw a4,0(t3)`) and loads the byte at
  g + 4·(312·a0 + a5) + 42 (0x38..0x40; 312·4 = 1248), returning 0 at .L9 (0x98) when it is 0
  (0x44);
- otherwise returns 1 at 0x30 when the loop ends. It has no other return and makes no call. Its
  only stores are into the caller's buffer (0x7c; 0x92 is on the a3 ≠ 0 path, not taken here).

The bytes are the same eight that 0x56 tested, and `g_config_data` is the same word. So the callee
returns 0 only if one of those bytes, or `g_config_data`, changed between 0x56 and the callee's
load.

## 2. Nothing changes them in between

**In this task.** `sc_recv_completed` makes no store and no call between its last pass of 0x56 and
the call at 0x8a. The callee writes only the caller's stack buffer.

**On other tasks.** These functions reference `g_config_data` (anchor-aware reference scan, §4):
- `sc_is_sync_frame`, `sc_get_data_score`, `sc_try_to_sync_pos`, `sc_try_to_replace_same_pos`,
  `sc_recv_callback_broadcast` and `sc_set_state` (`sc_broadcast.o`, `sc_esptouch_v2.o`);
- `sc_start_frame`, `sc_get_encode_len`, `sc_recv_completed`, `sc_get_ssid_passwd`,
  `sc_decode_data.part.0`, `sc_restart_switch_channel`, `TOUCH_v2_init_glob` and
  `TOUCH_v2_free_glob`;
- `ht40_scanning_sync_frame`, `sc_ht40_get_qos_auth_group_info` and `sc_recv_callback_ht40_ctrl`
  (`sc_ht40.o`);
- `sc_cmp_bssid_crc` (`sc_ieee80211.o`);
- `esp_smartconfig_get_rvd_data` (`sc_sniffer.o`).

`tools/backwalk.py` walks direct calls back from each one over the 17 pinned archives. The roots
are:
- `sc_PackCallback`, whose address only `sc_wifi_scan_done` takes, as the promiscuous RX callback.
  It is called from `ppTask` (`ppTask` → `ppProcessRxPktHdr` → the callback
  `ppRegisterPromisRxCallback` stores);
- `esp_smartconfig_start_local` and `esp_smartconfig_stop_local`, whose addresses only
  `esp_smartconfig_internal_start` / `_stop` take, to pass them through `esp_wifi_ipc_internal` to
  `ieee80211_ioctl`. That function runs the request inline when `current_task_is_wifi_task()` is
  true and otherwise posts it to the Wi-Fi task with `pp_post(6, ...)`;
- `sc_recv_callback_ht40_ctrl`, which nothing references in any pinned archive (as in
  `PROOF-sc_get_ssid_passwd-crypto-slot.md` §3);
- `esp_smartconfig_get_rvd_data`, a public API that runs on the application's task. It only reads
  the table: its one call is a `memcpy` from g + 0xaac + … into the caller's buffer (0xe4..0xee),
  and its stores (0xf4) go to that buffer.

As review 36 requires, I also checked every address-taken use of these functions and of the
smartconfig functions on their chains, by relocations over the 17 archives. The only further roots
are the timer and restart callbacks `sc_channel_timer_cb`, `restart_delay_cb` and
`sc_smartconfig_restart`. Each passes its `_local` body through `esp_wifi_ipc_internal`, so each
runs on the Wi-Fi task. None of them is on a direct-call chain to a `g_config_data` reference
(none appears among the roots above).

So every writer of the table, and every free or reallocation of it (`TOUCH_v2_free_glob` on stop,
`TOUCH_v2_init_glob` on start), runs on the Wi-Fi task, the task `sc_recv_completed` runs on.
None can run between 0x56 and 0x8a. The one other-task user only reads.

So the callee returns 1 and 0x92 never branches. `tools/pinned_cfg.py sc_esptouch_v2.o
sc_recv_completed 92:fall` (`RD_TOOLS` = `evidence/c3-snowball-07/smartconfig/logguards/tools/review-05`)
lists the sites this removes.

## 3. Assumptions

- The Wi-Fi task that `ieee80211_ioctl` tests for is the `ppTask` that `ic_create_wifi_task`
  creates (as in review 38; not traced byte by byte).
- This proof's serialisation premise, that smartconfig's callbacks and handlers run only on the
  Wi-Fi task (ppTask), holds in domain. One path runs smartconfig scan code on another task: the
  OBSS-scan timer `cnx_obss_scan_timeout`, an esp_timer callback gated by `g_ic`+572 bit 0, which
  only `esp_wifi_internal_ioctl(WIFI_IOCTL_SET_STA_HT2040_COEX)` sets from `esp_private/wifi.h`.
  Private headers are not public API, so that path is out of domain (coordinator ruling,
  2026-12-19; `PROOF-sc_wifi_scan_done-list.md` §3).
- No interrupt handler touches smartconfig state: none of the roots above is an ISR.

## 4. Regenerating

No disassembly is tracked. With ESP-IDF's toolchain on PATH and `IDF_PATH` set, from the
repository root:

    A=$(awk -v r="$IDF_PATH" '{print r"/"$2}' sdk/c3-radio-archives.sha256)
    python3 evidence/c3-snowball-07/anchor-audit/anchorrefs.py g_config_data --archives $A
    for f in sc_is_sync_frame sc_get_data_score sc_try_to_sync_pos sc_try_to_replace_same_pos \
             sc_recv_callback_broadcast sc_set_state sc_start_frame sc_get_encode_len sc_recv_completed \
             sc_get_ssid_passwd sc_restart_switch_channel TOUCH_v2_init_glob TOUCH_v2_free_glob \
             ht40_scanning_sync_frame sc_ht40_get_qos_auth_group_info sc_recv_callback_ht40_ctrl \
             sc_cmp_bssid_crc esp_smartconfig_get_rvd_data; do
        python3 evidence/c3-snowball-07/smartconfig/proofs/tools/backwalk.py $A $f; done
    d=$(mktemp -d) && (cd "$d" && ar x "$IDF_PATH/components/esp_wifi/lib/esp32c3/libsmartconfig.a" \
        sc_esptouch_v2.o sc_sniffer.o && \
        riscv32-esp-elf-objdump -dr --disassemble=sc_recv_completed sc_esptouch_v2.o && \
        riscv32-esp-elf-objdump -dr -j .text.sc_decode_data.part.0 sc_esptouch_v2.o && \
        riscv32-esp-elf-objdump -dr --disassemble=esp_smartconfig_get_rvd_data sc_sniffer.o)
