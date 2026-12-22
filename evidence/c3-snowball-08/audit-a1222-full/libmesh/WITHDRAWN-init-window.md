<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Class A entries withdrawn: the esp_wifi_init window (coordinator ruling 2026-12-22)

Author: a1222-scmesh, 2026-12-22.

**Ruling.** The esp_wifi_init window is in domain under the 12-18 pre-init ruling. `wifi_init.c`
calls `esp_wifi_set_log_level()` (line 460, which stores the Kconfig level, 3 by default, in
`g_log_level`) before `esp_wifi_init_internal()` registers the OS adapter. A public call made
concurrently in that window therefore sees a non-zero log level with `g_osi_funcs_p` NULL.
`tools/infeasible_sites.json` entries that this contradicts are withdrawn. The ruling names
`esp_mesh_set_attempts` 0x26 and `esp_mesh_flush_upstream_packets` 0x3c, "and any others found".

**Sweep.** Every class A entry of a public libmesh body (`w5x_caller_args.json` "public") was checked:
101 entries. For 12, the site lies in the entry block, behind only an argument NULL test, the
`g_log_level > 2` test and the `g_osi_funcs_p` load, with no call and no other global read before it.
So a NULL argument during the window reaches the NULL-adapter arm. The audit's mesh1 fork traced the
thirteenth, `esp_mesh_flush_upstream_packets` 0x3c, through the upstream-queue handle, which is NULL
in `.bss` before init.

Withdrawn (the old records are kept in `withdrawn-init-window.json`):

| Body | Site | Graded (before) | Ledger effect |
|---|---|---|---|
| esp_mesh_flush_upstream_packets | 0x3c | two-way | none |
| esp_mesh_set_attempts | 0x26 | two-way | none |
| esp_mesh_get_attempts, esp_mesh_get_beacon_interval, esp_mesh_get_config, esp_mesh_get_group_list, esp_mesh_get_id, esp_mesh_get_parent_bssid, esp_mesh_get_router, esp_mesh_get_switch_parent_paras, esp_mesh_set_ap_password, esp_mesh_set_switch_parent_paras | 0x26 | two-way | none (all partial) |
| esp_mesh_set_router | 0x26 | one-way | stays partial; the site is now unproven (an in-domain twin would witness it) |

Every two-way site among these already had a graded witness for the NULL arm, so no branch count
changes.

**Not examined.** The other 89 class A entries of public libmesh bodies read other state before
the site: `g_is_mesh_started`, mesh anchors, mutexes or calls. Whether the window reaches them
depends on that state's pre-init value. 58 of them are one-way; two are in a strong body
(`esp_mesh_flush_upstream_packets` 0xd8 and 0x15e). The audit found that 0xaa needs the upstream-queue
handle, which exists only after init. These 89 are listed in `init-window-unexamined.json` for a
follow-up sweep. libsmartconfig's class A entries are scoped to bodies that no public API reaches by
direct call, per their own proof text.
