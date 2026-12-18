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
