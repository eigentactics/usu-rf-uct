<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# wifi_connect_process 0xf6 is never taken (g_wifi_menuconfig+97 does not change inside the entry window)

Author: n80-proofs2 (claude/n80-proofs2), 2026-12-21. For independent review. One item needs the
reviewer's explicit acceptance or a ruling: **[P-abort]** (§4).

Archive: the pinned C3 `libnet80211.a`, sha256 `ce1d11b7…1290`, member `ieee80211_ioctl.o`
(`wifi_connect_process`), with `ieee80211_api.o` (init/deinit), `ieee80211_debug.o` (`wifi_log`)
and libpp `if_hwctrl.o`/`pp.o` (`pp_delete_task`, `pp_create_task`, `pp_post`, `ppTask`). ESP-IDF v6.1.1 for the cited C.
Offsets are from the named function.

| Site | Instruction | Observed | Claim |
|---|---|---|---|
| `wifi_connect_process` 0xf6 | `beqz a5,.L824` (a5 = `lbu 97(s4)` at 0xf0, s4 = `.LANCHOR7` = `g_wifi_menuconfig`) | falls through only | taken is infeasible in domain |

**Domain:** the coordinator's domain sentence (entry after `esp_wifi_init()` returned `ESP_OK`,
default OS adapter), the default sdkconfig, concurrency (app tasks at any priority,
`xTaskAbortDelay`), allocation failure, and app callbacks (log hook, failed-allocation hook).

**Kconfig boundaries used:** `CONFIG_LOG_MAXIMUM_LEVEL` (default 3, for the `wifi_log` level gate),
`CONFIG_COMPILER_OPTIMIZATION_ASSERTION_LEVEL` (default: assertions enabled, for
`ESP_ERROR_CHECK`), `CONFIG_HEAP_USE_HOOKS` (default n). No task-priority assumption is used.

**Named UB window used:** COORDINATOR-NOTES, "2026-12-20 ruling: API message lifetime UB window"
(a stale give on the caller's per-task semaphore lets `ieee80211_ioctl` return before ppTask has
taken the request block, and frees it). No other UB window is used.

## 1. The window

`.LANCHOR7` in `ieee80211_ioctl.o` is offset 0 of section `.bss.g_wifi_menuconfig` (readelf), so
`s4` is `&g_wifi_menuconfig` from 0x2c/0x38 on.

- 0x34 `lbu a5,97(a5)`, 0x3c `beqz a5,.L809`: the path continues only with byte +97 ≠ 0.
- 0x46/0x4c (`g_ic`+116 = 0), 0x56 (`.LANCHOR0` = `s_wps_start` = 0), 0x58 `ieee80211_espnow_get_init_flag`,
  0x60 `beqz a0,.L810`. The non-zero arm logs and jumps into `.L809`, which tail-calls
  `ieee80211_sta_connect` (0xa4); it never reaches 0xf0.
- `.L810` (0xac..0xd8): `wifi_check_and_handle_rmac_timer_pending` (0xb0), then, if
  `.LANCHOR21` (`g_rmac_scan_saved`) ≠ 0, `wifi_log` at 0xd0 with a2 = 4 and a byte store to
  `g_rmac_scan_saved`.
- 0xdc..0xe4: the stored STA SSID length test (exits unless it is neither 0 nor −1), 0xe8
  `wifi_nvs_get`, 0xf0 the re-read, 0xf6 the site.

So the taken arm needs byte `g_wifi_menuconfig`+97 to change from non-zero to zero between 0x34 and
0xf0 (window W). The calls in W and their closures:

| Call in W | Closure | App code inline? |
|---|---|---|
| `ieee80211_espnow_get_init_flag` | `lbu a0,464(g_ic)`; `ret` | no |
| `wifi_check_and_handle_rmac_timer_pending` | if `g_ic`+755 ≠ 0: `wifi_log` (a2 = 4), stores to `g_ic`+750..755, `wifi_set_rmac_timer(menuconfig+98)` → OS-adapter slots 228, 232, 236, then 224 (tail) on `g_ic`+700 | only via slot 236, §4 |
| `wifi_log` 0xd0 | a2 = 4 | no, §4 |
| `wifi_nvs_get` | `lw a0,.LANCHOR5`; `ret` | no |

