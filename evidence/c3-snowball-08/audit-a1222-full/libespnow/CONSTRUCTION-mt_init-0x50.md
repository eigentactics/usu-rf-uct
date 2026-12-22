<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# In-domain construction: mt_init 0x50 -> 0x52 (pp_register_tx_cb returns 1)

Status: for independent review. Author: a1222-wifi-small (Claude). This answers audit A-1222-full
DOUBT mt_init: the arm "pp_register_tx_cb != 0" is witnessed only with a stub result of 1 (and the
out-of-set -1). The stub is now screened: `pp_register_tx_cb` is in wave48 `STUB_RETURNS` with {0, 1}
and in `w48_stub_callers.json` for mt_init. The -1 base case is labelled, and its twin carries 1.
This note shows that 1 is reachable in domain.

## Facts (retail)

- **`pp_register_tx_cb`** tail-calls `ppRegisterTxCallback(fn, 7, 0)`. That returns 1 when bit 7 is
  already set in `pTxRx`+852 (or +956), and 0 after setting it. Only `ppRegisterTxCallback` sets the
  bit, and `ppUnregisterTxCallback` clears it.
- **`esp_now_init`** creates `g_espnow_lock` if absent, then calls the adapter's `_mutex_lock`
  (+84). It **does not test the result** (+0x7a..+0x7c). It reads the ESP-NOW init flag (+0x7e),
  calls `mt_init` (+0x156), and sets the flag only after `mt_init` returns 0 (+0x162).
- **`mt_init`**: `memset(g_mt)`, then `pp_register_tx_cb(mt_send_cb, 7, 0)` at +0x44, and 0x50
  tests the result.
- **Domain:** concurrent public calls from app tasks are in domain, and a lock wait can be aborted
  (`xTaskAbortDelay`; 2026-12-18 rulings, the same basis as `CONSTRUCTION-mt_get_key_idx-0x3a.md`).
  `esp_now.h` does not forbid concurrent `esp_now_init` calls.

## Schedule

Both calls are made after `esp_wifi_init()` has returned (so `pTxRx` is set; a pre-init call
faults earlier, and the a1222-n80 ruling puts calls during an in-progress init out of domain).

1. Task A calls `esp_now_init()`. It takes `g_espnow_lock`, reads the flag (0), and enters
   `mt_init`. `ppRegisterTxCallback` sets bit 7. A then blocks inside `mt_init`, still holding
   `g_espnow_lock` and before +0x162 sets the flag: its success path calls
   `esp_wifi_internal_configure_wake_window` (+0xbe), which waits in `ieee80211_ioctl` for the
   Wi-Fi task. No tick timing is needed.
2. Task B calls `esp_now_init()`. Its `_mutex_lock` wait on `g_espnow_lock` is aborted by a third
   task's `xTaskAbortDelay(B)`, and `esp_now_init` proceeds without the lock.
3. B reads the flag, which is still 0, and calls `mt_init`. `ppRegisterTxCallback` finds bit 7
   set and returns 1, so **0x50 -> 0x52** is taken and `mt_init` returns 0x306a.

The only ordering needed is that B executes +0x7e (the flag read) before A reaches +0x162.
Priorities (12-20 ruling): C, the aborting task, above B; A blocked in the ioctl wait. B's later
`esp_wifi_ipc_internal` (when `g_wifi_menuconfig`+0x61 is set) may serialise behind A, but B has
read flag 0 by then. (Review 72 clarifications.)

The witness state (stub result 1, everything else as in the base case) is the state B sees at
+0x44. `mt_init` reads nothing that A's partial run made inconsistent before 0x50: its memset of
`g_mt` precedes the call.

## Note

A sequential route may also exist: Wi-Fi deinit and re-init while ESP-NOW was initialised. The
re-init's `g_ic` memset clears the ESP-NOW flag, and `TxRxCxt` might keep bit 7. That route is not
used here. It would need a census of `TxRxCxt`+852 writers across deinit/init, which was not done.
