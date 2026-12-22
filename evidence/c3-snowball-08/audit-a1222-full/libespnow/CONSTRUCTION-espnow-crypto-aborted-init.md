<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# In-domain construction: ESP-NOW reaches the NULL AES slots after an aborted esp_wifi_init wait

Status: for independent review (second round; review 75 changes C1-C5 and minor points folded in).
Author: a1222-wifi-small (Claude).

This covers audit A-1222-full WRONG items:
- mt_copy_peer 0x50 -> 0xbc (`aes_128_decrypt` NULL);
- mt_set_lmk 0x78 -> 0xe0 (`aes_128_encrypt` NULL).

## Rulings it rests on (coordinator, 2026-12-22)

- **Aborted init.** An aborted wait inside `esp_wifi_init` that makes it return ESP_OK before
  `wifi_crypto_init` has run is in domain (a1222-small residual ruling).
- **Freed request blocks** (C3, which narrows the 2026-12-20 request-block ruling). After
  `ieee80211_ioctl` frees a request block on a failed take, executions stay in domain **up to the
  first access to the freed block**.
- **Waits can fail.** portMAX_DELAY waits can fail through `xTaskAbortDelay` (12-18, review 21).
- **Priorities and starvation.** App tasks may run at any priority, with the dependency stated
  (12-18). Priority starvation of ppTask is in domain (12-20).

**Effect on the cases.**
- If approved: the `crypto=0` cases (wave48 `_copy(crypto=0)`, `_lmk(0|1, crypto=0)`) are
  witnesses; they are unlabelled on this branch.
- If rejected: label them again.

## Facts (retail; re-derived in review 75)

- **`esp_wifi_init_internal`.** In the caller task it registers the adapter (+0x32), runs
  `wdev_funcs_init` (+0xc6, which sets `pTxRx`) and `wifi_init_in_caller_task` (+0xee). It then
  builds **msg1** (op 38, handler `wifi_init_process`, +12 = config) and calls `ieee80211_ioctl`
  (+0x128).
  - `ieee80211_ioctl` posts msg1 (`pp_post`, 0x152) and waits on osi+60(msg+16, -1).
  - If the take does not return 1, s1 stays 0: it frees msg1 (0x1c4..0x1ca) and returns 0.
  - `esp_wifi_init_internal` treats 0 as success (+0x132), sets state 3 and returns 0.
- **`wifi_init_process`** (on ppTask) reads msg1+12 once (+0x4) and never touches msg1 again.
  - It runs the `g_ic` memset (+0x4c), `wifi_nvs_init` (+0xac), `wifi_lmac_init` (+0xba),
    `wifi_hmac_init` (+0xc6), then **`wifi_crypto_init` (+0xd4)**.
  - `wpa_crypto_funcs` is `.bss`, and its only store is `wpa_crypto_funcs_init`'s memcpy.
  - `ieee80211_ioctl_process` reads msg1+0 at 0xba, after the handler returns. That is the first
    post-free access to msg1.
- **Tail of `esp_wifi_init`** (default C3 sdkconfig). Its only wait that is serialised behind
  ppTask is `esp_supplicant_init` -> `esp_supplicant_common_init` ->
  `esp_wifi_register_mgmt_frame_internal`, which builds **msg2** (op 84, synchronous) and
  tail-calls `ieee80211_ioctl`.
  - If that wait is aborted, it frees msg2 and returns 0. `esp_supplicant_common_init` then
    returns 0, and `esp_wifi_init` returns ESP_OK.
  - The other tail calls do not wait on ppTask: `esp_wifi_register_wpa3_cb`/`_ap_cb`,
    `eloop_init`, `esp_wifi_register_wpa_cb_internal` and `esp_wifi_beacon_monitor_configure`.
    WAPI_PSK is off by default.
- **`esp_now_init` -> `mt_init` +0xbe** calls `esp_wifi_internal_configure_wake_window(1, …)`. That
  builds **msg3** (op 87, byte +8 = 1, synchronous) and tail-calls `ieee80211_ioctl`. If its wait
  is aborted, it frees msg3 and returns 0. `mt_init` ignores the result.
- **The ESP-NOW privacy byte** `g_wifi_menuconfig`+97 is stored only by `wifi_init_process`
  (0x13a/0x174), after `wifi_crypto_init`. At `esp_now_init` +0xc8 it therefore holds either the
  `.bss` zero (first `esp_wifi_init` since reset) or the previous init's config+149 (re-init).
  The witness uses the first init since reset, so the byte is 0 and +0xcc skips
  `esp_wifi_ipc_internal`.