## 2. Every writer of g_wifi_menuconfig+97

`globflow.py` (anchor- and addend-aware, interprocedural; `globals/README.md`) over libnet80211.a
with the ROM linker-script names, target `g_wifi_menuconfig:97-97`
([census-p2.txt](census-p2.txt)):

- `STORE wifi_init_process 0x13a sb a5,97(s2)` and `0x174 sb a5,97(s2)` (s2 = `.LANCHOR7` at
  0xe4/0xec);
- `BULK wifi_menuconfig_init 0x18 memset(.LANCHOR7, 0, 104)`;
- no INDEXED row and no escape group: the object's address never leaves a register except into
  these stores.

Controls ([controls-p2.txt](controls-p2.txt)): with `--no-anchors` the same target reports **0**
rows (all three writers go through `.LANCHOR7`); with `--no-interproc` it still reports the three
(they are direct). The tool's own controls (mesh anchor positive/negative, the interprocedural
`s_wifi_nvs`+4 store) reproduce on the same listings.

**Other archives.** `g_wifi_menuconfig` is also named by libpp (`ic_init`, `ic_set_interrupt_handler`,
`pp_create_task`, `esf_buf_alloc`, `esf_buf_recycle`, `esf_buf_setup`, `lmacTxDone`,
`wDev_Rxbuf_Init`, `wDev_ProcessRxSucData`, `wdev_data_init`, `hal_mac_set_csi`), libcore
(`misc_nvs_load`, `misc_nvs_deinit`) and libespnow (`esp_now_init`, `mt_add_peer`,
`mt_mod_peer`). Every use of the formed address in those functions is a field load, except
`wdev_data_init` +0x6c, which stores the address itself into the ROM cell `g_wifi_menuconfig_ptr`
(0x3fcdf91c). No store to the object and no call argument derived from it
([other-archives-menuconfig.txt](other-archives-menuconfig.txt): raw `mcuse.py` rows, then the triage
of each one). An all-archive `globflow.py` run of the same target was started as a cross-check;
its status is in the README.

**ROM.** ROM code reaches the object only through `g_wifi_menuconfig_ptr`. `romscan.py` lists
every ROM instruction that forms or loads 0x3fcdf91c (`lui r,0x3fce0` then `-1764(r)`), per
function, in rev0, rev3 and rev101 ([rom-menuconfig.txt](rom-menuconfig.txt)). The real hits are
`esf_buf_recycle`, `esf_buf_alloc` and `config_is_cache_tx_buf_enabled` in each revision. Each
loads the pointer and immediately loads a field through it into the same register
(`lw a5,8(a5)`, `lw a5,84(a5)`, `lw a0,64(a5)`): the pointer is never stored, passed or offset to
+97. The seven rev101 `r_lld_*` hits are false positives (their base register is
`r_ip_funcs_p`+0x1000, not 0x3fce0000).

ESP-IDF v6.1.1 source, headers, `.ld` and `.lf` files do not name `g_wifi_menuconfig` (only the
ROM `.ld` names `g_wifi_menuconfig_ptr`).

## 3. When the two writers can run

**Callers** ([roots-menuconfig.txt](roots-menuconfig.txt), `cg.py` over the 17 archives):

- `wifi_menuconfig_init` is called only by `wifi_init_in_caller_task` +0x74, which is called only by
  `esp_wifi_init_internal` +0xee.
- `wifi_init_process` has no direct caller. Its address is taken only in `esp_wifi_init_internal`
  (+0x114/+0x118), which stores it as the handler of a type-38 request and calls `ieee80211_ioctl`
  (+0x128).

**The init state.** `s_wifi_init_state` (`.data`, initial value 1; `ieee80211_api.o .LANCHOR0`) is
referenced only by `esp_wifi_init_internal`, `esp_wifi_deinit_internal`, `wifi_get_init_state` and
`wifi_init_completed` (anchor census of `.LANCHOR0` and its section symbol). Values: 1 deinitialised,
2 initialising, 3 initialised, 4 deinitialising. Its stores:

