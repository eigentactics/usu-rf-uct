<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# wifi_connect_process 0xf6: g_wifi_menuconfig+97 census and window analysis (NOT infeasible: in-domain race arm)

Author: n80-proofs2 (claude/n80-proofs2), 2026-12-21. **Status: the infeasibility claim was rejected by
review 62, and 0xf6 is reclassified as an in-domain race arm (analysis debt; see §3 and §5).** Sections 1, 2
and 4 stand as census material: the writer set, the ROM and other-archive triage, and the window's inline-code
analysis. Review 62 confirmed them independently, including an anchor mutation control. **[P-abort]** was accepted by
the coordinator (2026-12-21 rulings: n80-proofs2 questions).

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

**Why the writers can overlap the window (review 62).** A proof would need every writer run to be
ordered after any live `wifi_connect_process` frame. That fails in domain:

- An aborted wait in `ieee80211_ioctl` returns 0 (`ESP_OK`), not an error. s1 is the
  `wifi_api_lock()` result (0), and the post path does not rewrite it when the take fails. So
  `esp_wifi_deinit` can complete (state 1) although its handler never ran on ppTask, and the old
  ppTask can still be inside a connect frame. This draft's earlier Lemma E assumed the opposite.
- `pp_delete_task`'s wait can also be aborted. It then calls `vTaskDelay(1)` (slot 156), deletes
  `s_pp_task_del_sem`, zeroes it and returns 0, so the old ppTask survives.
- The next `esp_wifi_init` runs `wifi_menuconfig_init` (the memset) before `pp_create_task`.
  `pp_create_task` sees the old handle and logs a WARNING at +0x46 before deleting the old task.
  That log can run the application's hook, and so can other blocking points between the memset
  and the deletion. While the init caller is blocked there, the surviving ppTask can resume at
  0xf0, read 0 and take 0xf6.
- No UB precedes the site. The freed request blocks and the deleted semaphore are not touched
  before it, so neither the 12-20 window nor any other applies.

Review 62's other corrections:

- A surviving ppTask keeps processing queued messages after signal 15 (the slot-120 loop at ppTask
  +0xc2..+0xd2).
- It may give `s_pp_task_del_sem` after the deleting task has deleted it. Its load (+0xd8) and
  give (+0xe4) can interleave with the delete (+0x72) and the zeroing (+0x76).
- `pp_create_task`'s re-read of the handle can race the survivor's own exit.

So the earlier claim "no UB window is needed" is not accurate. None of this rescues the
infeasibility claim.

**Corollary P1 (one ppTask running handlers), kept for PROOF-wcp-gic116.md and
PROOF-sta_rx_eapol.md.** At no time do two ppTask instances run Wi-Fi handlers concurrently.

- A ppTask is created only by `pp_create_task`, whose only caller chain is `ic_create_wifi_task` ←
  `wifi_init_in_caller_task` +0x8c. Before creating, it deletes the task registered in
  `pp_task_hdl` (+0x30..+0x5a, slot 152).
- `pp_task_hdl` is stored by three functions:
  - `pp_create_task`, through the task-create slot, and zeroed on its failure path;
  - `ppTask` +0xfc, after its last handler and before deleting itself; only queue and handle
    cleanup follows. `ppTask` is ROM-bound, so retail runs the ROM body: the same store is ROM
    `ppTask` +0x11a (rev3 0x40040872, `pp_task_hdl = 0` before the task-delete slot 152); +0xfc is
    the flash copy (pointsto/recheck/README.md);
  - `pp_delete_task_manually`, after deleting the task.
- If the survivor exits between `pp_create_task`'s check and its re-read, the re-read sees 0 and
  the call deletes the caller (review 62). No second ppTask then exists either.

So a function that runs only on ppTask runs during a ppTask window only nested inside it. This
statement does not depend on the deinit ordering that review 62 refuted, and review 62 noted that it
still holds in its trace. It does not cover writers that run in an application task, as the init
writers here do.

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

0xf6 taken is reachable in domain. The init-time writers (`wifi_menuconfig_init` in the
`esp_wifi_init` caller's task, and the re-init's `wifi_init_process`) can run while a surviving
ppTask is between 0x34 and 0xf0, after aborted waits in `esp_wifi_deinit`. Review 62 gives the trace.

**Disposition: analysis debt (in-domain race arm).** A terminal-outcome case is not buildable in
the per-body oracle. The arm needs three application tasks, `xTaskAbortDelay` on two waits, a
blocking log hook (or another blocking point) between the memset and `pp_create_task`, and a
surviving ppTask scheduled at 0xf0. A board run would need a race harness that drives the public
APIs with those priorities; nothing in the current rig does this.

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

0xf6 stays one-way; `wifi_connect_process` stays partial. The site is analysis debt (in-domain race arm), not a proof candidate.
