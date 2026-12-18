<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# C3 snowball 07, batch 4: per-arm domain notes (libpp strength)

These notes follow the coordinator's rulings of 2026-12-18:
- every counted arm is reached by an in-domain case;
- callee returns: values the real callee can return, including resource exhaustion and
  deinit/concurrency races;
- globals: values some in-domain writer stores, with the writer named;
- arguments: what real callers pass.

The domain sentence is the class A one: after `esp_wifi_init()` has returned `ESP_OK` with the
default OS adapter, and the call containing the site was entered after that return.

Callers come from `../reloc-graph.json` (`reloc_graph.py`). "ROM table" means a body is stored by
`wdev_funcs_init` into the patch table that mask-ROM code calls through. Where it is, the ROM
callers (rev0, rev3 and rev101 ELFs) are part of the argument domain. None of the four bodies below
is in that table.

Sites are retail offsets. "Case" refers to the wave31/wave42 family cases in `oracle/rv32/case_families/`.
`read_seq` is the opt-in per-read sequence added to `verify.py` in this batch (`READ_SEQ_TARGETS`).

## hal_init (hal_mac.o), 2/2

- Callers: `ic_set_interrupt_handler`; no arguments.
- 0x2a: the MAC-ready poll on 0x60033d14 bit 0. Bit set on the first poll: every case. Bit clear and
  then set: the `read_seq` case. Both are hardware states; the bit sets after the MAC reset.
- 0x80: the fixed four-pass loop over the RX policies (s1 runs 0..4). Both arms are taken on every
  run.

## hal_deinit (hal_mac.o), 1/1

- Callers: `ic_clear_interrupt_handler`; no arguments.
- 0x6c: the same MAC-ready poll on 0x60033d14 bit 0. Set at once: every case. Clear, then set: the
  `read_seq` case (hardware).

## hal_mac_deinit (hal_mac.o), 1/1

- Callers: `ic_mac_deinit`; no arguments.
- 0x2e: the busy poll on 0x60033ca0 & 0x6000. Idle at once: every case. Busy once, then idle: the
  `read_seq` case (hardware).

## pm_allow_tx (pm.o): stays partial, 5/6 (0x38 open)

- Callers: `ppProcessWaitingQueue` only, a flash caller. Mask ROM has its own `pm_allow_tx`
  (`esp32c3.rom.ld`: 0x4000181c), which ROM code calls directly instead of this copy. a0 is
  compared for equality with `g_pm+2` (`snez`), and no branch depends on a0.
- 0x18 `g_mesh_is_started` (0/1): written by `esp_mesh_start` and `esp_mesh_stop` (libmesh). Both
  values are in domain.
- 0x22 `g_mesh_is_root` (0/1): written by `mesh_set_type`, `mesh_set_parent`,
  `mesh_nwk_task_main`, `mesh_nwk_manual_networking`, `esp_mesh_parent_reselect`,
  `esp_mesh_clear_parent` and `mesh_parent_select_done`, with `esp_mesh_init` clearing it. Source:
  the reviewer's store scan, `infeasible-review-05` `stores-g_mesh_is_root.txt`.
- 0x2c `g_mesh_init_ps_type` (0 or not): written by `esp_mesh_start` through
  `esp_wifi_get_ps(&g_mesh_init_ps_type)`, giving the Wi-Fi PS type at mesh start (0, 1 or 2; the
  default is 1), and cleared by `esp_mesh_stop`. Its address is also published in
  `g_mesh_init_ps_type_ptr` by `net80211_data_ptr_init`; no archive code reads that pointer.
- 0x30 and 0x4a, `g_pm+1` (0 or not): written by `pm_set_state` (`sb s0,1(s1)`; its argument is the
  new state) and cleared by `pm_attach`'s memset.