- `esp_wifi_init_internal`, under `wifi_api_lock`: 0x5a requires 1, then 0xe0 stores 2. 0x13e stores
  3 after the init request returned 0, or 1 (0x170) after a failure, and the failure path first runs
  `wifi_deinit_in_caller_task` (0x148).
- `esp_wifi_deinit_internal`, under `wifi_api_lock`: 0x6a requires 3, then 0xc4 stores 4 before the
  deinit request (type 0) is posted. 0x124 stores 1 (s3 = 1) only after `ieee80211_ioctl` returned
  0 and after `wifi_deinit_in_caller_task` (0xfc). 0x140 stores 3 on failure.

So both writers run only in an `esp_wifi_init()` call that found state 1 under the lock:
`wifi_menuconfig_init` in the caller's task, before `ic_create_wifi_task` (+0x8c) creates that
epoch's ppTask; `wifi_init_process` on ppTask, as the type-38 request posted afterwards.

**How a connect request runs.** `wifi_connect_process`'s address is taken only in
`esp_wifi_connect_internal`, which first requires `wifi_init_completed()` (state 3 under the lock)
and then calls `ieee80211_ioctl` with a type-3 request.

- From a task other than ppTask, `ieee80211_ioctl` takes `wifi_api_lock` (+0xc6), requires state 3
  unless the type is 38 or 0 (+0xdc..+0xf6), and posts with `pp_post(6, …)` (+0x152) before
  releasing the lock. `pp_post` sends signal 6 with OS-adapter slot 100 (`_queue_send` →
  `xQueueSend`, back of the queue), and ppTask takes events with slot 116 in order. So every connect
  request is queued before any later deinit request: the deinit's state-4 store and its post both
  happen under the same lock, after the connect's check and post.
- On ppTask itself (`current_task_is_wifi_task()`), the handler runs inline inside the ppTask
  handler H that made the call. `esp_wifi_connect_internal` has already required state 3. A deinit
  posted from another task is queued and runs only after H returns.

**Lemma E.** In domain, no frame of `wifi_connect_process` is live on any task when either writer
runs, except through (a) inline application code inside W, or (b) the named 12-20 window.

- Before the first `esp_wifi_init` (initial state 1) no ppTask exists: it is created only by
  `pp_create_task`, after `wifi_menuconfig_init`.
- Otherwise, a writer needs state 1, which the deinit stores only after its request returned 0. Outside the
  12-20 window, that return means ppTask has run `wifi_deinit_process`, which it reaches only after
  every earlier queued request (every connect posted while state was 3) has returned, including any
  connect nested inline in an earlier handler. While the state is 4 or 1, `esp_wifi_connect_internal`
  refuses (`0x3001`), so no new connect can start until this init sets state 3 again, which is after
  both writers. The init-failure path is the same: during state 2 no connect starts.
- An aborted wait in the deinit's own `ieee80211_ioctl` gives a failure return (state back to 3, no
  writer can follow) or the 12-20 stale-give return (the request block is freed before ppTask's last
  access: out of domain from that free, which precedes both writers).
- **A ppTask that outlives its deinit.** `wifi_deinit_in_caller_task` → `ic_delete_wifi_task` →
  `pp_delete_task` posts signal 15 and waits on `s_pp_task_del_sem` with `portMAX_DELAY`
  (+0x84..+0x90). If that wait is aborted (`xTaskAbortDelay`, in domain), it deletes the semaphore,
  zeroes `s_pp_task_del_sem` (+0x6c..+0x76) and returns 0. The deinit then completes (state 1) while
  the old ppTask may still be alive. (When it later takes signal 15, ppTask +0xd4..+0xe4 skips the
  give because the pointer is zero, then deletes `s_wifi_queue`, clears `pp_task_hdl` and deletes
  itself: no UB.) Such a surviving ppTask never holds a live connect frame when a writer runs:
  - It ran the deinit handler after every earlier connect had returned (FIFO, above).
  - After that handler no connect can start on it: the state is 4, 1 or 2, so both
    `esp_wifi_connect_internal` (inline) and `ieee80211_ioctl` (posted) refuse.
  - It cannot outlive the next init: `wifi_init_in_caller_task` calls `ic_create_wifi_task` →
    `pp_create_task`, which finds `pp_task_hdl` ≠ 0 and deletes that task (+0x30..+0x5a, slot 152)
    before it creates the new queue and ppTask. That is after `wifi_menuconfig_init` but before
    `wifi_init_process` is posted and before state 3.

  So the old task is idle with respect to `wifi_connect_process` while the memset runs, and gone
  before `wifi_init_process` or any later connect runs. No UB window is needed here.

