<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# Audit A-1222-full, libmesh lane A: esp_mesh_nvs_operate, mesh_get_subnet_nodes_list, mesh_parse_conflict_roots_ie, mesh_send_process_flag, esp_mesh_lookup_route

Author: a1222-scmesh-ma (claude/a1222-scmesh-ma), 2026-12-22. Rulings applied: coordinator notes "2026-12-22
rulings: audit A-1222-full" (screens check pointer-argument fields and OS-adapter results; deterministic
callees use retail's values). Built on the a1222-fix screens (g_log_level 0..7, NULL adapter for non-public
bodies, g_mesh_ext_cfg+189 0..10, message fields).

## Screen changes (`oracle/rv32/targets.py` `_w5x_stub_domain`, data-driven)

1. **Closed result sets** (`oracle/rv32/w5x_result_sets.json`, "callees"): for callees whose generated set
   (`w5x_stub_returns.json`) is open, checked for every body `w5x_stub_callers.json` lists as using the result:
   - `esp_mesh_get_child_idx`: {-1, 0..9} (10-entry scan, index sign-extended from a byte). It is called in a
     loop by some bodies and is coupled, so no twin: an out-of-set result only labels.
   - `mesh_is_new_root_invalid`: {0, 1} (its own an instruction of kind li/an instruction of kind li and `zext.b(ieee80211_is_mesh_roots_valid() ^ 1)`,
     whose callee returns only 0 or 1).
2. **OS-adapter NVS results** (same file, "osi_slots"/"osi_bodies"): `_nvs_commit`/`_nvs_set_blob`/`_nvs_get_blob`
   (offsets 300/304/308 = `nvs_commit`/`nvs_set_blob`/`nvs_get_blob` in the C3 adapter) return an esp_err_t:
   the admitted set is a superset (ESP_OK, ESP_FAIL, 0x101..0x10f, 0x1100..0x111f, 0x6000..0x601f).
   Census: in all 15 `libmesh.a` members, the only `.text` loads of offset 300/304/308 from a non-sp register
   are `esp_mesh_nvs_operate`'s (from `g_osi_funcs_p`), so only that body is listed.
