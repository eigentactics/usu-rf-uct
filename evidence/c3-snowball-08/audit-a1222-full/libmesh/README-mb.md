<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Audit A-1222-full, libmesh group M-B: per-case labels and in-domain twins

Author: a1222-scmesh fork M-B (claude/a1222-scmesh-mb), 2026-12-22. Bodies: the audit's libmesh WRONG
entries `esp_mesh_flush_upstream_packets`, `esp_mesh_ps_duty_cycle_get_process`, `mesh_get_tx_pending`,
`mesh_nwk_process_no_parent`, `mesh_print_txQ_waiting`, `mesh_ps_control_get_min_duty` and
`print_txupQ_pending`. Starting point: claude/a1222-fix (its libmesh screens already label `g_log_level`
outside 0..7, with twins clamped to 7, and a NULL adapter in non-public bodies).

No screen code changed. Every change is an entry in `oracle/rv32/domain_overrides.json` (index plus case
digest, fail-closed): a beyond-domain label with its reason, in-domain twins (`twins`, each with a `why`),
or twins only (`"label": false`). Other libmesh bodies are unaffected.

## What changed, per body

| Body | Labelled | Twins | Arms the twins witness in domain |
|---|---:|---:|---|
| `mesh_nwk_process_no_parent` | 4 | 4 | 0x2e→0x6e, 0xa2→0xd4, 0xb6→0xd4, 0xb0→0xec, 0x1c→0x1e (before: only `g_mesh_ie.assoc` 0x28/0xba, `allow_channel_switch` 6, `allow_router_switch` 0xff, channel 0x80) |
| `print_txupQ_pending` | 0 (already labelled: NULL adapter) | 3 | 0x20→0x84 (a0 = 0 with the call sites' a2 2024/567), 0x1c0→0x2da (sequence wrap) with the adapter installed |
| `esp_mesh_ps_duty_cycle_get_process` | 4 | 1 | 0x98→0x9a with `g_mesh_is_root` = 1 (was 0x38). Cases with a0 = a1 = NULL are labelled: no sender passes both (proof) |
| `mesh_get_tx_pending` | 4 (log) | 8 | every queue-handle arm with heap-like handles (synthetic 0x40000, 0xffff, 0x12093d25, … replaced; NULL handles kept); log arms at level 3 |
| `mesh_print_txQ_waiting` | 1 (log) | 5 | the six handle arms and 0xba→0xbc with heap-like handles, level 3 |
| `esp_mesh_flush_upstream_packets` | 3 (log) | 6 | handle arms with heap-like handles; 0x3c→0x74 in the esp_wifi_init window (level 3, adapter NULL, handles zero) |
| `mesh_ps_control_get_min_duty` | 0 | 0 | 0x112→0x116 already has a1222-fix's level-7 twin |

## Regrade (build host, nice 15, `ulimit -v` 12 GB; the 7 keys; pools and tables as a1222-fix)

All 7 accepted. Before = a1222-fix's integrated regrade.

| Body | Before | After | One-way now | Approved entries for them | Strong once |
|---|---|---|---|---|---|
| `esp_mesh_flush_upstream_packets` | 9/15 | 9/15 | 0x42, 0xb0, 0xd8, 0xde, 0x15e, 0x164 | all | now (0x3c's entry is withdrawn by the coordinator lane; 0x3c is two-way) |
| `esp_mesh_ps_duty_cycle_get_process` | 10/13 | **9/13** | 0x2a, 0x36, 0x48, 0x4e | 0x48, 0x4e | `PROOF-esp_mesh_ps_duty_cycle_get_process-args.md` approved (0x2a, 0x36) |
| `mesh_get_tx_pending` | 12/24 | 12/24 | 12 class A/B sites | all | now |
| `mesh_nwk_process_no_parent` | 7/9 | 7/9 | 0x3a, 0x40 | all | now |
| `mesh_print_txQ_waiting` | 8/10 | 8/10 | 0x30, 0x36 | all | now |
| `mesh_ps_control_get_min_duty` | 17/19 | 17/19 | 0x11e, 0x124 | all | after the duty-field debt below |
| `print_txupQ_pending` | 6/16 | **8/16** | 8 class A/B sites | all | now (was lowered from strong by a1222-mesh only for the two arms twinned here) |

## Findings and debt

- **Deinit race (audit "not checked").** `mesh_tx_task_deinit` clears `mesh_tx_task`+24 (`memset(&entry, 0, 12)`
  over the two 24-byte entries from `.LANCHOR4` = `.bss.mesh_tx_task`, +0xee..+0xfe). It runs from
  `esp_mesh_tx_task_deinit` (esp_mesh_stop/deinit) on another task, and `esp_mesh_flush_upstream_packets`'
  drain loop re-reads the word without a lock (+0x142). So the hook-audit's zeroing of that word during
  the loop (cases 15/16) models a reachable concurrent stop: the 0x144→0x146 re-read arm is in domain.
- **Joint state (flag, not decided).** a1222-fix's log twin of case 13 (level 7, adapter NULL,
  `mesh_tx_task`+24 = 2) is the only witness of 0xaa→0x74. A non-NULL tx handle exists only after mesh
  init, which needs the adapter, so that state is not producible; 0xaa keeps its approved class A entry,
  so strength is unaffected, but the both-ways count is one too high (DOUBT B kind). The same twins pair
  level 7 with a NULL adapter, which needs a non-default `CONFIG_LOG_MAXIMUM_LEVEL` in the init window.
- **`mesh_ps_control_get_min_duty` duty fields (debt, DOUBT).** The per-child duty words the body reads
  (`mesh_ps_control`+36+4i: byte 0 duty, bit 10 valid) do not line up with `mesh_child_set_ps_duty`'s stores
  (+34+4i, +35+4i, bit 0 of +37+4i); the writer of the read layout was not found. The fixture values
  (0xd9, 0xff, 0xbe, 0x80, …) are unchecked. Needs a struct-layout/points-to pass.
- **`esp_mesh_ps_duty_cycle_get_process` a0/a1 arms.** Other arms reached with only one of a0/a1 NULL stay
  counted; the a0 = a1 = NULL ones go (proof above).
- **Heap-like handles.** Twins use DRAM-heap values (0x3fc9a0c0 + 0x100·k). Each body only NULL-tests a
  handle and passes it to the adapter stub, so any non-NULL value takes the same path; the synthetic
  originals are kept (not labelled) except where another field was already out of domain.

## Proof for review

- `PROOF-esp_mesh_ps_duty_cycle_get_process-args.md`