- **The encrypted-peer limit** `g_wifi_menuconfig`+80 is stored by `wifi_menuconfig_init` (0x1ce)
  in the caller task from config+140, before the post. Its default is > 0.

## Schedule

**Tasks.**
- ppTask runs at its default priority, 23.
- App tasks T (the init caller, which also makes the ESP-NOW calls) and C (the aborter) run at
  24. C loops `xTaskAbortDelay(T)`, then yields.
- While T or C is ready, ppTask does not run (12-18 priorities; 12-20 starvation).
- T keeps its `wifi_init_config_t` in a static object that it does not modify.
  `wifi_init_process` reads `config` (s1) from +0x62 through +0x168, after `esp_wifi_init` has
  returned. A dead or changed config object would be W-APP-RACE or dangling-object UB, which this
  witness avoids.

**Steps.**
1. **Init.** T calls `esp_wifi_init(&cfg)`, the first init since reset. msg1 is posted and T
   blocks in the take.
   - With T blocked, and C blocked or delayed, ppTask runs `wifi_init_process` up to
     +0xd0..+0xd4: after `wifi_hmac_init`, before `wifi_crypto_init`.
   - There C becomes ready (for example, its delay expires) and preempts ppTask.
   - C aborts T's wait. **msg1 is freed.**
2. **Tail.** T returns through `esp_wifi_init_internal` (state 3).
   - In the tail, T blocks on msg2's take, and C aborts it. **msg2 is freed** while still queued:
     ppTask has not dequeued it.
   - `esp_wifi_init` returns ESP_OK.
3. **`esp_now_init()`.**
   - The adapter is set.
   - The init flag `g_ic`+0x1d0 is 0, from the memset at +0x4c.
   - The privacy byte is 0 (first init), so `esp_wifi_ipc_internal` is skipped.
   - `mt_init` runs `ppRegisterTxCallback` (`pTxRx` is set), then waits on msg3. C aborts that
     wait, and **msg3 is freed** while still queued.
   - The flag is set.
4. **`esp_now_add_peer(encrypt, channel 0, STA)`.**
   - `mt_add_peer` passes the limit test.
   - `mt_set_lmk(…, 0)` runs `mt_get_key_idx` and `ieee80211_mt_key_set_mask`, which touch only
     `g_ic`. At 0x6a it loads `wpa_crypto_funcs`+16 = 0: **0x78 -> 0xe0**.
   - It continues through `esp_wifi_sta_pmf_enabled` (`g_ic`+0x204), `ic_set_key` and
     `wDev_Insert_KeyEntry`. None of these waits on ppTask (review 75), and `wifi_lmac_init` and
     `wifi_hmac_init` have already run.
   - `esp_now_add_peer` completes, and the peer is listed with key state.
5. **`esp_now_get_peer(addr, &out)`.** `mt_get_peer` calls `mt_copy_peer`. The peer's key state
   is set (0x36), and the load at 0x42 of +20 is 0: **0x50 -> 0xbc**. This arm needs the
   completed encrypted add of step 4, made in the same window.

## Every post-free access comes after both arms

ppTask is the single FIFO consumer, and it stays preempted at +0xd0..+0xd4 throughout steps 1–5.

| Block | Freed at | First access after the free |
|---|---|---|
| msg1 | step 1 | `ieee80211_ioctl_process` 0xba, after `wifi_init_process` returns (after +0xd4) |
| msg2 | step 2 | ppTask's dequeue, after it finishes msg1 |
| msg3 | step 3 | ppTask's dequeue, after it finishes msg1 |

Both arms, in steps 4 and 5, therefore run before any access to a freed block, and they are in
domain under the C3 ruling.

A freed block may be handed out again by an allocation in steps 3–4, for example the peer node.
That is not UB until ppTask accesses it.

## Witness consistency (2026-12-19)

- **`_lmk(…, crypto=0)`:** peer ifidx 0 or 1, key state present. The arm reads only the slot.
- **`_copy(crypto=0)`:** a listed peer with key state. The arm reads only the slot.

Every other fixture field is either one of the values steps 3–5 store, or is not read by the
paths up to the arms.

## Note

Both AES slots are tested before use; neither is ever called through 0. A private note for the
coordinator covers an unguarded slot elsewhere.