- 0x38 `g_mesh_is_root` re-read: 0 at 0x1e and 1 at 0x32. A writer preempting the reader is
  concurrency, which is in domain (coordinator, 2026-12-18). **Unresolved: whether the reader can
  run at a lower priority than `mesh_nwk_task_main`.** Until that is established, the `read_seq`
  case carries the label "unresolved: reader priority vs nwk task not established" and does not
  count. The C3 has one core, so the writer must preempt the reader (nothing between 0x1e and 0x32
  blocks).
  - `mesh_nwk_task_main` runs at priority 15 (`li a4,15` at its task creation in `mesh_parent.o`).
    The Wi-Fi task runs at 23.
  - The reader is reached from `ppProcessWaitingQueue`, which is called by `ppMapTxQueue` (from
    `ppTxPkt`, in the sender's context), `ppDisableQueue`, `pm_stop`,
    `pm_tx_null_data_done_process` and `ppProcessWaitQ`. `ppTxPkt` takes no interrupt-disable or
    lock around `ppMapTxQueue`. Whether its callers (`ic_tx_pkt`, `ieee80211_output_*`) hold one,
    and which tasks at priority 15 or below reach it, is open.
  - Settling it needs the execution context of every reader path and the priority of every writer
    path, including `esp_mesh_set_type` from application tasks.
  - **Findings, 2026-12-18 (later the same day): the reader does not run below the network task.**
    - Data and raw TX reach `ppTxPkt` only through the Wi-Fi task: `esp_wifi_internal_tx`,
      `esp_wifi_internal_tx_by_ref`, `esp_wifi_mesh_tx` and `ieee80211_output` call
      `ieee80211_output_do`, which calls `ieee80211_post_hmac_tx`. That function calls `pp_post`
      (queue to the Wi-Fi task); `esp_wifi_80211_tx` does the same.
    - `ieee80211_output_process`, `ieee80211_output_raw_process` and `ieee80211_output_pending_eb`
      are the handlers that run there.
    - The management `ic_tx_pkt` callers are net80211 state-machine, timer and RX handlers. The
      other `ppProcessWaitingQueue` callers (`ppDisableQueue`, `pm_stop`,
      `pm_tx_null_data_done_process`, `ppProcessWaitQ`) are pp-internal.
    - So `pm_allow_tx` runs in the Wi-Fi task at priority 23, and `mesh_nwk_task_main` (15) cannot
      preempt it.
    - The public mesh APIs write `g_mesh_is_root` in the caller's task (`esp_mesh_set_type`,
      `esp_mesh_set_parent`) only when the mesh network is not initialised or not running
      (`esp_mesh_is_nwk_inited`, `esp_mesh_is_nwk_running`); while it runs, they post to the
      network task (`mesh_set_io_process`).
    - That makes 0x38's other arm a candidate for an infeasibility proof rather than a case. The
      proof still needs to show that `g_mesh_is_started` (0x18) cannot be 1 while the network task
      is not running, and to cover every reader path.

## pp_create_task (pp.o), 8/8

- Callers: `ic_create_wifi_task`, from `wifi_init_in_caller_task` (libnet80211, inside
  `esp_wifi_init`). It is not in the ROM table, and ROM has no copy. It creates the Wi-Fi task with
  ROM's `ppTask`: `esp32c3.rom.ld` assigns `ppTask = 0x40001720`, which takes precedence over the
  archive's definition. The priority is the adapter's maximum task priority minus 2 (23).
- Writers of `s_wifi_queue`, a ROM-reserved word at 0x3fcdf92c:
  - `pp_create_task` (0x9a, 0xf6) and `pp_delete_task_manually` (0x3a), from the reviewer's store
    scan over every C3 archive;
  - archive `ppTask` (`.wifi0iram.8` 0x104);
  - mask-ROM `ppTask`'s exit tail in all three revisions: rev0 0x4003fda8, rev3 0x4004086a, rev101
    0x40042dec.
- The ROM exit tail gives `s_pp_task_del_sem` first, which is what `pp_delete_task` waits on, so
  `esp_wifi_deinit` can return while the tail is still to run. The tail then deletes the queue and
  clears `s_wifi_queue` and `pp_task_hdl`, in this order:
  - rev0 and rev3: `s_wifi_queue`, then `pp_task_hdl`;
  - **rev101: `pp_task_hdl`, then `s_wifi_queue`.**
- 0x36, `pp_task_hdl` non-zero at entry: the old task has not finished its tail when the next
  `esp_wifi_init` starts. This is in domain: `esp_wifi_deinit` has returned, and a caller at priority
  23 or above runs before the old task. `pp_create_task` then deletes the old task at 0x5a.
- 0x64, `s_wifi_queue` non-zero at entry: the same window. The old queue is deleted at 0x88.
- 0x9e (queue wrapper NULL), 0xca (the wrapper's `xQueueCreate` handle NULL:
  `esp_adapter.c` `wifi_create_queue` stores it unchecked), 0x11e (semaphore creation fails) and
  0x168 (task creation does not return pdPASS): resource exhaustion, in domain.
- 0xfe, `s_pp_task_create_sem` non-zero on the cleanup path: set at 0x11a when the semaphore was
  created, zero when it was not.
- 0xea, `s_wifi_queue` re-read on the cleanup path after the store at 0x9a:
  - non-zero: the cleanup paths above.
  - **zero (the `read_seq` case):** rev101 only. The old task clears `pp_task_hdl` and is
    time-sliced out (`configUSE_TIME_SLICING` 1) by a caller at the same priority (23) that has
    returned from `esp_wifi_deinit` and is in `esp_wifi_init`. That caller sees no old task (no
    delete at 0x5a), stores the new queue at 0x9a, and fails a creation; the old task's next store
    clears `s_wifi_queue` before the re-read at 0xe6.
  - In rev0 and rev3 the arm is infeasible. While the old task still has `s_wifi_queue` to clear,
    `pp_task_hdl` is still set, and 0x5a deletes the old task before 0x9a.
  - Concurrency is in domain (ruling 1), and rev101 is a C3 revision in the field.

## pm_coex_tbtt_process