3. **`g_mesh_topology` ∈ {0, 1}** (`w5x_global_overrides.json`): defined in libnet80211 `.bss`; the only stores
   in the 17 archives are `esp_mesh_init` (an instruction of kind sw) and `esp_mesh_set_topology` (an instruction of kind sw after a branch when 1 < (unsigned) a0);
   the one address escape (`net80211_data_ptr_init` → the ROM's `g_mesh_topology_ptr`) is only read by ROM
   (`ieee80211_encap_esfbuf`; one reference in each of the rev0/rev3/rev101 C3 ROM ELFs). Census by every
   relocation type with addends (164 `lw`, 2 `sw`, 1 `mv` = the escape). Twins clamp to 1, as for the other
   A-1222 rule fields. 77 libmesh bodies load it.
4. **Argument rules** (`w5x_msg_fields.json`): "nonnull" a0/a1/a2 of `mesh_get_subnet_nodes_list`, a0/a2 of
   `mesh_parse_conflict_roots_ie`, a0 of `mesh_send_process_flag`; new rule kinds "nonzero" (a field of argument
   memory: ctx->data) and "mask" (an argument that must have one of the mask's bits: the flag, 0xe); the nvs op
   word (a0+0 ∈ 0..3). Global conditions may carry "exclude" (`label_realize.global_realized`).
5. **`targets.cases`**: a `domain_overrides.json` twin that replaces arguments drops the original's argument
   conditions (made for the old arguments); memory conditions stay.

Controls: `tools/test_w5x_stub_domain.py` class `A1222FullScreens` (8 tests, run under the pinned unicorn by
`TwinsUnderUv`); dropping the OS-slot rule or the "exclude" condition fails two of them.

## Per-case labels and twins (`domain_overrides.json`)

- `esp_mesh_nvs_operate` cases 12, 14, 18, 23–26, 28: twins with real NVS results (set_blob 0x1105
  ESP_ERR_NVS_NOT_ENOUGH_SPACE, get_blob 0x1102 ESP_ERR_NVS_NOT_FOUND, commit ESP_OK), log 7 and record +4 = 1.
- `mesh_send_process_flag` 13, 14: twins with flags 2, 4, 8 and a word-aligned data pointer.
- `mesh_parse_conflict_roots_ie` 14: labelled (is_zero_addr returns 1 for nonzero addresses; 12-19 consistency
  rule), twin with the four root addresses zeroed; 20: twin with mesh_is_new_root_invalid 1, topology 1.
- `mesh_get_subnet_nodes_list` 12: twins with max_connection 1 and 2 (child index 1), and one with child 1's
  sub-table pointer NULL.

## Regrade (build host, nice 15, `ulimit -v` 12 GB, all 560 libmesh keys, same pools/tables as a1222-fix)

517 accepted (the same 43 known infrastructure failures as a1222-fix's tree). 49 bodies change; 15 lose
both-ways sites. Only three of those are strong in the ledger, and they are this lane's bodies:

| Key | Before | After | New one-way | Strong again when |
|---|---|---|---|---|
| esp_mesh_nvs_operate | 15/29 strong | 14/29 | 0x9a | PROOF-esp_mesh_nvs_operate-op.md approved |
| mesh_parse_conflict_roots_ie | 16/26 strong | 14/26 | 0x1e, 0x28 | PROOF-mesh_parse_conflict_roots_ie-nonnull.md approved |
| mesh_send_process_flag | 12/16 strong | 8/16 | 0x8, 0x14, 0x6a, 0x76 | PROOF-mesh_send_process_flag-args.md approved |
| mesh_get_subnet_nodes_list | 9/14 partial | 5/14 | 0x8, 0x14, 0x66, 0x72, 0x96 (0xc6 regained by a twin) | PROOF-mesh_get_subnet_nodes_list-args.md approved and premise P-39 closed |
| esp_mesh_lookup_route | 11/16 strong | 11/16 | none | unchanged; see debt |

Every other one-way site of these bodies already has an approved entry. All audit problem arms now have
in-domain witnesses or are behind the proved sites.

Partial bodies lowered by the new screens (topology, child index): esp_mesh_operation_rxseqno 24→20/40,
esp_mesh_refresh_routing_table 28→23/48, mesh_recv 25→20/34, mesh_rx_task_main 7→3/26, mesh_select_parent
16→13/30, mesh_select_parent_try_layer 15→12/20, esp_mesh_monitor_nonassociated_children 4→3/27,
mesh_get_subnet_nodes_num 4→3/10, mesh_nwk_process_yield_roots_announce 7→6/22,
mesh_nwk_process_yield_roots_monitor 7→6/19, mesh_update_route_table 8→7/30. The remaining 34 changed bodies
gain cases (twins) only.

## Debt and open questions

- `esp_mesh_lookup_route` (audit DOUBT): the a0-NULL arms 0x14→0x16 and 0x20 rest on a0 = 0 cases. Its 10
  call sites pass non-constant a0 (pointer walks s1/s4, s0+22, s2 = a1+4, sp+442, its caller's a0, and
  `esp_mesh_remove_nonassociated_children`'s i*6 + a1, which is a1 itself at i = 0). Not proved here; it stays
  strong only if these arms are in domain. 0x32's NULL-adapter witness is labelled now (the class A entry
  stands).
- `mesh_parse_conflict_roots_ie` 0xd0/0xdc read `s_mesh_roots_ie_life` (+0, +16; `.LANCHOR10` in
  mesh_quick.o, 9 referencing functions); its writer census is not done (audit "not checked").
- `esp_mesh_nvs_operate`: `mesh_nvs_handle` values (0, 0x64, 0x402e00) and the stored layer halfword are
  opaque (passed to stubs or compared for equality); not screened.
- The `w5x_*.json` screen tables are not hashed into libmesh receipts (`verify.py` tool list); pre-existing.