**Corollary P1 (one ppTask).** While a `wifi_connect_process` frame is live, exactly one ppTask
instance exists. The frame starts in a state-3 epoch, whose init deleted any survivor of the
previous deinit (`pp_create_task`) before state 3. The current ppTask can leave a survivor only
after its own deinit handler, which runs after the frame has returned. So a function that runs
only on ppTask cannot run concurrently with W. It can run during W only nested inside it, i.e.
through application code in W.

The supporting facts for P1:

- `pp_task_hdl` is stored by three functions:
  - `pp_create_task`, through the task-create slot, and zeroed on its failure path;
  - `ppTask` +0xfc, just before deleting itself;
  - `pp_delete_task_manually` +0x1e, after deleting that task.
- `pp_create_task`'s only caller is `ic_create_wifi_task`, whose only caller is
  `wifi_init_in_caller_task` +0x8c.

## 4. Inline application code inside W

- **`wifi_log` with a2 = 4** (0xd0, and `wifi_check_and_handle_rmac_timer_pending` +0x22).
  `wifi_log` reaches the OS adapter's log slots only if `level ≤ g_log_level` (+0x38..+0x42,
  `bltu g_log_level, a2`). `g_log_level` has one store relocation, in
  `esp_wifi_internal_set_log_level` (esp_private), which ESP-IDF calls from `esp_wifi_init` with
  `WIFI_LOG_INFO` (3) under the default `CONFIG_LOG_MAXIMUM_LEVEL`
  (log-reentry/README.md on claude/n80-loghook 91027c3a; COORDINATOR-NOTES "2026-12-21 rulings:
  log-hook re-entry cases"). So no hook runs.
- **OS-adapter timer slots on `g_ic`+700** (default C3 adapter, `esp_wifi/esp32c3/esp_adapter.c`):
  224 `timer_arm_wrapper` → `ets_timer_arm`; 228/232/236 `esp_coex_common_timer_{disarm,done,setfn}_wrapper`
  → `ets_timer_{disarm,done,setfn}` (`esp_coex/esp32c3/esp_coex_adapter.c`;
  `esp_timer/src/ets_timer_legacy.c`). Their closures are `esp_timer_stop`, `esp_timer_delete`,
  `esp_timer_start_once` and `esp_timer_create` (`esp_timer/src/esp_timer.c`). These take
  `timer_list_lock` (a spinlock critical section), insert or remove list entries and program the
  alarm. None calls an `ESP_LOGx`, an event post or a registered callback. Timer callbacks run later
  on the esp_timer task (`dispatch_method = ESP_TIMER_TASK`), never inline. Heap hooks are off
  (`CONFIG_HEAP_USE_HOOKS` default n).
- **[P-abort] The one inline callback point.** `ets_timer_setfn` (slot 236) calls
  `esp_timer_create`, which calls `heap_caps_calloc` (esp_timer.c:113). If that allocation fails
  (in domain), `heap_caps_alloc_failed` calls the application's
  `heap_caps_register_failed_alloc_callback` hook inline (heap_caps.c:49..53). After the hook
  returns, `esp_timer_create` returns `ESP_ERR_NO_MEM`, and `ESP_ERROR_CHECK` in `ets_timer_setfn`
  (ets_timer_legacy.c:58) calls `_esp_error_check_failed` → `abort()` under the default assertion
  level (esp_err.h:114..121, esp_err.c:35..38). If the hook does not return, W never completes. In
  neither case does control come back to 0xf0.
  - This is not the "faults first" pattern of the 2026-12-18 ruling. No value at the site is argued
    away, and the abort is in ESP-IDF code behind the OS-adapter slot, not in the graded body.
  - Still, it is an "execution ends before the site" argument. If the reviewer or coordinator wants
    it graded, the residual is one case: failed `esp_timer_create` allocation inside
    `wifi_set_rmac_timer` with a hook that calls Wi-Fi APIs, terminal outcome = abort.
  - Independently of the abort, the hook could reach a writer only through `esp_wifi_init`, which
    needs state 1, i.e. a nested `esp_wifi_stop` + `esp_wifi_deinit` on ppTask first. That
    deinit's `pp_delete_task` waits for ppTask itself and returns only if the wait is aborted. The
    nested `esp_wifi_init` then runs `wifi_menuconfig_init`, and its `pp_create_task` finds
    `pp_task_hdl` = the current ppTask and deletes it (`vTaskDelete` of the running task does not
    return). So that route cannot return to 0xf0 either.

Interrupt handlers do not reach either writer: their only roots are `esp_wifi_init_internal`
(application task, from ESP-IDF `esp_wifi_init`) and the IPC handler `wifi_init_process`.

## 5. Conclusion

Given §2's writer set, the taken arm at 0xf6 needs one of the following:

- `wifi_init_process` or `wifi_menuconfig_init` running while a `wifi_connect_process` frame is live
  between 0x34 and 0xf0. Lemma E excludes this outside the 12-20 window.
- One of them running inline inside W, which only the failed-allocation hook can do, and
  **[P-abort]** shows control never returns to 0xf0 after it.

So 0xf6 taken is infeasible in domain, subject to the reviewer accepting **[P-abort]**.

## Reproduce

From the repository root, with ESP-IDF v6.1.1 sourced (listings are not committed):

```sh
A=$IDF_PATH/components/esp_wifi/lib/esp32c3/libnet80211.a        # sha256 ce1d11b7…1290
D=$(mktemp -d); (cd $D && ar x $A ieee80211_ioctl.o ieee80211_api.o ieee80211_debug.o)
riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=wifi_connect_process $D/ieee80211_ioctl.o
for f in wifi_check_and_handle_rmac_timer_pending wifi_set_rmac_timer wifi_init_process \
         wifi_menuconfig_init; do riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=$f $A; done
for f in esp_wifi_init_internal esp_wifi_deinit_internal esp_wifi_connect_internal wifi_log; do
  riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=$f $D/ieee80211_api.o $D/ieee80211_debug.o; done
riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=ieee80211_ioctl $A
riscv32-esp-elf-objdump -s -j .data.s_wifi_init_state $D/ieee80211_api.o
P=$IDF_PATH/components/esp_wifi/lib/esp32c3/libpp.a
for f in pp_delete_task pp_create_task pp_post ppTask; do riscv32-esp-elf-objdump -dr --no-show-raw-insn --disassemble=$f $P; done
# census (globals/README.md "Commands" for the listing layout; run_n = libnet80211 + esp32c3.rom.ld)
G=evidence/c3-snowball-08/libnet80211/globals
python3 -B $G/globflow.py --lst lst --archives $A --rom-ld $IDF_PATH/components/esp_rom/esp32c3/ld/esp32c3.rom.ld \
  --target g_wifi_menuconfig:97-97 [--no-anchors | --no-interproc]
# ROM scan and call-graph roots (this directory)
python3 -B romscan.py lst/rom_rev0.s lst/rom_rev3.s lst/rom_rev101.s
python3 -B cg.py lst anc wifi_menuconfig_init wifi_init_process
python3 -B mcuse.py lst/*libcore.a.s lst/*libespnow.a.s lst/*libpp.a.s
```

## Effect

With the site approved, 0xfc and 0x104 still keep `wifi_connect_process` partial; see the README.