- **0x88 taken, 0x104 taken (`g_pm+542` != 0 on entry): in domain, by a race.**
  - **Writers of +542:** `pm_off_channel` stores 1 at 0x5a and 0 at 0xcc. Every path from 0x5a
    reaches 0xcc, so the flag is 1 only while `pm_off_channel` runs. `pm_start` 0x21a and
    `pm_attach`'s `memset` store 0.
  - **`pm_off_channel` can run in the `esp_timer` task.** `cnx_start_obss_scan` registers
    `cnx_obss_scan_timeout` through OS-adapter slot 236 (`_timer_setfn`). In ESP-IDF v6.1.1 that
    slot is `esp_coex_common_timer_setfn_wrapper` → `ets_timer_setfn`
    (`components/esp_timer/src/ets_timer_legacy.c`, `dispatch_method = ESP_TIMER_TASK`).
    - The callback's direct calls reach the store with no task check:
      `cnx_obss_scan_timeout` → `cnx_obss_scan` → `scan_start` → `scan_pm_offchan` →
      `pm_offchan_ready_or_defer` → `pm_off_channel`.
    - On that path `started` (+14) is non-zero (checked at `pm_off_channel` 0x44), and
      `on_channel` (+15) stays 1 until 0xc8.
  - **Priorities:** `pp_create_task` creates `ppTask` at `_task_get_max_priority() - 2`
    (0x148 `addi a4,a0,-2`), which is 23. The `esp_timer` task runs at `ESP_TASK_TIMER_PRIO` =
    `ESP_TASK_PRIO_MAX - 3` (`components/esp_system/include/esp_task.h`), which is 22.
  - **The race:** the ESP32-C3 has one core. A TBTT event posted while the timer task is between
    0x5a and 0xcc (which includes the calls to `pm_dream`, `pm_send_nullfunc` and `pm_wake_up`)
    lets `ppTask` preempt it. `ppTask` then runs ROM `ppTask` → `pp_wdev_funcs`+560
    (`pm_on_tbtt`) → +632 (`pm_tbtt_process`) → `pm_coex_tbtt_process` and sees +542 = 1 with
    +14 and +15 set.
  - Concurrency races are in domain (ruling 1).
  - **Assumes default task priorities** (coordinator ruling on priority-dependent arguments, under the
    pinned default sdkconfig): `configMAX_PRIORITIES` 25, `ppTask` 23, `esp_timer` 22, BT controller
    23. The race needs the timer task to be preemptible by `ppTask`, that is 22 < 23.
- **0x68 not-taken (`on_channel` = 0 at the re-read): in domain, by a race.**
  - **The window:** 0x46 tests `on_channel` (+15) ≠ 0. The path then calls
    `pm_coex_schm_overall_period_get` (0x48), which calls the coex getters through adapter slots
    444/468.
  - **Blocking:** with software coex enabled (an application using BLE plus Wi-Fi, in domain), the
    getters take `coex_schm_lock`. The adapter's `coex_schm_interval_get_wrapper` and
    `coex_schm_curr_period_get_wrapper` call libcoexist `coex_schm_interval_get` and
    `coex_schm_curr_period_get`, and each calls `coex_schm_lock` at its entry (+0x6).
    - Retail binds `coex_schm_lock` to ROM (`rom.ld`, 0x400018e8). The ROM body loads
      `g_coa_funcs_p`+24 and calls it with `a1` = -1 (rev0 0x4004567a–0x4004567e, rev3
      0x40045ea6–0x40045eaa, rev101 0x40047a66–0x40047a6c). The flash copy does the same at
      0x18–0x1e.
    - `g_coa_funcs_p`+24 is `_semphr_take` = `esp_coex_common_semphr_take_wrapper`
      (`components/esp_coex/esp32c3/esp_coex_adapter.c`). For `block_time_tick` =
      `OSI_FUNCS_TIME_BLOCKING` (0xffffffff) it calls `xSemaphoreTake(semphr, portMAX_DELAY)`.
    - So `ppTask` can block there while another task holds the coex schedule lock, or have the wait
      aborted (`xTaskAbortDelay`); either way +15 can change before 0x60.
  - **The writer:** meanwhile the `esp_timer` task (priority 22) may run `cnx_obss_scan_timeout` →
    `cnx_obss_scan` → `scan_start` → `scan_pm_offchan` → `pm_offchan_ready_or_defer` →
    `pm_off_channel`. With `started` set it clears +15 at 0xc8.
  - **The re-read:** 0x60 then reads 0 and 0x68 falls through to 0x6a. Modelled by a `read_seq`
    case: +15 reads 1, then 0.
  - **Assumes default task priorities** (`configMAX_PRIORITIES` 25, `ppTask` 23, `esp_timer` 22,
    BT controller 23) and a coex build (`CONFIG_ESP_COEX_SW_COEXIST_ENABLE`, default y when Wi-Fi and BT are both enabled; `CONFIG_SW_COEXIST_ENABLE` is its renamed alias). Without
    coex the getter wrappers return without the lock, and this arm is not reachable this way.
