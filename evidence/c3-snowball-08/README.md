<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 snowball 08: libmesh.a

There are 560 bodies. 489 are outstanding:
- candidate: 162 strong, 186 partial, 25 unreproduced and 2 revoked;
- whole: 94 partial, 19 unreproduced and 1 revoked.

## Census

`census.json` is a trimmed form of the output of `tools/caller_census.py --archive libmesh.a`
(53 s). Candidate bodies keep their callers, their first 20 roots and the root count, their
ESP-IDF reference files and the ROM fields. Whole bodies keep only their caller count.
- Most candidate roots are public `esp_mesh_*` APIs: `esp_mesh_start` (271 bodies),
  `esp_mesh_send`, `esp_mesh_waive_root`, `esp_mesh_set_parent`, `esp_mesh_deinit` and more.
  Their reach needs mesh running, which means a two-node mesh for most of them.
- 28 bodies have no caller at all (below).

## no-c3-caller, 28 bodies (approved 2026-12-18) (`dispositions.json`, `reloc-search.txt`)

- `reloc-search.txt` (`evidence/c3-snowball-04/reloc_search.py`): 0 relocations in any section of the
  17 pinned C3 archives name any of the 28 bodies or their own sections. The data-table controls
  `sms4_encap` (`.data.sms4`) and `agg_cli_init` (`.srodata`) are found, which matters because
  libmesh dispatches through many callback tables.
- The census finds no ESP-IDF reference in `components/` or `examples/` for any of them, no C3 ROM
  linker-script line and no ROM ELF symbol.
- 20 are candidate+strong and 8 are candidate+partial.

## Open

- `esp_mesh_remove_nonassociated_children`: its pool, regenerated with the manifest seed, still lacks
  both outcomes at 0x17c and 0x1a6. regress reports `infrastructure_failure`; this is an open
  infrastructure item.
- Strength (coordinator ruling, option b): the class A/B site proofs go to independent review as
  infeasible_sites entries only. Bodies are promoted one at a time, after their remaining both-ways
  coverage is checked against their real callers. The 263 "other" one-way sites wait until after
  that review.

## Class A/B logging guards: 580 sites reviewed infeasible (infeasible-review-05)

- 116 class A sites and 464 class B sites, in 172 bodies (`tools/infeasible_sites.json`, reviewer
  "infeasible-review-05"). The independent reviewer worked from a blind site list and agrees with
  the class of every site. Its report is `infeasible-review-05/REVIEW.md`, and the approved list is
  `infeasible-review-05/approved-sites.txt`.
- Domain, as amended by this review:

  > After esp_wifi_init() has returned ESP_OK, where every esp_wifi_init() call since the last chip
  > reset passed ESP-IDF's default, unmodified OS adapter (WIFI_INIT_CONFIG_DEFAULT: osi_funcs =
  > &g_wifi_osi_funcs), and the call containing the site was entered after that return.

- No evidence_strength changes (option b). A body is promoted only after its other counted arms
  are checked against the coordinator's domain rule for arms:
  - callee returns: what the real callee can return in domain;
  - globals: a named in-domain writer;
  - arguments: what real callers pass.
- Tool defects the reviewer found (the classifier treats `jr` as an exit, which drops jump-table
  edges; the store scan is single-pass) are recorded in REVIEW.md. The local tools will be fixed,
  or replaced by the reviewer's scripts, before they are reused.

## Class A sites counted both ways: 348 sites reviewed infeasible (infeasible-review-06)

- These are 348 class A sites in 157 bodies (`tools/infeasible_sites.json`, reviewer
  "infeasible-review-06"). Retail counts each of them both ways, but the NULL arm is reached only by
  generic cases with g_osi_funcs_p == NULL, which are outside the domain. Without a proof those arms
  could not count.
- The author found the sites with review 05's reaching-definitions classifier (rd.py). The reviewer
  re-derived them independently with a per-site backward slice over all 4269 libmesh zero-tests:
  exactly the 688 class A sites pass, matching rd.py site for site, and 8 synthetic mutations per
  site were all rejected.
- The report is `infeasible-review-06/REVIEW.md`, and the approved list is
  `infeasible-review-06/approved-sites.txt`.
- The domain is review 05's amended sentence (above).

## Promotions: 13 bodies partial -> strong (2026-12-18)

The 13 bodies:
- esp_mesh_channel_enable_jp, esp_mesh_connect, esp_mesh_disconnect, esp_mesh_get_attempts,
  esp_mesh_get_beacon_interval;
- esp_mesh_get_config, esp_mesh_get_id, esp_mesh_get_router, esp_mesh_get_switch_parent_paras,
  esp_mesh_get_tx_pending, esp_mesh_get_group_list;
- esp_mesh_print_txQ_waiting, esp_mesh_set_ap_connections.

Why they are strong:
- Every one-way site is in review 05 or review 06.
- Every arm counted both ways has a domain note under the coordinator's rule
  (`domain-notes/pilot-5.md`, `domain-notes/group-2.md`):
  - log level: esp_wifi_internal_set_log_level from CONFIG_LOG_MAXIMUM_LEVEL;
  - public-API pointer and integer arguments;
  - g_is_mesh_started (esp_mesh_start/esp_mesh_stop);
  - esp_wifi_set_country's ESP_ERR_WIFI_NOT_INIT;
  - the confirmed writers of s_mesh_group_addr, is_mesh_tx_started and g_mesh_ext_cfg+188/+189.
- Each contract gets the amended domain sentence.
- Grades are from regress.py at 9c31b820, applied with ledger_sync and grade_reproduce.
- Coverage is unchanged (candidate or whole as before): reach is a separate receipt.

## Promotions: 9 more bodies partial -> strong (2026-12-18)

The 9 bodies are esp_mesh_clear_parent.part.0, mesh_node_process_cycle,
esp_mesh_check_nonassociated_children, esp_mesh_get_total_node_num, esp_mesh_is_my_group,
esp_mesh_get_parent_bssid, esp_mesh_set_router, esp_mesh_set_capacity_num and
esp_mesh_set_ap_password.
- Every one-way site is in review 05 or 06. Every arm counted both ways has a note in
  `domain-notes/group-3.md`. That includes heap exhaustion as an in-domain mesh_malloc() == NULL
  (the coordinator's ruling of 2026-12-18), and the confirmed writers of g_is_wifi_connected,
  g_mesh_is_root, g_is_mesh_inited and is_nwk_running.
- Graded with regress.py at 307bdb27, after narrowing five verify.py exemption entries to the
  sites that are still one-way (all reviewed infeasible); see that commit.

## Promotions: 3 more bodies partial -> strong (2026-12-18)

esp_mesh_get_subnet_nodes_num, esp_mesh_ps_get_duties and esp_mesh_set_type.
- Their "called on the mesh network task" arm is in domain by the coordinator's ruling of
  2026-12-18: application callbacks that run on that task may call public APIs.
- The other arms are in `domain-notes/group-3.md` (STARTED, INITED, NWK-INITED, PTR, LOG).
- Graded at b16cc931, after narrowing three verify.py exemption entries to the sites that are still
  one-way (all reviewed infeasible).

## Pointer-argument NULL tests: 58 sites reviewed infeasible (infeasible-review-07)

- These are 58 sites in 44 bodies (`tools/infeasible_sites.json`, reviewer "infeasible-review-07").
  Each tests a pointer parameter that no real caller can pass as NULL. Every direct call passes a
  stack address, the address of a defined object, or a caller parameter proven non-NULL the same
  way, plus a constant below 2048. The function's address is never taken.
- The reviewer re-derived every call argument with backward slices and its own controls.
  - 51 sites passed under the narrow rule the coordinator gave the reviewer
    (`infeasible-review-07/approved-sites.txt`).
  - The other 7 (`infeasible-review-07/rejected-sites.txt`) were rejected only under that narrow
    rule. The reviewer verified their facts independently, and the coordinator ruled the wider
    rule sound on 2026-12-18: parameter plus a constant c < 2048, and chains through proven
    parameters. The reason is that no C3 address plus such a c wraps to 0. So all 58 count, and
    the 7 carry that note in `review_notes`.

## Promotions: 7 bodies partial -> strong after review 07 (2026-12-18)

mesh_send_roots_gone, mesh_send_roots_stop, mesh_send_roots_fixed, mesh_set_io_process,
esp_mesh_push_to_ack_state_queue, esp_mesh_push_to_xmit_state_queue and esp_mesh_push_to_rx_queue.
- The pointer-argument NULL test in each is in review 07.
- The other arms are in `domain-notes/group-3.md`. That includes the 2026-12-18 rulings on queue
  full (OS-adapter queue send with timeout 0) and on a NULL mailbox handle from a deinit race.
  push_to_rx_queue 0xbc is "the rx queue is full": its mailbox depth is 64, set at
  esp_mesh_rx_task_init +0x3a.
- Graded at 709936e3, after narrowing those 7 bodies' verify.py exemption entries to their remaining
  one-way sites.

## Promotions: 7 public-API bodies partial -> strong (2026-12-18)

esp_mesh_set_id, esp_mesh_get_subnet_nodes_list, esp_mesh_recv, esp_mesh_set_parent,
esp_mesh_set_ie_crypto_funcs, esp_mesh_set_ie_crypto_key and esp_mesh_switch_channel.
- Their arms are in `domain-notes/group-3.md`. That covers the mechanical tags INITED, STARTED,
  NWK-INITED, NWK-TASK and PUBLIC-ARG, plus CONFIGURED: g_mesh_ext_cfg byte 0, set only by
  esp_mesh_set_config +0x4ae and cleared by esp_mesh_init's memset.
- Graded at 9131a72c, after narrowing their verify.py exemption entries to the one-way review-05 log
  guards. The never-executed ratchet is now 1280.

## 11 more sites reviewed infeasible (infeasible-review-08)

- 9 pointer-argument NULL tests whose non-NULL chain passes through parameters of other libmesh
  functions (argaddr_verify v2 with the wider fixpoint), plus 2 hand proofs
  (`infeasible-review-08/PROOFS-hand.md`):
  - mesh_set_id 0x8 (path-sensitive);
  - esp_mesh_set_non_mesh_connections 0xa (`bltz` on an `lbu` argument).
- The reviewer re-derived every chain link and both hand proofs, and checked argaddr_verify v2's
  controls. It found further tool gaps, none affecting this batch; they will be fixed before the
  tool is reused.
- By the coordinator's ruling, an untyped local anchor at offset 0 of a defined .bss section counts
  as a defined address.

## Promotions: 4 bodies partial -> strong after review 08 (2026-12-18)

esp_mesh_set_non_mesh_connections, mesh_set_id, mesh_root_process_connect and
mesh_nwk_remove_conflict_roots.
- Their arms are in `domain-notes/group-3.md`: ROUTER-BIT (g_mesh_ext_cfg+0xc4 bit 1), the
  conflict-roots table's valid bit and its 10-entry loop, and esp_wifi_vnd_mesh_get's
  NOT_INIT/NO_MEM returns (deinit race, heap exhaustion).
- Graded at 803e37ca, after narrowing their verify.py exemption entries.

## Parked: mesh_nwk_io_process 0x6e (`bltu 12, type`, the "io type > 12" arm)

Proof drafted, open: overflow bound for ~70 lower stack objects.
- Done, stack-slot reaching definitions at all 41 esp_mesh_push_to_nwk_queue call sites, rx paths
  included:
  - only mesh_set_io_process produces nwk message type 39 (io), and its 13 callers store io types
    0..12;
  - every other producer stores a constant type, or a computed type in 27..30
    (mesh_wifi_event_cb);
  - every store to the type word of mesh_nwk_task_main's follow-up buffer is a constant other than
    39.
- Open: about 70 calls pass the address of a different, lower stack object in mesh_nwk_task_main
  to libc, ESP-IDF or libmesh helpers. Each could reach the follow-up buffer only by writing past its
  own object, so each needs a size bound. Two smaller steps also remain: the type-39 dispatch passes
  that payload to io_process, and the memory reaching definitions at each mesh_set_io_process call.
- Parked on 2026-12-18 by the coordinator in favour of the domain notes. The body stays partial.

## Promotions: 8 protocol-state bodies partial -> strong (2026-12-18)

esp_mesh_get_routing_table, mesh_scan_done_process_weak, esp_mesh_set_parent_candidate_config,
esp_mesh_is_switch_parent, mesh_update_current_parent, mesh_topo_get_ttl, mesh_nwk_check_layer and
esp_mesh_remove_children.
- New shared facts are in `domain-notes/group-3.md`: TOPO, MAXLAYER, CONN-SLOT (the 10-slot
  child-connection array), AP-IE (the AP-list record's mesh-IE copy, NULL for plain router APs),
  SELECT-NULL (parent/router selection may find nothing) and IE17. The fixed 10-slot loops have
  no exit inside the loop.
- Graded at c74a4604, after narrowing their verify.py exemption entries.

## Promotions: 8 more bodies partial -> strong (2026-12-18)

mesh_nwk_process_conflict_discnx, mesh_nwk_check_no_parent_found, esp_mesh_ap_list_clear,
esp_mesh_ap_list_clear_expire, esp_mesh_pm_tx_null_process, mesh_ps_control_set_awake,
mesh_nwk_duty_check_duration_expire and ieee80211_recv_mesh_duty_signaling.
- The notes are in `domain-notes/group-3.md`.
- Two bodies are reached only through libnet80211 or libpp; their callers were read, not changed.
  esp_mesh_pm_tx_null_process is called from libpp pm_tx_null_data_done_process with the PS
  null-frame tx status and failure counter. ieee80211_recv_mesh_duty_signaling is called from
  libnet80211's public-action receive handler with a received frame (peer-controlled).
- The mesh_topo_get_ttl note now rests on the peer-controlled rx header, not on locally built
  packets.
- Graded at 9d1a47c3, after narrowing their verify.py exemption entries (never-executed ratchet
  1280 -> 1275).

## Two-node mesh rounds: scenario a (2026-12-18)

These run under the coordinator-approved plan of 2026-12-18. The board under test is a C3 dev board; the
peer, a second C3, runs stock ESP-IDF (`targets/esp32c3/wifi-peer`, `C3_PEER_MESH` with a per-round
mesh ID).
- **Radio.** Channel 1 only, with channel switch off. Both C3s are capped at 10 dBm, with the
  read-back recorded (`CAND scen tx power readback_qdbm=40`, `PEER mesh started ... power_qdbm=40`).
  BLE is off.
- **Network.** There is no router: the board is the fixed root, and the router SSID in its config is
  random and nonexistent. The mesh ID, mesh-AP password and router SSID are random per round and are
  not committed.
- **Nothing foreign.** There is no AP, no scan, no beacon capture and no sniffer: the opt-in
  `C3_MESH_SCENARIOS` mode skips the diagnostic's capture and scans. The serial logs hold only our two
  boards.
- **Silence between runs.** Each image's run ends with both boards parked in the ROM bootloader.

**Workload.** This is the new opt-in `C3_MESH_SCENARIOS` / `C3_MESH_SCENARIO=a` mode
(`tools/check-wifi-workloads.sh`; default OFF). The steps:
- the child joins;
- data goes both ways (`c3m up`, three pings);
- the peer leaves gracefully (`esp_mesh_stop`, deinit, 5 s) and rejoins, with more pings;
- the peer resets abruptly (`esp_restart`) and rejoins, with more pings;
- the board makes routing-table, subnet, node-count and pending queries, then stops and deinits the mesh.

**Round `meshscen-a-20261218T174628`.**
- Retail, then the archive-out source image with `C3_COVERAGE=libmesh.a`. Both passed, and the 20
  `CAND` lines match.
- The uninstrumented archive-out image passed the same workload with the same 20 lines
  (`meshscen/audits-and-parity.json`).
- Builds:
  - 2,016 linked ledger bodies, 0 retail-owned, 0 unknown owner;
  - 0 retail Wi-Fi code bytes;
  - every out archive absent, libmesh included;
  - shadow, data and graded-built audits: 0 findings.
- `meshscen/instrumented-despite-flag.json` lists the 120 reached libmesh bodies that
  `coverage_unsafe.py` flags (ruling of 2026-12-06, as c3-reach-06).

**Result.**
- 15 libmesh candidates got a first caller and are now `whole` (`tools/reach_receipts.py promote`):
  - esp_mesh_get_routing_table, esp_mesh_get_rx_pending, esp_mesh_get_total_node_num;
  - esp_mesh_io_sem_wait, esp_mesh_io_sem_signal, mesh_set_io_process, mesh_nwk_io_process;
  - mesh_get_subnet_nodes_num, esp_mesh_is_nwk_running, mesh_nwk_process_reselect;
  - mesh_timer_do_process, mesh_timer_bcn_change, mesh_bcn_change_timeout,
    mesh_bcn_change_timeout_process;
  - esp_mesh_map_probe_response.
- libpp's offchan_in_progress@lmac.o was also reached. It is outside this archive's fence, so it is
  not promoted here.
- Strength labels are unchanged.

## Two-node mesh rounds: scenario b (2026-12-18)

The plan, radio limits and privacy are the same as for scenario a.

**Workload.** `C3_MESH_SCENARIO=b`: the roles are swapped. The peer is the fixed root (`C3_PEER_MESH_ROOT`,
no router), and the board under test joins as its layer-2 child. Steps:
- the board pings the root;
- the root stops its mesh for 25 s ("c3m leave soft 25"); the board loses its parent, scans on
  channel 1 and rejoins, then pings;
- the root resets abruptly ("c3m leave hard"); the board loses its parent and rejoins, then pings;
- parent-BSSID, layer and node-count queries.

**Round `meshscen-b-20261218T183611`.**
- Retail, the archive-out source image with `C3_COVERAGE=libmesh.a`, and the uninstrumented
  archive-out image all passed, with 19/19 `CAND` lines matching (`meshscen/audits-and-parity.json`,
  which now holds both rounds).
- Builds: 2,011 linked ledger bodies, 0 retail-owned, 0 retail Wi-Fi code bytes; shadow, data and
  graded-built audits: 0 findings.
- The 25 s outage did not reach the stack's no-parent-found event (CANDINFO `no_parent=0`). That arm
  needs a longer outage, in a later round.

**Result.** 43 libmesh candidates are now `whole` (`reach_receipts.py promote`):
- parent selection and scanning: esp_mesh_parent_select, mesh_select_parent,
  mesh_select_parent_try_rssi, mesh_select_router, mesh_select_set_ignore, mesh_parent_insert_candidate,
  mesh_parent_select_done, esp_mesh_scan_done, esp_mesh_scan_done_get_channel;
- network events: mesh_nwk_process_look_for_network, mesh_nwk_check_no_parent_found,
  mesh_nwk_process_rootless, mesh_nwk_process_scan_done, mesh_nwk_process_scan_request,
  mesh_nwk_change_layer, mesh_nwk_process_ie_change, mesh_node_process_disconnect;
- the AP list and the IE: esp_mesh_ap_enqueue, esp_mesh_ap_list_find, mesh_update_ie_rssi;
- route announce: route_announce_timer_start, route_announce_timeout_process, mesh_timer_route_announce,
  mesh_route_announce_timeout;
- xon: mesh_xon_process_disconnected, mesh_xon_process_expired;
- and 19 more. The receipts in `tools/reach-receipts/` list every body.

mesh_select_parent is `revoked` (known-divergent C, as the top-level README lists). Its board reach is
real, but its strength stays `revoked`. No strength label changed.

## Two-node mesh rounds: scenario c, mesh power save (2026-12-18)

The plan, radio limits and privacy are the same as for scenario a.

**Workload.** `C3_MESH_SCENARIO=c`: this board is the fixed root, and the peer is a child
(`C3_PEER_MESH_PS`). Both call `esp_mesh_enable_ps()` before start (association expiry 60 s, as in the
ESP-IDF example). Steps:
- the root sets a device duty of 50 (request) and a network duty of 25 (entire network, duration -1);
- the child joins with a requested duty of 25;
- data under PS;
- the network duty changes to 40, with `esp_mesh_ps_duty_signaling(3)`; data again;
- the root's device duty changes to 30 (demand); data again;
- duties queried at each step (`CAND scen-c ... duties`).

**Round `meshscen-c-20261218T193922`.** Retail, coverage-source and uninstrumented-source images all
passed, with 27/27 `CAND` lines matching. Audits are clean (`meshscen/audits-and-parity.json`).

**Result.** 12 libmesh candidates are now `whole`:
- esp_mesh_enable_ps, esp_mesh_is_ps_enabled, is_esp_mesh_ps, esp_mesh_forward_check_active,
  esp_mesh_ps_control_check_awake;
- esp_mesh_ps_duty_cycle_get_process, esp_mesh_ps_duty_cycle_set_process, ieee80211_add_mesh_ps_ie;
- mesh_nwk_duty_check_allowed, mesh_nwk_duty_clr_remaining, mesh_nwk_duty_set_master_identity,
  mesh_nwk_duty_set_remaining.

Strength is unchanged.

## Board entry-state dumps (option ii): an empty result, kept

`tools/mesh_state_dump/` (README there) records, on the board, the entry state of libmesh bodies with
open one-way sites. It records the argument registers, the libmesh data the body's retail section
references, and one level of pointed-to bytes. It then turns them into oracle cases, keeping only what
is reached under every base fill. These were dumped from the retail image in scenarios a and b, with
scrubbed identities. None of the 14 and 15 dumped bodies gains a branch outcome, under any fill.

The 139 open one-way sites, by what decides the tested value:
- 44 a callee's return (RET);
- 32 a field behind a second pointer (deep `lw`);
- 28 a masked or shifted value;
- 13 an argument NULL test;
- 7 a global, plus 15 mixed.

Entry dumps can only carry the globals and arguments. The board gave the same values the fixtures and
mesh_state_cases already cover. Also, `--wrap` reaches only calls that cross object files, so in the
retail image only 24 of the 84 wrapped bodies can record at all.

The tooling, the opt-in oracle hook (`oracle/rv32/targets.py` `mesh_board_cases`) and its
byte-identical test are kept, with no case files. The RET arms go to a targeted callee-return
(`ret_by_cb`) case search instead (coordinator ruling of 2026-12-18).

## 10 argument-chain sites reviewed infeasible (infeasible-review-16)

`infeasible-review-16/` holds the material:
- `PROOFS.md` (the hand proofs, with the review's two fold-ins), `REVIEW.md` and `approved-sites.txt`;
- `argaddr_verify/`: v4, with its controls and rerun commands.

Each site is a NULL test whose arm no real caller can reach (`tools/infeasible_sites.json`, reviewer
"infeasible-review-16"):
- esp_mesh_send_rtable_request +0x8: stack+432+10 through an own-frame spill;
- mesh_malloc_rmv_announcement +0x2a;
- esp_mesh_get_optlen +0x0: a guarded, dereferenced pointer + 14, under the coordinator's guarded value
  + constant ruling;
- esp_mesh_create_mbox +0xa and esp_mesh_free_mbox +0x8: anchors and bounded loop pointers;
- ieee80211_vnd_mesh_quick_get +0xe and mesh_set_ie_crypto_config +0x0: callers in libnet80211, read
  only;
- mesh_find_root_competitor +0x1a, mesh_select_parent_try_rssi +0x42 and mesh_select_set_ignore +0x2e.

The review also checked argaddr_verify v3. It is fit as supporting evidence for libmesh, and it found
four soundness gaps that affect no libmesh result. v4 fixes all four and adds a site-kind check. The
review's gap controls ship with it, and v4 rejects every one. v4 accepts exactly v3's 67 earlier
sites. No strength changes in this batch; the affected bodies are promoted in a later graded batch.

## Two-node mesh rounds: scenario d, data paths and routing (2026-12-18)

The plan, radio limits and privacy are the same as for scenario a.

**Workload.** `C3_MESH_SCENARIO=d`: this board is the fixed root, the peer a child. Steps:
- the board waits for the child's `c3m up`, then pings;
- group IDs: the root and the child join `01:00:5e:c3:00:01`, the root sends to the group, lists the
  group, and later deletes it;
- broadcast to `ff:ff:ff:ff:ff:ff`;
- to-DS: the root posts to-DS state on; the child sends one packet toward `192.0.2.1:7` (a
  documentation address); the root reads it with `esp_mesh_recv_toDS` and drops it. There is no
  router, so nothing leaves the mesh;
- subnet-list and routing queries.

**Round `meshscen-d-20261218T203607`.** Retail, coverage-source and uninstrumented-source images all
passed, with 29/29 `CAND` lines matching. Audits are clean.

An earlier build of this scenario pinged right after the child joined. That one failed only in the
coverage image: the first two pongs were lost twice in a row, while the uninstrumented source image
matched retail. The coverage probe's first-entry bookkeeping runs with interrupts masked, and the
first received frames pay it for every newly entered body. The rebuilt workload first waits for
`c3m up`, as scenario a does. Its logs stay off the tree.

**Result.** 12 libmesh candidates are now `whole`:
- groups: esp_mesh_set_group_id, esp_mesh_delete_group_id, esp_mesh_get_group_list,
  esp_mesh_get_group_num, esp_mesh_is_my_group, esp_mesh_insert_group_addr;
- data paths: esp_mesh_post_toDS_state, esp_mesh_delivery_toDS, esp_mesh_push_to_tcpip_queue,
  esp_mesh_process_bcast;
- subnet lists: esp_mesh_get_subnet_nodes_list, mesh_get_subnet_nodes_list.

Strength is unchanged.

## Callee-return cases: 7 one-way arms reached, 1 body partial -> strong (2026-12-18)

The oracle fixture's libmesh stubs read one slot word per callee per case. So "this allocation fails
after an earlier one succeeded" could not be expressed.
- wave50 already had opt-in per-call scripted returns (`ret_by_cb`). They are ported verbatim to
  wave51; only cases that name a callee in `ret_by_cb` are affected.
- Both families also take a JSON form for 64-bit results (`{"ret", "hi"}`).
- `oracle/rv32/mesh_ret_cases/<body>.json` holds the cases: a generic base case plus one callee's
  script. They are loaded by `targets.mesh_ret_cases`, opt-in per body and after every other case.
  `tools/test_mesh_board_cases.py` checks byte-identical case lists for bodies without a file.
- `tools/mesh_ret_search.py` found them: in-domain values only, with a causality check and two
  negative controls.
- `domain-notes/callee-returns.md` lists, per arm, the callee, the call, the value and the rule.

Graded at 916515a7, after narrowing the five bodies' exemption entries (never-executed ratchet
1275 -> 1271):
- esp_mesh_create_context goes partial -> strong.
- esp_mesh_ie_monitor, esp_mesh_tx_task_init, esp_mesh_tx_tid_flush and mesh_wifi_event_init gain
  branch coverage but stay partial. The scripted failures open paths with one-way sites of their own.

The 17 memcmp arms are separate work: memcmp is not a stub, so they need data cases.

## Two-node mesh rounds: scenario e, two fixed roots (2026-12-18)

The plan, radio limits and privacy are the same as for scenario a.

**Workload.** `C3_MESH_SCENARIO=e`: both boards start as fixed roots with the same mesh ID (peer
`C3_PEER_MESH_ROOT`), on channel 1 with no router. The board under test:
- observes for 30 s;
- turns root conflicts off (`esp_mesh_allow_root_conflicts(false)`) for 15 s, then on again;
- asks to waive its root role (`esp_mesh_waive_root`, a 90% vote);
- queries its root state.

Mesh event counts are CANDINFO.

**Round `meshscen-e-20261218T211830`.** Retail, coverage-source and uninstrumented-source images all
passed, with 18/18 `CAND` lines matching. Audits are clean. Results:
- both stay root (`root=1 fixed=1`);
- the stack posts no conflict events between two fixed roots;
- `esp_mesh_waive_root` is refused with 0x4016 in every image.

**Result.** 6 libmesh candidates are now `whole`: _mesh_roots_process_gone, esp_mesh_get_vote_percentage,
esp_mesh_is_root_fixed, esp_mesh_waive_root, ieee80211_is_mesh_roots_announce and
ieee80211_is_mesh_roots_yield. Strength is unchanged.

## Two-node mesh rounds: scenario f, no parent found (2026-12-18)

The plan, radio limits and privacy are the same as for scenario a.

**The stack's timer.**
- `esp_mesh_init` sets `g_mesh_cfg_attemps` = {scan 10, vote 15, fail 60, monitor_ie 10}
  (+0x13a..+0x14c).
- `mesh_nwk_check_no_parent_found` posts MESH_EVENT_NO_PARENT_FOUND when the look-for-network
  attempt counter (mesh_nwk_task_main 200(sp)) is a multiple of `fail` (+0x1e `rem`).
- Each attempt scans for at least 300 ms (`mesh_nwk_process_look_for_network` +0x26).

**Workload.** `C3_MESH_SCENARIO=f`, laid out as scenario b: the peer is the fixed root, this board
its child, with default attempts. The root stops its mesh for 240 s. The board records the time from
parent loss to the event and the event's `scan_times`, then rejoins and pings.

**Round `meshscen-f-20261218T213252`.** Retail, coverage-source and uninstrumented-source images all
passed, with 17/17 `CAND` lines matching. Audits are clean.

| image | no-parent-found after | scan_times |
|---|---:|---:|
| retail | 36,190 ms | 60 |
| source (coverage) | 36,259 ms | 60 |
| source (uninstrumented) | 36,552 ms | 60 |

So one attempt takes about 0.6 s on this board, and 60 attempts about 36 s. Scenario b's 25 s
outage was below that. Retail and the C agree.

**Result.** No new `whole` libmesh body: the bodies on this path were already reached in scenario b.
The round reached two candidates outside libmesh, libpp's offchan_in_progress@lmac.o and
scan_set_pas_duration. Neither is promoted here (other archives' fences).

## Callee-return pass 2 and memcmp data cases: 5 bodies gain arms (2026-12-18)

The new cases are in `oracle/rv32/mesh_ret_cases/`: one scripted bool return (mesh_is_new_root_found
+0x110) and four memcmp data cases (`tools/mesh_memcmp_search.py`). Per-arm rules are in
`domain-notes/callee-returns.md`.

Graded at 3eb779a4, after narrowing the five bodies' exemption entries (never-executed ratchet
1271 -> 1240). New branch coverage:

| body | before | after |
|---|---|---|
| mesh_is_new_root_found | 16/18 | 17/18 |
| esp_mesh_get_conflict_root_state | 5/18 | 6/18 |
| mesh_check_rc_expire | 7/29 | 8/29 |
| mesh_root_process_roots_ie | 6/18 | 7/18 |
| mesh_set_router | 9/16 | 13/16 |

All five stay `partial`. ledger_sync set mesh_set_router to strong mechanically; it was set back by
hand, because its +0xa NULL arm needs a reviewed proof first.

## Domain notes group 4: 7 bodies partial -> strong (2026-12-18)

A fresh grade of all 220 partial libmesh bodies on the current oracle found 92 bodies with no open
one-way site. An arm tagger marked their remaining both-ways arms. For seven of them every arm is now
justified in `domain-notes/group-4.md`:
- three bodies by mechanical tags only (LOG, TOPO, MALLOC);
- create_mbox / free_mbox by heap exhaustion and the init -> stop and failed-start -> stop
  sequences, with the flags byte's writers from an address-of store scan;
- mesh_set_ie_crypto_config from its two libnet80211 progress callers and esp_mesh.h's documented
  NULL crypto_funcs;
- ieee80211_vnd_mesh_quick_get by the deinit-race ruling (esp_mesh_appie and ic+116 are set and
  cleared together) and the callers' NULL / stack a1.

Graded at bc85734f, after narrowing their exemption entries (the never-executed ratchet is unchanged
at 1240; only one-way reviewed sites that are now reached both ways were dropped):

| body | before | after |
|---|---|---|
| esp_mesh_send_rtable_request | 2/4 | 3/4 |
| esp_mesh_get_optlen | 3/5 | 4/5 |
| mesh_malloc_rmv_announcement | 4/6 | 5/6 |
| ieee80211_vnd_mesh_quick_get | 3/4 | 4/4 |
| mesh_set_ie_crypto_config | 3/4 | 4/4 |
| esp_mesh_create_mbox | 5/7 | 6/7 |
| esp_mesh_free_mbox | 5/7 | 6/7 |

All seven go partial -> strong through ledger_sync. Their contracts carry the domain sentence. Bodies
held back are listed at the end of group-4.md: esp_mesh_free_context 0x6e, and two bodies with
never-executed sites.

## Review 22: the io-queue argument; 2 bodies partial -> strong (2026-12-18)

`infeasible-review-22/` approves two sites:
- mesh_nwk_io_process +0x6e (subtype > 12);
- mesh_set_router +0xa (NULL).

Both rest on one fact: only mesh_set_io_process produces network message type 39 for
mesh_nwk_mbox. It needed the follow-up buffer's overflow closure (`proofs/overflow-closure.md`, 65
rows) and an argument for aborted waits:
- an aborted mbox receive returns failure, and mesh_nwk_task_main +0x166 skips dispatch;
- each iteration resets the buffer first.

The reviewer's evidence fixes are folded into `proofs/push-sites-msgtype.txt` (erratum) and
`PROOFS.md`. The reviewer's retail listings and extracted objects are not shipped. Regenerate them
with `riscv32-esp-elf-objdump -dr --no-show-raw-insn` on the pinned libmesh.a members.

mesh_add_invalid_rc +0xa was withdrawn: "faults first" is not an infeasibility basis. It will be
argued from its list-count invariant.

Graded at f4935f44 (mesh_nwk_io_process narrowed to its two one-way reviewed sites):
- mesh_nwk_io_process 4/8 -> 6/8, partial -> strong;
- mesh_set_router 13/16, partial -> strong.

mesh_set_router had been set back to partial by hand in the callee-return pass 2 commit. Its ledger
notes now record the return to strong. Domain notes: `domain-notes/group-5.md`.

## libespnow: mt_deinit partial -> strong via hang-outcome cases (2026-12-18)

Under the owner's archive-by-archive refocus, libespnow's two open bodies are mt_deinit and
mt_add_peer. In both, every log-adapter guard is already reviewed. The open arms are the
invariant checks that log and spin (`j .`) when the peer list, the peer counters (g_mt+36,
g_mt+40) or the libnet80211 key masks disagree.

The coordinator ruled (2026-12-18) that concurrent esp_now_* calls can leave those states, so the
arms are in domain and need cases, not a proof.

mt_deinit is listed in `HANG_TARGETS` (oracle/rv32/verify.py). wave48 has six cases:
- count high and count low, for the peer count (0x5e) and the encrypted count (0xee);
- key mask 0 set (0x13c);
- key mask 1 set with mask 0 clear (0x186).

Each case is a state a concurrent esp_now_* writer can leave. Retail and the C match through the
log call and the hang. The C previously ended the invariant path in `__builtin_trap()`; it now
spins as retail does.

Graded first at fafc0aeb (before the rebase onto 72d92a4e); the receipt is re-recorded at 682b0500, where the oracle files equal the handover's: 3/17 -> 7/17, partial -> strong. The ten one-way sites left are the reviewed
log guards, and the exemption entry is narrowed to them.

mt_add_peer is listed in `HANG_TARGETS` too. wave48 has four cases on the insert path:
- head 0 with tail set (an empty-list add stores tail before head): 0x306;
- empty list with peer count 1 / encrypted count 1 (lost decrements): 0x346 / 0x386;
- head set with tail 0 (mt_del_peer of the only peer clears tail before head): 0x3f0.

Graded at 682b0500: 16/48 -> 20/48, partial -> strong. The 8 never-executed log guards in those
paths now run, so the never-executed ratchet drops 1240 -> 1232. The 28 one-way sites left are
reviewed log guards. **libespnow is complete: 51/51 whole and strong.**

## libwapi: validate_pdu rig-gap; key_neg_complete partial -> strong (2026-12-18)

- **wapi_validate_pdu** is terminal `rig-gap` (owner ruling), recorded in
  `libwapi/dispositions-supersede-04.json`.
  - Five archive-out fragmented-WAI rounds left no round in which every image connected.
  - A diagnostic round reached the body on silicon.
- **wapi_supplicant_key_neg_complete**:
  - Its cipher-word arms (0x26, 0x40: pairwise / group = 1) come from the AP's WAPI IE, and
    nothing on the association / WAI path rejects a non-1024 value (coordinator ruling).
  - wave47 now runs (1,1), (1,1024), (1024,1) and (1024,1024).
  - Graded at fa32fe74: 0/4 -> 4/4, partial -> strong. The exemption entry is removed.
- **wapi_sm_rx_pkt**: 6/7 -> 7/7, partial -> strong, graded at 14358d7e.
  - Its NULL-state arm (0x12) is in domain (coordinator ruling).
  - It is covered by the new opt-in fault outcome (`FAULT_TARGETS` in oracle/rv32/verify.py;
    tools/test_fault_outcome.py). Both images log, then fault loading 4(NULL), which the oracle
    records as ("fault", "load", 0x4).
- libwapi is complete. Every entry is strong, except the two no-caller bodies (terminal) and
  wapi_validate_pdu (rig-gap).

## Case-pool reproducibility, stage S1: the completed archives (2026-12-18)

Coordinator-approved plan:
- Each searched pool gets an iteration budget, never a time limit, with its manifest seed and
  PYTHONHASHSEED=0.
- The budget is the first iteration at which the seeded search matches the coverage the ledger
  records; past a 2 h calibration ceiling it would be pinned where it got, and the gap reported.
- Calibration ran in parallel on a 24-core host. Per pool: `pools-s1/calibration.json`, with the pinned
  iterations, the stop reason and the calibration wall time.

Scope:
- The completed archives' searched pools are libcoexist's 19 (case_search.py) and libsmartconfig's
  sc_is_sync_frame (sc_cases.py).
- libespnow's 23 were already pinned. Re-run twice on the calibration host, they are byte-identical to each
  other and to the pools the current grades used on another host.
- libwapi, libbtbb and libcore have no searched pool: family cases only.

Results:
- Every libcoexist pool reaches full coverage ("complete") within 3,970 iterations (at most 1.2 s).
- sc_is_sync_frame reaches its 14 graded sites at iteration 12.
- Two fresh runs of every pinned pool are byte-identical.
- Regraded at d8b95972, the 20 bodies' coverage and strength equal the ledger: **no lowerings, no
  raises**. Their receipts are re-recorded with the now-reproducible pool digests.

Before this stage the pools behind coex_rom_osi_funcs_init's and sc_is_sync_frame's grades existed
only as host-local copies, and none of the copies found matched the receipts' digests. Without a
pool, both bodies fail their grade.

Tier 2 now runs `tools/check-case-pools.sh`. It regenerates one pinned sample per searched generator
(oracle/case-pool-pins.json) twice and compares sha256. Stages S2-S4 (libpp; libmesh; the Bluetooth
archives) add their generators' samples.

## libphy (D): three whole bodies back to strong (2026-12-18)

bias_dreg_i2c_set, rom_agc_reg_init and rx_agc_reg_opt live inside shared `.iram1` sections. Each
exemption entry was labelled "1 never executed; (x) N in another function of the same section".

A section-aware check (`libphy/stale-exemption-sites.txt`) found every listed site (7, 5 and 6) at or
beyond the body's `body_size` from the oracle receipt. Those sites are branches of other functions in
the section, which regress.py does not count toward the body:
- bias_dreg_i2c_set's only conditional branch (body 0x0) runs both ways;
- the other two bodies have no conditional branch.

A first check had conflated sections, whose addresses each restart at 0, and briefly seemed to place
an in-body branch at 0x52. The recorded check is the per-section one.

The entries stay, because the oracle skips those out-of-body sites through them; they are relabelled
"(x)"-only. The never-executed ratchet drops 1232 -> 1229. Regraded at 0793d266, all three are set
strong by ledger_sync.

## libphy: dispositions, A3 JTAG reach and E (2026-12-18)

Open libphy bodies after group D: 28 in groups A-E. Coordinator rulings of 2026-12-18 throughout.

Terminal dispositions (`libphy/dispositions.json`, 15 bodies):
- rig-gap (6): g_phyFuns bodies installed only on the rev0 ROM path (`phy_get_romfunc_addr` +0x44);
  the rig has no rev0 C3. Relocation search: `libphy/relocs.sh`, `relocs.out.txt`.
- rom-internal-only (2), cert-test-only (1).
- disabled-by-esp-idf (6 pll/rx-table tracking bodies): the gate flag (byte 0 of
  `sdk_cfg_priv_opts_extend`, r_plf_funcs slot 61) starts at 01, but ESP-IDF clears it in
  `esp_bt_controller_enable` before `btdm_controller_enable` posts message 9, the only message that
  puts the controller task in the state that reaches the gate. `libphy/pll-track-scan.py` checks
  every writer, poster and slot call in the 17 pinned archives and the ROM, with known positives.

A3, the four naked ROM-bound trampolines that C3_COVERAGE cannot instrument:
- JTAG hardware breakpoints on each trampoline and its C body (`tools/rom-override/README.md`), on the
  A3 coverage round's image: `rom_set_chan_reg` (from `chip_v7_set_chan_misc`), `rom_bt_filter_reg`
  and `rom_phy_ant_init` (from `rom_phy_reg_init`) reached. The markers equal the coverage round's.
  Round: `libphy/a3-jtag-20261219T054435`; receipts use the new `jtag` method.
- `rom_i2c_sar2_init_code` is the fallback for a zero ADC_SAR2_INITIAL_CODE. That register reads
  0x678 on warm boots and 0x000 after power-on; the cold-boot measurement is still pending.

E: `rom1_txpwr_cal_track` is ROM-bound only in `esp32c3.rom.eco7.ld`, so on this eco3 build it is
plain C, and its callers are override bodies. The A3 coverage round (`libphy/a3-cov-20261219T032531`,
C3-only marker baseline) reached it from `rom_wifi_track_tx_power` (itself from
`phy_param_track_tot`). The old blocked-rom-equiv record is superseded
(`libphy/dispositions-supersede-05.json`).

Promoted candidate -> whole by `tools/reach_receipts.py promote`: `rom_set_chan_reg`,
`rom_bt_filter_reg`, `rom_phy_ant_init` (jtag) and `rom1_txpwr_cal_track` (coverage). README recount:
libphy 188 whole / 105 candidate; C3 2,645 / 5,676. Grades and strength are unchanged.

## libphy C: calibration states, 5 bodies candidate -> whole (2026-12-18)

All five group-C bodies sit behind `register_chipv7_phy`'s stored-calibration and init-data gates.
Our images had turned calibration storage off (`sdkconfig.defaults`), which is why none had been
reached; ESP-IDF's default is on, and the coordinator ruled the states an app can produce in domain.
Rounds on one C3 (no AP, channel 1, 10 dBm cap), whole flash saved first and restored with an equal
read-back hash (which also removes the stored calibration and our NVS marker):
- `phyc-c1-boot1`: `C3_PHY_CAL` + `C3_PHY_CAL_ERASE` (CONFIG_ESP_PHY_CALIBRATION_AND_DATA_STORAGE=y,
  CONFIG_ESP_PHY_CALIBRATION_MODE=0, `esp_phy_erase_cal_data_in_nvs()` once): ESP-IDF logs the failed
  load, calibrates fully and stores.
- `phyc-c1-boot2`: stored data, mode PARTIAL: `phy_rfcal_data_check_value` (from
  `register_chipv7_phy`), `rf_cal_data_recovery` and `get_iq_value` (from `phy_rfcal_data_check_value`).
- `phyc-c3-boot1`: plus CONFIG_ESP_PHY_INIT_DATA_IN_PARTITION=y with developer-supplied init data that
  differs from ESP-IDF's only in params[75] = 1 (`libphy/phy-init-custom.py`; offset bytes 73-74 stay
  0): `chip_v7_set_chan_offset` (from `register_chipv7_phy`) and `phy_freq_correct`.
The markers match the C3-only baseline. Every scan result was on channel 1; raw scan lines were
dropped from the local logs before anything was kept. README recount: libphy 193 whole / 100 candidate;
C3 2,650 / 5,671.

## Case-pool reproducibility, stage S2: libpp (2026-12-19)

libpp has two searched pools (`case_search.py`, seed 2), `ppTxFragmentProc` and
`pm_handle_tbtt_interval`. Before this stage, both existed only as host-local copies, in old
checkouts on the pool host, and the receipts named no pool. The calibration followed S1's rule
(`pools-s2/calibration.json`):
- `ppTxFragmentProc`: the seeded search completes (23/23) at iteration 2,668. Its pool is
  byte-identical to the host-local copy, so the pool behind the current grade is recovered.
- `pm_handle_tbtt_interval`: the search finds one new case, at iteration 6, then goes stale. Its
  pool differs from the host-local copy.
- Two fresh runs of each pinned pool are byte-identical, and the grading host produces the same
  sha256.
- Regraded with the pinned pools, both equal the ledger: 23/23, and 6/8 (the new case's outcome at
  0x24 is not credited: that case sets the stored DTIM period, g_pm+11, to 0, which no writer stores after
  pm_attach, so domain_label.py marks it beyond-domain and the grade rolls back its outcomes).
  **No lowerings, no raises.** Both receipts are re-recorded at the pinning
  commit.

Tier 2 adds `pm_handle_tbtt_interval` as a `case_search.py` sample (`oracle/case-pool-pins.json`).

## libwapi stub audit (pilot): stub results and out-parameters (2026-12-19)

The pilot of the cross-wave stub audit (coordinator plan, 2026-12-19). Does wave47 give its callee
stubs only results the real callees can return, and does it model their writes through
out-parameters? Evidence is in `libwapi-stubs/`.

- **Step 1, return sets:** `tools/stub_retsets.py` derives the 36 direct callees' return sets
  (`retsets.json`).
- **Step 2, case values:** every generic wave47 case writes one value from {0, 1, 2, -1} into every
  stub's result slot.
- **Step 3, dependence:**
  - `w47dyn.py` regrades each body with `--case-edges` and records, per retail case, every stub the
    body called and the result it got.
  - In 13 of the 42 bodies, in-domain cases consumed a result the callee cannot return. Examples:
    1 or 2 from callees that return {0, -1}, or anything but 1 from `esp_wifi_auth_done_internal`.
  - **No credited branch arm depends only on such cases** (`dependence-returns.json`), so nothing
    is lowered.
  - Values outside sets that carry markers are left to argue, not counted.
- **Labels:** `wave47_callbacks.STUB_RETURNS` tables the 15 exact sets, and
  `targets._w47_stub_domain` (as wave49's) labels such cases beyond domain, naming callee and value,
  each with an in-domain twin. Regraded at bab267a0, all 42 bodies equal the ledger, and their
  receipts are re-recorded.
- **Step 4, out-parameters:** 19 direct calls reach callees with pointer out-parameters
  (`out-parameters.json`). No stub writes them by default; 7 have opt-in models. Each callee is
  classed deterministic (output fixed by its inputs) or free.
  - Fill test (`w47outfill.py`, `analyse47out.py`): each of the 10 bodies with such calls is
    regraded with the out-buffer filled with 0x00, 0xff and seeded random bytes after the call,
    unless a model wrote it. An arm depends on the buffer if its reaching cases change with the fill.
  - Only `wapi_unicast_1_3` has dependent credited arms (7): the BKID compare and everything after
    it (`dependence-outparams-before.json`).
  - Six were reached only through detail mode, whose key-derivation and MIC outputs were a
    synthetic stand-in, not the real functions. One, the bad-USKID exit (0xea -> 0xec), was reached
    only by a case whose stored BKID matched because the key-derivation stub wrote nothing.
  - Fix (coordinator rulings 2026-12-19): detail mode now returns the real KD-HMAC-SHA256
    (`wave47_callbacks.kd_hmac_sha256`; equal to retail in the emulator on the five real-HMAC
    fixture cases, `kd-check.json`) and the real truncated HMAC-SHA256 MIC. The detail cases derive
    the AP's BKID with it, and two new derived-BKID cases cover the USKID and ADDID rejections.
  - After the fix, every dependent arm is reached by a case whose buffer is the real function of
    its inputs (`dependence-outparams-after.json`). Regraded at 57f9fabd, all 42 bodies equal the
    ledger: **no lowerings; libwapi stays complete.** 42 receipts are re-recorded.
  - Rule going forward (every wave): a stand-in or other synthetic output earns credit only where
    the fill test shows the arm does not depend on the buffer's value, or a real model reaches it.

To regenerate, put `retsets.json` (as `w47-retsets.json`) and `w47dyn.py`'s per-body
`*.calls.json`, `*.edges.json` and `*.receipt.json` under `libwapi-stubs/work/`, then run
`analyse47.py`. `extract47.py` gives step 2's per-slot values.

## libbtbb stub audit (wave46): no change (2026-12-19)

The libwapi pilot's method, applied to libbtbb's 35 bodies (`libbtbb-stubs/audit.json`):
- **Direct stub calls:** 20 of the 21 direct stubbed callees are void. The one that returns a value,
  `set_chan_freq_sw_start`, is tail-called by `bt_set_chn`, so no libbtbb body branches on a direct
  stub's result.
- **Table slots:** in the instrumented grades, the only table-slot call is `g_phyFuns[10]` from
  `bt_bb_get_tx_pwr_table`. Its result is only stored; the body's one branch is the loop bound.
- **Out-parameters:** wave46 stubs write no memory. The one pointer-taking callee is a tail call.
- **No credited arm depends on a stub result or an out-parameter: no labels, no lowerings, no
  change.**

## libcore stub audit (wave31 subset): no change (2026-12-19)

The 4 libcore bodies (`libcore-stubs/audit.json`). The stub results they consume are realistic:
- `misc_nvs_load`/`misc_nvs_deinit` results are inside their retail sets;
- `osi_malloc_internal` returns NULL or a pointer;
- `osi_nvs_open` returns ESP_OK or ESP_ERR_NVS_NOT_FOUND.

Every credited branch tests one of those results, a global or entry state, never a callee's
out-parameter (`osi_nvs_open`'s handle is only stored). **No labels, no lowerings, no change.**

## libespnow stub audit (wave48): libespnow stays complete (2026-12-19)

The libwapi pilot's method, applied to libespnow (`libespnow-stubs/`).
- **Impossible results:** 22 of the 51 bodies consumed stub results the real callee cannot return,
  mostly the `esp_now_*` wrappers fed 1, 2 or -1 by `mt_*` callees that return 0 or an
  ESP_ERR_ESPNOW_* code. In 13 bodies, the credit of 46 arms rested only on such cases
  (`dependence-returns.json`; `stubdyn.py` records what a stub actually returns, a0 after the stub,
  because wave48's sequence models rewrite their result slots).
- **Labels and twins:** `wave48_callbacks.STUB_RETURNS` (24 exact sets) and `targets._w48_stub_domain`
  label such cases beyond domain, each with an in-domain twin. A twin keeps the impossible value's
  zero-ness, so an error path keeps a real error code.
- **Real-result cases:** two `mt_send` cases use the vendor-action results 0x3002 and 0x3012.
- **What remains:** the regrade recovers every arm except four, which the real callees make
  infeasible (`PROOF-infeasible-4.md`):
  - `esp_now_deinit` 0xc6 -> 0xd0 (`mt_deinit` only returns 0);
  - `mt_send` 0x10e -> 0x112 (the vendor-action send never returns -1);
  - `mt_set_peer_rate_config` 0x134 -> 0x184 and site 0x184 (the band is always 1).
- **Review:** independent review 31 (`infeasible-review-31/`) approved all four, rejected none, and
  derived the same return sets. The four sites are in `tools/infeasible_sites.json`.
- **Result:** coverage `esp_now_deinit` 3/8, `mt_send` 10/15 and `mt_set_peer_rate_config` 36/52
  (literal), all three strong. **No lowering: libespnow stays complete.** 51 receipts are
  re-recorded. The never-executed ratchet is unchanged (it counts exemption-table sites).

## libcoexist stub audit (wave45): no change (2026-12-19)

The method of the earlier stub audits, applied to libcoexist's 96 bodies (`libcoexist-stubs/`).
- **Result use:** a per-call-site check of the retail code (`a0use.py`) separates calls whose result
  the caller reads from calls whose result it ignores (28 of 108 direct call pairs ignore it, e.g.
  `coex_schm_unlock` in `coex_schm_change_phase`). Only the read results count.
- **Impossible results:** 39 bodies consumed read results the real callee cannot return (callees
  fed 1, 2, 0xa or unwritten slot words). Credit rested only on such cases in one body,
  `coex_core_pre_init` (0x62 -> 0x64 and 0x9a -> 0x4c: the failure arms of `coex_schm_init` and
  `coex_core_lock`, which real failure codes 0x101 / 0x103 also take). 0x2c -> 0x5a is flagged only
  because its cases later consume an impossible value.
- **Labels and twins:** `wave45_callbacks.STUB_RETURNS` (18 retail exact sets) and `ADAPTER_RETURNS`
  (ESP-IDF's semaphore wrappers return pdTRUE/pdFALSE). `targets._w45_stub_domain` checks the slot
  or, for a SEQ-sequenced callee, every sequenced value, labels the out-of-set cases beyond domain,
  and adds in-domain twins. `_is_in_isr` is not tabled: it returns the interrupt-nesting count.
- **OUTP** (`outp-cases.json`): the only arms credited through OUTP are the yield-from-ISR arms of
  `coex_core_lock` (0x38 -> 0x3a) and `coex_core_unlock.isra.0` (0x34 -> 0x36). Consistent cases
  (woken = pdTRUE with the semaphore result pdTRUE, as FreeRTOS produces) reach both. Cases with
  woken = pdTRUE and a failed or out-of-set result are labelled beyond domain, with twins.
- **Out-parameters:** `coex_core_event_duration_get` and `coex_core_pti_get` are the only stubbed
  callees with pointer out-parameters. The fill test (0x00, 0xff, random) changes no credited arm of
  their callers (`dependence-outparams.json`).
- **Regrade:** all 96 bodies equal the ledger. **No labels lose credit, no lowerings, no change.**

## libphy stub audit (wave43/wave44): no change, one stand-in replaced by a model (2026-12-19)

The same method, applied to libphy's 293 bodies (`libphy-stubs/`). The per-call-site check (`a0use.py`)
reads a disassembly that is not tracked. Regenerate it with
`riscv32-esp-elf-objdump -dr --no-show-raw-insn` on the pinned `esp_phy/lib/esp32c3/libphy.a`.
- **Result use:** 129 of 409 direct call pairs ignore the callee's result. `stub_retsets.py` gives
  exact sets for 6 stubbed callees whose result some caller reads (`retsets.json`). The rest are
  open (a load, entry or indirect marker). `start_tx_tone_step` is left out: its constant result is a
  register mask, and no caller reads it.
- **Impossible results:** 10 bodies consumed out-of-set results (`dependence-returns.json`), most of
  them `phy_get_rf_cal_version` (always 0x4d3) and `wait_freq_set_busy`. The credited arms of all 10
  are still reached by in-set cases. `register_chipv7_phy` was the widest: 51 of its 89 cases, and
  18 arms flagged before the in-set twins were counted.
- **Labels and twins:** `phy_stub_returns.STUB_RETURNS`, with callers from the retail relocations
  (`phy_stub_callers.json`). `targets._phy_stub_domain` labels the out-of-set cases beyond domain and
  adds in-domain twins. It leaves out bodies whose stubs are sequence models.
- **Out-parameters:** 8 stubbed callees store through an argument (`outparam-spec.json`, read from
  the retail stores). Their 13 callers were graded with every buffer filled with 0x00, 0xff and random
  bytes (`stuboutfill.py`). Credit changed in one place only (`dependence-outparams.json`):
  `txtone_linear_pwr`'s branch at 0x30, which tests `get_sar_sig_ref`'s second output.
  - The stub wrote neither output, so the branch read uninitialised stack. The harness fills the
    stack with the case index, so that value depended on the case number.
  - The retail callee always writes both outputs: `*sig = u - t`, or 0 when `u < t`, from
    `phy_param` halfwords 218 and 220. 26 of the 40 cases left a pair the callee cannot produce
    (`sar-sig-ref-before-model.json`, from `sarref.py`).
  - **Fix:** `wave43_callbacks.sar_sig_ref_model` computes both outputs as retail does, from two
    halfwords the case picks through the void stub's unused result word. Both arms now come from
    real outputs (0x32 in 26 cases, 0x36 in 14).
- **Regrade:** all 293 bodies equal the ledger, with the labels and the model. The 293 receipts are
  re-recorded at the oracle commit. **No lowerings, no change.**

## libpp gaps, batch 1: cases, proofs for review, and two withdrawn premises (2026-12-19)

The open sites of libpp's 16 partial bodies were checked against the private libpp leads first. Arms
that only a lead's trigger can reach are held (no tracked case; verify.py marks them "held
(private); see coordinator"):
- rcReachRetryLimit 0xa and 0x44;
- hal_crypto_set_key_entry 0x3a;
- ppRxFragmentProc 0x404.

**Two premises turned out false.** Both came from symbol-only writer scans. Variables reached through
a section anchor (`.LANCHORn`) were missed. Every writer claim here is now anchor- and addend-aware.
- **`g_mesh_is_started` is written.** `ieee80211_mesh_quick.o` stores it through `.LANCHOR4`:
  `ieee80211_mesh_quick_init` +0x164 stores 1 and `_deinit` +0x80 stores 0, reached from
  `esp_mesh_start`. Review 09's lemma M is withdrawn.
  - 12 infeasible sites are withdrawn: pm_allow_tx 0x18 0x22 0x2c 0x30 0x38; rcReachRetryLimit
    0x9c 0xa4; pm_tbtt_process 0x14e; lmacSetTxFrame 0xa2 0xb2; ppTxPkt 0x16c 0x1b0.
  - Mesh cases replace them where the arm is reachable.
  - ppTxPkt 0x16c/0x1b0 are argued again without the lemma (M' below).
  - `PROOF-started`'s lemma-M step is marked for re-argument. Its sites, pm_coex_tbtt_process
    0x7c, 0xf8 and 0x11e (review 11), are also withdrawn: no case reaches them, so they stay one-way
    until a lemma-free argument is reviewed.
- **`g_offchan_packet_lifetime` is written.** `wl_offchan.o` `offchan_action_tx_req` stores the public
  request's `wait_time_ms` through the section anchor (+0x22e).
  - The ppProcessLifeTime 0x84 infeasible site (PROOF-offlife) is withdrawn, and the arm is cased.

The lemma file, `strength/AUDIT.md`, audit-B/C/D, `PROOF-txmap` and `PROOF-started` carry a dated
withdrawal note.

**New in-domain cases:**
- **lmacSetTxFrame (wave39):** trc NULL (0x148). Mesh on with mesh_quick_init's `lmacConfMib`+8
  (768/1280): 0xa2 and 0xb2.
- **esf_buf_alloc_dynamic (wave31):** a type-7 RX copy of a 3-descriptor frame, len 4800 (0x124).
- **ppProcessLifeTime (wave41):** an off-channel action frame with lifetime 200 (0x84).
- **pm_allow_tx and pm_tbtt_process (wave42):** mesh on. pm_allow_tx 0x18, 0x22, 0x2c and 0x30; mesh
  twins with +468 clear for pm_tbtt_process 0x14e.

**Proofs for review (`libpp-gaps/`):**
- **`PROOF-lmacSetTxFrame.md`:** 6 sites. a1 provenance through the review-23 slot map (+232; the
  ROM reader also passes 0). `lmacConfMib`+46: its only writer has no header, so it is not public
  API (ruling 2026-12-17). 0x130: the local bit-22 re-test.
- **`PROOF-ppTxPkt.md`:** 0x130 (every flash caller and both ROM +172 readers pass kick 1). 0x16c and
  0x1b0 (M'): `ppMapTxQueue` returns 0/1 on every path. Its mesh callback,
  `esp_mesh_quick_funcs`+0x80 = `esp_mesh_pm_tx_data_process`, stores only 0 or 1.
- **`PROOF-ppCalTxAMPDULength.md`:** 0x46. Every caller, flash and the ROM +196 reader, tests the
  frame's trc first.
- **`PROOF-ppRxFragmentProc-0x66.md`:** every caller passes a dequeued frame it has already tested
  non-NULL.
- **`PROOF-hal_crypto_set_key_entry-0x5a.md`:** the copy buffer comes from `_wifi_malloc` → malloc
  → TLSF, which aligns every allocation to 4 bytes.

**Ledger (ledger_sync over the 852 bodies of wave31/39/41/42; receipts re-recorded at the oracle
commit):**
- **Lowered:** pm_allow_tx, strong → partial. 0x38 needs `g_mesh_is_root` to change between two
  reads, which the coordinator has not ruled on.
- **Lowered:** pm_coex_tbtt_process, strong → partial (13/16), from the three withdrawn sites.
- **Raised branch coverage:** esf_buf_alloc_dynamic 7→8/11; lmacSetTxFrame 18→21/27; pm_allow_tx
  1→5/6; pm_tbtt_process 12→13/18 (still strong); ppProcessLifeTime 5→6/8.

**Left open:**
- the review-25 provenance of ppEnqueueTxDone 0x0;
- ppTxPkt's TID/AC sites;
- esf_buf_alloc_dynamic 0x1d6 (the used-counter invariant);
- the TX word0 writer scan for ppProcessLifeTime's two hang arms.

**Dispositions to rule on:**
- ppAddTimCount and wDev_IndicateAmpdu have no caller. The latter's active binding is a ROM `ret`.
- ppResortTxAMPDU runs its ROM copy, so it belongs to the ROM-bound group (c).

## libpp dispositions: two no-c3-caller bodies; ppResortTxAMPDU to the ROM-bound group (2026-12-19)

These follow the coordinator's ruling of 2026-12-19 and are recorded in `libpp/dispositions.json`.
- **`ppAddTimCount`:** no reference outside its own body in the 11 pinned archives, no ROM symbol, no
  `pp_wdev_funcs` slot.
- **`wDev_IndicateAmpdu`:** `rom.ld` binds it to the ROM stub (0x400017c4). The stub jumps to a bare
  `ret` in rev3 and rev101, and nothing calls it in any revision. The libpp body has no reference
  (as in snowball 07's `wdevslots/NO-CALLER.md`).
- **`ppResortTxAMPDU`:** runs its ROM copy in both images, so it is handled with the ROM-bound
  bodies.

`libpp/refscan.py` is the anchor- and addend-aware reference scan. It counts relocations naming the
symbol, its section symbol or a `.LANCHORn` alias, with addends that land inside the function, and
data relocations too. Its controls (`ppTxPkt`, five callers plus `wdev_funcs_init`; the anchor
writes to `g_mesh_is_started` and `g_offchan_packet_lifetime`) are all found. Output:
`libpp/refscan.json`.

## libpp gaps: review 34 (2026-12-19)

The record is in `libpp-gaps/infeasible-review-34/`. Listings, extracted objects and the mutant
controls are not shipped; `reviewer/REGENERATE.md` rebuilds them. The reviewer's anchor-aware
`writers.py` found the `.LANCHOR4` mesh writes that name-only greps missed.

**Approved and added to `tools/infeasible_sites.json` (10 sites):**
- lmacSetTxFrame 0xc, 0x76, 0x80, 0x8c, 0x1b6 and 0x130;
- ppTxPkt 0x16c and 0x1b0 (M');
- ppRxFragmentProc 0x66;
- hal_crypto_set_key_entry 0x5a.

ppTxPkt 0x130 was already approved by review 14 (`PROOF-kick`).

**Approved on the static argument but not added:** ppCalTxAMPDULength 0x46. It waits until the
coordinator's residual is closed: can another task clear `eb`+36 between `ppProcessTxQ`'s NULL test
and the call?

**Proof corrections made:**
- The 0x46 ROM side now rests on ROM `ppProcessTxQ` being dead. The rev0/rev3 copies do not test
  `eb`+36.
- `lmacConfMib` is `.data`, `lmacInit` writes up to +39, and the recipe is now anchor-aware.
- The hal_crypto osi-table point now cites the 2026-12-18 `wifi_init_config_t` ruling and the
  opaque `wifi_osi_funcs_t`.

**Method note from the reviewer:** window-based ROM slot scans missed a back-edge reader. Use
flow-insensitive scans.

**ledger_sync:** lmacSetTxFrame goes partial → strong (21 cased plus 6 approved infeasible, 27/27).
Its receipt and the README libpp row are updated.

## libpp reach round on the bench board (2026-12-19): no candidate reached; 194 bodies dead in any C3 build

Coordinator-approved design: one session, five images, `C3_COVERAGE=libpp.a`. Results are in
`libpp/reach-20261219T0840/`: per image `run.json`, `outcome.json` and `coverage.json`, with the AP
identity, MACs and host paths redacted.
- **Radio:**
  - our own throwaway AP on the bench host's card (channel 1, HT20, TX power at the card's floor,
    reported 3 dBm);
  - the C3 at ≤10 dBm, with the new opt-in `C3_REACH_HOME_CHANNELS` keeping the channel phase and
    the SoftAP channel switch on channels 1 and 6;
  - no captures stored.
- **Afterwards:** the board's flash was restored to its factory image (read-back hash equal), the
  card was returned to managed and disconnected, and the session's build outputs were deleted.
- **Images:**
  - R1: reach chain (PS modes, TX-power steps, fixed rates, channels 1/6, restart);
  - R2: light sleep;
  - R3: PS broadcast probe. Inconclusive: the host traffic helper timed out on this card.
  - R4: SoftAP with the card as client. Source passed; the retail image failed its own diagnostic.
  - R5: R1 with `C3_ROM_OVERRIDE`.
- **Coverage:** every image completed its coverage dump, with no overflow.

**Result: 0 of the 371 libpp candidates were entered, in any image.** `classification.json` explains
why:
- **119 are linked but never entered.** These need targeted workloads.
- **252 are not in the image at all.** `C3_LINK_GROUP` links a replacement only when something
  references it.
  - **194 have no reference anywhere:** none in the 11 pinned archives (`libpp/refscan.py`), no
    `esp32c3` ROM linker entry or ROM symbol, and no C3-relevant ESP-IDF source mention. They are
    no-c3-caller candidates (hal_tsf 58, hal_pwr 55, pp 19, pm 11, lmac 10, pp_debug 9, trc 9, …).
  - 3 exist only as ROM-internal symbols.
  - The rest are referenced from code this firmware does not link: debug dumps behind
    `esp_wifi_statis_dump`, `esp_wifi_config_11b_rate`, `pm_beacon_offset_funcs_init`, and the
    CONFIG_PM-gated `wifi_pm_sleep_lock_*` slots in `esp_adapter.c`. These need the API or
    configuration that pulls them in.

## libpp: 193 no-c3-caller dispositions (2026-12-19)

The 193 libpp candidates in `reach-20261219T0840/classification.json` (`unlinked_no_reference.dead`)
are recorded in `libpp/dispositions.json` as no-c3-caller. Every one has:
- **No archive reference:** no relocation outside its own body in the 11 pinned archives.
  `libpp/refscan-dead.json`; control `ppTxPkt`, 7 references found.
- **No ROM entry:** no esp32c3 ROM linker entry and no ROM symbol in rev0/rev3/rev101.
- **No ESP-IDF mention:** no ESP-IDF source or header mention. `libpp/romidf_check.py` →
  `romidf-dead.json`; controls `ppRecycleRxPkt` (active in rom.ld) and `esp_wifi_statis_dump`
  (`esp_wifi.h`) found.

By member: hal_tsf 58, hal_pwr 55, pp 19, pm 11, lmac 10, pp_debug 9, trc 9, hal_mac 7, if_hwctrl 7,
and others.

**Correction to the round's classification:** `offchan_in_progress@lmac.o` was first counted as
dead, because its ledger key carries a member suffix. It is linked under the shared name
`offchan_in_progress`, and coverage credits the one hit to both it and libnet80211's whole
`offchan_in_progress`. A rebuild of R1's source image (dummy PSK; deleted afterwards) settles it: the
global `offchan_in_progress` comes from `offchan_in_progress.c` (wl_offchan.o's C), so the hit was
libnet80211's.
- lmac.o's copy is a local symbol in retail, linked here as `lmac_offchan_in_progress`.
- Its only caller is `lmacTxFrame`, on frames with TX_DISCARD set. So it is not a no-caller body, and
  it stays candidate.
- `coverage_report.py` matches keys by name with the member suffix stripped, so it never looked up
  the renamed symbol. The next round needs that mapping, or a JTAG breakpoint.

## coverage_report.py attribution audit and fix (2026-12-19)

`tools/coverage_report.py` credited a probe hit to every ledger key whose name matched once suffixes
were stripped. The audit:
- **Suffixed keys:** 26 ledger keys carry an `@member` suffix, and all are `candidate`. The one whole
  key with such a sibling, `offchan_in_progress`, rests on trace receipts from a libnet80211 caller.
  lmac.o's copy is static there, so those receipts are unambiguous.
- **Split-body pairs:** keys like `X` beside `X.part.N`, where the source labels the split body with
  its dotted name. The old lookup tried the stripped name first, so a hit on `X` credited
  `X.part.N`. Each pair was checked against the retail callers (`libpp/refscan.py`):
  - `rfrx_sat_rst.part.1` and `esp_mesh_set_ie.constprop.0.isra.0`: the receipt caller is a real
    retail caller of the split body. Confirmed.
  - `bias_dreg_i2c_set.part.0`: a trace receipt, not affected.
  - **`sc_decode_data.part.0`** (caller `sc_get_ssid_passwd`) and **`esp_mesh_clear_parent.part.0`**
    (caller `esp_mesh_nwk_task_deinit`): the caller calls only the base in retail. Not
    attributable.
- **Demoted whole → candidate** with `reach_receipts.demote` and a dated note: those two receipts are
  removed. Their coverage.json rows (two snowball-06 smartconfig rounds and the reach-06 libmesh
  round) are moved to an `ambiguous` list with the reason. README: libmesh 272 whole / 288
  candidate, libsmartconfig 80/22, total 2,648 / 5,673. Strength is unchanged.

**The fix:**
- A `key@member` is looked up by its own source's linked symbol (the source stem, e.g.
  `lmac_offchan_in_progress`).
- A split key is looked up by its exact dotted name first. The stripped name is a fallback only when
  no ledger key has that name.
- A symbol two keys would claim, or that the image defines twice, credits no key: it goes to
  `ambiguous`. That includes the ble_mesh normal and log-compressed twins.
- `tools/test_coverage_report.py` covers the duplicate-name controls. The pre-fix lookup fails 4 of
  its 5 tests.

## libpp JTAG reach of linked, uninstrumented bodies (2026-12-19): 2 promoted

The reach round's measurement check found 7 linked libpp candidates that `C3_COVERAGE` leaves
uninstrumented (startup-hang exclusions).
- **Not breakpointed (2):** `ic_ebuf_recycle_tx` and `lmacRxDone`. A normal image binds them to ROM
  (`A` symbols at their rom.ld stubs), so they belong to group (c).
- **Breakpointed (5):** at their own entry, during the round's R1 workload. Conditions were as
  approved: our throwaway AP on the bench card at its floor, channel 1, C3 ≤10 dBm, no stored
  captures, factory image restored with an equal read-back hash.
  - The tools: `jtag_breakpoints.py --attach`, which halts the running source image without a reset,
    and `jtag_reach.py --plain`.
  - **Promoted candidate → whole** by `reach_receipts.py promote` through the new `JTAG_PLAIN_RUNS`
    registry: `pm_sleep` (from `pp_timer_sleep_delay`) and `pm_rx_data_process` (from
    `ppRxProtoProc`).
  - **Not hit (3):** `lmacProcessTxseckiderr` (a key-id error path), and the connectionless
    wake-window and send-wake-null-on-channel bodies. A host-side USB core reset (gdb reset cause 21)
    ended the armed window during the source run, so they were watched only up to it. That
    correction is in `round.json`.

Evidence: `libpp/jtag7-20261219T104525/` (`reached.json`, `round.json`, and the redacted
`outcome.json`). README: libpp 551 whole / 369 candidate; total 2,650 / 5,671.

## Correction to the reach round's classification (2026-12-19)

The round counted a candidate as linked when its symbol appeared in the source ELF. **31 of the 119
names counted that way are absolute (`A`) symbols** bound by active esp32c3 rom.ld entries, so a
normal image runs their ROM copy. They belong to the ROM-bound group (c):
- the 29 among the round's "linked, not entered" list (e.g. pm_mac_sleep/wakeup, the wdev MAC
  sleep/bank/register helpers, the lmac retry and TXOP-queue helpers, ppRecycleAmpdu,
  ppResortTxAMPDU, ppGetTxQFirstAvail_Locked, wDev_GetNoiseFloor);
- ic_ebuf_recycle_tx and lmacRxDone.

**Corrected counts** (`classification.json`): 83 linked and instrumented C bodies, none entered; 5
linked but uninstrumented (the JTAG pass reached 2); 31 ROM-bound. Later rounds combine
`C3_ROM_OVERRIDE` with the targeted workloads for the ROM-bound group (R5 ran only the default chain).

## libpp: two esf_buf default handlers out of domain (2026-12-19)

`esf_buf_alloc_default_handler` and `esf_buf_alloc_dynamic_default_handler` are recorded in
`libpp/dispositions.json` as out of domain.
- **Caller types:** every call of `esf_buf_alloc` passes a constant buffer type in
  {1,3,4,5,7,8,9,10} (`libpp/esf_types_callsites.py` → `esf-types-callsites.json`, with the two
  forwarding rows read by hand).
- **ROM paths:** the ROM paths are a pure forwarder (`ic_ebuf_alloc`) or dead (ROM
  `wDev_IndicateFrame`, `esf_buf_alloc` and `esf_buf_alloc_dynamic`: unbound or eco7-only, their
  stubs unreferenced).
- **The dynamic handler's arm:** review 10 approved it infeasible.

`esf_buf_recycle_default_handler` depends on the buffer's own type byte (+26) and waits for the typed
buffer census.

## libpp image 1: the targeted reach round (2026-12-19)

This round used the opt-in `C3_TARGETED_WORKLOADS` image with `C3_COVERAGE=libpp.a`. It ran on one board against our own throwaway AP at the bench card's TX floor. Conditions:
- channels 1 and 6, HT20;
- C3 TX capped at 10 dBm;
- no stored captures;
- factory image checked before the round and restored after it, with a matching read-back hash.

The promiscuous and CSI callbacks only count frames; the image logs no frame contents and no neighbour identity.

**Result:** the source image passed. The retail image failed at the default chain's "reconnect after restart" step, which is a link flake: try 1 failed at the same step in both images.

Evidence is in `libpp/tw1-20261219T121447/` (`run.json`, the redacted `outcome.json`, `coverage.json`, `reached.json` and `round.json`). The JTAG run is registered in `tools/reach_receipts.py` `JTAG_PLAIN_RUNS`.

- **Promoted candidate → whole (3):**
  - `pp_timer_connectionless_wake_window` (caller `pp_timer_do_process`, coverage);
  - `pm_connectionless_wake_window_timeout` (caller `timer_process_alarm`, coverage);
  - `pm_connectionless_wake_window_timeout_process` (caller `pp_timer_connectionless_wake_window`, JTAG).

  README counts: libpp 554 whole / 366 candidate; total 2,653 / 5,668.
- **Entered but not promoted:**
  - `chm_set_snd_chan` (wl_chm.o) belongs to libnet80211, which is outside this lane.
  - `offchan_in_progress@lmac.o` falls under the receipts tool's fail-closed rule for static names defined in two objects, so it needs a JTAG check on the linked `lmac_offchan_in_progress`.
- **Not hit:** `lmacProcessTxseckiderr` and `pm_enable_send_wake_null_on_channel`.
- **G1:** the round saw no AMPDU frames, so `wDev_SnifferRxAmpdu` needs sustained downlink to the C3. That is open: a host-side UDP stream through our AP, at minimum power and on our own link only, in a later image.
- **Dropped step:** the Wi-Fi deinit/reinit step was removed. A reinit after deinit returned 0x1101 because the diagnostic's own Wi-Fi init cannot be recreated mid-run. It needs its own image, with deinit as the last step.

## libpp group A: power save, and the offchan JTAG check (2026-12-19)

These rounds follow the design the coordinator approved. The first finding was that all 14 class-A bodies are ROM-bound in a normal image, so they need an override image. Their gate is `CONFIG_ESP_PHY_MAC_BB_PD`: with it, ESP-IDF registers `pm_mac_sleep` as the MAC/baseband power-down callback, and light sleep runs the store and reload chain.

All rounds ran on one board with our own throwaway AP, under these conditions:
- NetworkManager AP at the bench card's TX floor; channels 1/6, HT20; C3 capped at 10 dBm.
- No stored captures.
- Factory image checked before each round and restored after, with a matching read-back hash.
- Credentials and builds deleted afterwards.

In all three rounds both images passed.

### Rounds
- **A1** (`libpp/ps-a1-20261219T135513/`): a normal image built with `C3_LIGHT_SLEEP` and `C3_PS_WORKLOADS`, which adds MAC/BB power-down, beacon-lost optimisation and BSS max idle. The workload:
  - the light-sleep phase;
  - listen interval 3 under max modem sleep;
  - 15 s idle, past the keep-alive time;
  - a 2 s beacon pause through the AP's wpa_supplicant (`STOP_AP` / `UPDATE_BEACON`; the board stayed associated);
  - automatic light sleep at that listen interval.
- **A2** (`libpp/ps-a2-20261219T140518/`): the same image, plus `C3_ROM_OVERRIDE_ONLY` set to the 13 class-A ROM-bound bodies.
  - None of the 13 is pending or in a hazard set. `pm_enable_sleep_delay_timer` stays on ROM under triage-02 hazard 2 and stays candidate.
  - `reached.json` is `romov_reach.py`'s report.
  - The override image's coverage of linked C bodies is not shipped and gives no receipt.
- **oc** (`libpp/oc-jtag-20261219T141517/`): the image-1 configuration with a JTAG breakpoint on `lmac_offchan_in_progress`. That is the linked name of `offchan_in_progress@lmac.o`, mapped by `reach_receipts.JTAG_LINK_NAMES` only because the entry's own source file carries that name.

### Promoted candidate → whole (25, libpp)
- **A1, coverage (13):**
  - `pm_beacon_monitor_tbtt_start`, `pm_beacon_monitor_tbtt_timeout`, `pm_beacon_monitor_tbtt_timeout_process`, `pp_timer_beacon_monitor_tbtt`;
  - `tsf_hal_get_time`, `tsf_hal_get_counter_value`, `empty_func_p_u32_r_void` (caller `pm_update_next_tbtt`);
  - `ic_get_keep_alive_time`, `pm_get_keep_alive_time`;
  - `pm_mac_sleep_init`, `pm_mac_sleep_deinit`, `wdev_mac_sleep_init`, `wdev_mac_sleep_deinit`.
- **A2, override coverage (11):**
  - `pm_mac_sleep` (caller `mac_bb_power_down_cb_execute`) and `pm_mac_wakeup` (caller `mac_bb_power_up_cb_execute`);
  - `wdev_mac_sleep`, `wdev_mac_wakeup`;
  - `wdev_mac_reg_store`/`_load`, `wdev_mac_special_reg_store`/`_load`, `wdev_bank_store`/`_load`;
  - `wdev_is_data_in_rxlist`.
- **oc, JTAG (1):** `offchan_in_progress@lmac.o` (caller `lmacTxFrame`).

README counts: libpp 579 whole / 341 candidate; total 2,678 / 5,643.

### Not reached, and not promoted
- **Not reached in A2:** `pm_disable_dream_timer` and `pm_is_waked`.
- **Entered but outside this lane:** `chm_set_snd_chan` (libnet80211), entered again in oc.

### Changes and bench notes
- **Reconnect retry:** the reconnect after `esp_wifi_stop`/`start` now retries up to three times. The attempt count is CANDINFO; the outcome stays CAND. Before the retry, a single rejected authentication failed 3 of 5 runs. In oc, retail needed a second attempt.
- **Bench note (rig quirk):** on the rig's MT7921 bench card, a hostapd BSS (the `wpa2-plain` profile) beacons but never answered the board's authentication: the board went auth → init (0x200), and hostapd logged no station frames. The NetworkManager AP on the same card, with the same cloned BSSID, works. The power-save rounds therefore use the NetworkManager AP, with DTIM at wpa_supplicant's default of 2. The `wpa2-plain` profile and `--ap-dtim` remain for other rigs.

## libpp group D: TXOP, AMPDU, aging, retry exhaustion (2026-12-19)

These rounds follow the coordinator-approved design. As with group A, the 11 bodies first listed are ROM-bound:
- 9 are overridable;
- `rssi_margin` and `ppResortTxAMPDU` are `rom_override.ROM_ONLY` and stay candidate.

### Rounds
- **D1** (`libpp/txop-d1-20261219T151309/`) is a normal image with `C3_TXOP_WORKLOADS`. After the default chain it runs:
  - AC_VI and AC_VO uplink;
  - a single-TID burst;
  - a 1 Mbps aging backlog;
  - five unencrypted ESP-NOW frames to the rig AP's address only, on channel 6 while the AP is on the home channel. All five failed for lack of an ACK, which is the intent.
- **D2** (`libpp/txop-d2-20261219T152303/`) is the same image with `C3_ROM_OVERRIDE_ONLY` set to the 9 overridable bodies and `C3_ROM_OVERRIDE_TABLES=c`.
  - The tables mode is needed because four of the nine are reached only through `pp_wdev_funcs`. Only the selected slots point at the C; every other slot stays ROM.
  - The tables mode is recorded in `run.json` and `round.json`.
  - The override image's linked-C coverage is not shipped.

Both rounds passed in both images, under the usual board and radio conditions. Reconnect retries were 0 per image in D1 and 1 per image in D2, so neither round is flagged.

### Promoted candidate → whole (2, libpp; D2 override coverage)
- `rcClearCurStat`
- `trc_SetTxAmpduState`

Both were called from ROM code through the C table. README counts are now libpp 581 whole / 339 candidate; total 2,680 / 5,641.

### Not reached
- **D2:**
  - `lmacReachLongLimit` and `lmacReachShortLimit`: retry exhaustion did happen.
  - `lmacRequestTxopQueue` and `lmacReleaseTxopQueue`.
  - `lmacDiscardAgedMSDU`, `ppRecycleAmpdu` and `ic_reset_rx_ba`.
- **D1:** none of the linked TXOP/AMPDU bodies was entered.

`lmacSetTxFrame` reaches the TXOP queue request only for frames whose descriptor flags and per-node state meet conditions that AC_VI/AC_VO uplink alone did not. Finding which writer sets them is open.

## libpp downlink image: legacy TXOP, downlink AMPDU, busy stop, heap-exhausted teardown (2026-12-19)

This round follows the coordinator-approved design.

**TXOP gate (desk scan).** `lmacSetTxFrame` asks for a TXOP queue only when the peer's rate-control PHY type is the non-HT legacy code. `ic_set_trc` writes that code at association from `ieee80211_phy_type_get`, and only rate-control code writes it. Every earlier round associated HT, so this image associates once in 11b/g.

### Rounds
- **DL1** (`libpp/dl-dl1-20261219T164112/`) is a normal image with `C3_DOWNLINK_WORKLOADS`, last in the default chain:
  - (i) An 11b/g association, negotiated as 11g, with AC_VI and AC_VO uplink.
  - (ii) The host sent ordinary Ethernet frames through our AP to the board for 8 s.
    - The count-only promiscuous callback saw about 2,400 of about 2,480 frames aggregated.
    - The AP's own status showed a TX block-ack session on TID 0. CANDHOST delba then tore it down.
  - (iii) `esp_wifi_stop` ran with uplink frames still queued.
  - (iv) The final restore, stop and deinit ran with the heap exhausted through `malloc` to about 300 bytes. All returned 0 in both images.
- **DL2** (`libpp/dl-dl2-20261219T164751/`) is the same image with `C3_ROM_OVERRIDE_ONLY` set to the 9 group-D bodies and `C3_ROM_OVERRIDE_TABLES=c`, as in D2.

Both rounds passed in both images. Reconnect retries were 0/0 in DL1 and 1/0 in DL2, so neither round is flagged.

The `rig_traffic.py` helper now sends without blocking. Earlier, a stalled AP queue made a 1 s send outlast the capture tool's 30 s limit; that was the old "time-outs on the bench card".

### Promoted candidate → whole (4, libpp)
- **DL1, coverage:** `ppCalTxopDur` (caller `lmacSetTxFrame`).
- **DL2, override coverage:**
  - `lmacRequestTxopQueue` and `lmacReleaseTxopQueue` (caller `lmacSetTxFrame`);
  - `lmacDiscardAgedMSDU` (ROM caller).

README counts: libpp 585 whole / 335 candidate; total 2,684 / 5,637.

### Not reached
- `ic_reset_rx_ba`, although downlink AMPDU happened and the AP tore its session down.
- `lmacStopTransmit` and `ppDirectRecycleAmpdu`, although frames were queued at stop.
- `hal_mac_fill_hwtxop`, `lmacProcessTxopQComplete` and `lmac_record_txtime`.
- `ppRecycleAmpdu`, `lmacReachLongLimit` and `lmacReachShortLimit`.

### Disposition
`pp_delete_task_manually` is now **rig-gap** (`libpp/dispositions.json`). It is an allocation-failure or queue-full arm of `pp_delete_task`. Step (iv) exhausted the heap and still did not reach it, and failing exactly that allocation needs fault injection the public API does not offer.

## libpp group C: TKIP and PMF (2026-12-19)

These rounds follow the coordinator-approved design. Group C bodies are all linked C, so each round is a single normal image. Both rounds passed in both images with no reconnect retries.

### Rounds
- **C1** (`libpp/sec-c1-20261219T175441/`) uses `C3_SECURITY_WORKLOADS` against our own TKIP-only NetworkManager AP. The AP had a throwaway PSK, was saved nowhere and was deleted on teardown. No fragmentation threshold was set on either side.
  - Under this option only, the station's threshold is WPA_PSK. The stack grades an RSN TKIP-only BSS as WPA_PSK and refused it at the default WPA2_PSK threshold.
  - The count-only callback saw about 936 TKIP data frames per image, **0 fragmented**.
  - Two more steps followed: a disconnect with uplink queued, and a stop while unacknowledged ESP-NOW frames to the rig AP's address were still retrying on channel 6.
  - The SoftAP-client step (`C3_SOFTAP_PMF`) ran on channel 6. The probe moves its SoftAP from the scan channel to the other home channel before the host joins; the coordinator accepted this as a bench channel.
- **C2** (`libpp/sec-c2-20261219T182031/`) uses `C3_SOFTAP_CLIENT`, `C3_SOFTAP_PMF` and `C3_SOFTAP_STAY`. The board SoftAP required PMF and stayed on channel 1. Our card was its only client:
  - it joined with PMF required;
  - it left with its own protected deauth;
  - it rejoined.

### Results
- **Promotions:** none.
- **Held:** `ppCalTkipMic`, `ic_obtain_key` and `hal_crypto_is_key_valid` are held (private); see coordinator.
- **Rig-gap** (`libpp/dispositions.json`, with the reasons and attempts):
  - `lmacStopTransmit` and `ppDirectRecycleAmpdu`. The drain analysis shows the final `esp_wifi_stop` idles the hardware queues before they are checked, and two busy-stop attempts failed.
  - `lmacProcessTxseckiderr`.
  - `ppTxFragmentProc`, `ppAssembleMicHdr`, `getle32`, `putle32` and `xswap`. Transmit fragmentation is not configurable through the public API.
  - `ic_is_mgmt_hwdecr_enabled`, `wdev_is_mgmt_hwdecr_enabled` and `hal_crypto_mgmt_rx_enabled`. They were not entered in C1 or C2.

## Pools S3 (libmesh): pinned iteration budgets for all 443 mesh_cases pools (2026-12-19)

- `case-manifest.json`: each of the 443 manifest `mesh_cases.py` entries now carries
  `--iters N --seconds 7200 --require-iteration-bound`. N is the last iteration of the
  manifest-seeded search that accepts a case, plus one. It is calibrated on the pool-calibration host with
  PYTHONHASHSEED=0 and a 2 h ceiling that no pool reached: 176 searches stopped complete and 266
  stale. `case_search.py`'s run summary now records `last_gain_iteration`; the pool bytes are
  unchanged.
- Every pool regenerated with its pinned budget is byte-identical to its calibration pool: 430
  pools. 13 bodies gain no case, so they have no pool. Per-pool record: `pools-s3/calibration.json`.
- Regrade of all 560 libmesh bodies with the pinned pools, against the development pools:
  - 555 identical (outcome and both-ways count);
  - 5 better, none worse: mesh_remove_myself_from_forwarding 10→11 and esp_mesh_compute_my_votes
    7→8; esp_mesh_remove_nonassociated_children (the open item above), mesh_fill_rmv_sub_child and
    esp_mesh_process_redundant_subchildren go from infrastructure_failure to accepted.
  - All 5 carry `strength_hold`: the pools are pinned now, but not yet domain-screened.
  - The ledger records only these 5. libmesh's `branch_coverage` counts are still unscreened. The
    other libmesh values a full sync would change (141 coverage raises) wait for the domain screen's
    per-body report, so each number is shown with its screened/unconstrained split.
- Tier-2 sample: `mesh_select_is_better_parent` (`case-pool-pins.json`).
  `tools/check-case-pools.sh` passes `--source` to `mesh_cases.py`, as it does to `sc_cases.py`.
- The 181 holds of the 2026-12-19 claims audit (`claims-audit/`) stay in place. Pinning makes the
  pools reproducible from a clean clone; lifting a hold also needs the libmesh domain screen.

## libpp power-save leftovers (2026-12-19)

### `pm_disable_dream_timer`: promoted candidate → whole
- **How it is reached.** It is ROM-bound, and the flash `pm_rx_data_process` calls it directly. The call happens when a station in power save receives the last DTIM-buffered group frame (More Data clear). A2 sent no group traffic, which is why it was missed there.
- **Round.** The round is `libpp/pm-p1-20261219T190028/`. It combined:
  - the existing `C3_PS_BCAST_PROBE` workload (modem sleep, with ARP broadcasts from our AP's own interface held for DTIM);
  - `C3_ROM_OVERRIDE_ONLY=pm_disable_dream_timer` with ROM tables.
- **Result.** Both images passed with no reconnect retries. The body was reached with caller `pm_rx_data_process`.
- **Counts.** README counts are now libpp 586 whole / 334 candidate; total 2,685 / 5,636.

### Parked: `pm_is_waked` and `ppCheckTxQIdle`
Both need a non-root mesh node in mesh power save:
- In flash, `pm_is_waked` is reached only on a non-root mesh node, from `ppProcessTxQ` and the `esp_mesh_*` power-save paths.
- `pm_sleep` calls `ppCheckTxQIdle` only on a non-root mesh node with a mesh power-save type set.
- The ROM readers of their table slots are unbound ROM copies.

The rig can build a two-node mesh (the meshscen rounds), so this is a matter of board availability, not a rig gap. They ride on the libmesh mesh power-save round.

## libmesh domain screen (i): stub results (2026-12-19)

A libmesh case is in domain only if each stub result the body reads is one the real callee can
return. The rest of the case still runs and compares, but it is labelled beyond domain
(`domain_label.py`), so its branch outcomes don't count. Code: `targets._w5x_stub_domain`. Test:
`tools/test_w5x_stub_domain.py`, including a negative control: with the no-twin rule removed, the
coupled and iterator tests fail.

- Screened: a callee the body calls and whose result it reads after the call
  (`w5x_stub_callers.json`, `tools/mesh_stub_callers.py`) and whose result set is exact
  (`w5x_stub_returns.json`, `tools/mesh_stub_returns.py`). 206 callees.
- Unconstrained: a stubbed callee whose result set is not exact. 218 callees. Their results stay
  as the cases set them, and they are listed per body. They are not counted as screened, and
  neither are the contents a coupled callee writes through its pointer arguments.
- Twins: a labelled case gets an in-domain copy with the slot set to a real result, unless a
  labelled callee is:
  - coupled: it stores through an argument pointer or into a global, transitively
    (`w5x_stub_coupling.json` "coupled", `tools/mesh_stub_coupling.py`; 193 of the 206 screened
    callees);
  - an iterator: the body calls it inside a loop, where the per-call sequence matters ("in_loop".
    25 bodies have a screened callee that is an iterator without being coupled).
  Setting only the return of such a callee is not a real callee outcome. Two first-pass twins
  showed this:
  - `mesh_xon_task_main`: xon_task_main returns 0 only on a path that also clears the caller's
    running flag through its third argument, and the caller then takes its stop path. A
    twin returning 0 with the flag still set read through NULL. That was a fixture gap, not a
    retail path.
  - `esp_mesh_scan_done_vote`: a constant ESP_OK from the scan record getters never ends the
    AP walk.
  Both bodies are accepted under the rule.

Regrade of all 560 libmesh bodies at the code commit, against the pinned-pool run (`pools-s3`).
The run was made twice, once as a desk run and once from a clean tree, with identical results.
- 2,030 cases labelled beyond domain, in 177 bodies;
- 390 bodies unchanged and 44 failing as before;
- 125 accepted bodies lose 870 both-ways sites in all, and none gain; `mesh_nwk_task_main` loses
  the most (293 → 5);
- `esp_mesh_process_options` goes from accepted to infrastructure_failure: without the
  out-of-domain cases, its fixture no longer reaches both outcomes of its branches.

Per body, `screen-1/report.json` gives:
- the screened, unconstrained and no-twin (coupled or iterator) callees;
- the cases labelled out;
- the outcome and both-ways count, before and after.

Ledger: only the 102 lowerings in screen-changed bodies are applied. 101 `branch_coverage` values
go down, with these strength and coverage changes:
- esp_mesh_get_rssi_threshold and esp_mesh_set_rssi_threshold go strong → partial;
- esp_mesh_process_options goes candidate → unverified (receipt: unreproduced).

Not applied, and listed with `held` in the report:
- 14 raises in screen-changed bodies: the ledger value is older and lower than even the screened
  value;
- 86 raises in other bodies;
- the 44 bodies already failing before the screen.
Raises need approval body by body. `strength_hold` entries stay partial. Screens (ii), arguments,
and (iii), globals, follow.

## libmesh domain screen (ii): arguments (2026-12-19)

A libmesh case is in domain only if one real call site could pass its whole argument tuple. This
applies on top of screen (i), with the same labelling: labelled cases run and compare, but their
outcomes don't count. Code: `targets._w5x_stub_domain`. Test: `tools/test_w5x_stub_domain.py`,
including a negative control: with the argument screen disabled, the argument tests fail.

- Call sites: `tools/mesh_caller_args.py` (`oracle/rv32/w5x_caller_args.json`) runs a forward
  dataflow over every direct call and tail call to a libmesh body in the pinned Wi-Fi and PHY
  archives: 1,468 sites. For each site it records each argument register as:
  - constants;
  - `addr`, a symbol's or stack slot's address, never NULL;
  - unknown, for a load, a computed value or the caller's own argument.
  Only registers the body reads count (`mesh_live_args.json`).
- Matching: a case matches a site when, for every read register, the site is unknown there or the
  case holds one of its constants. Where the site has `addr`, the case's value must point into
  the case's memory: 0x24 or NULL does not stand in for an address.
- Unconstrained bodies, with every case in domain: public API (85), address taken (66), no
  direct caller (150), a site that passes no constant in any register the body reads (244), and
  no live-argument row (1). A body can have several reasons.
- Twins: a labelled case's twin takes the arguments of the reproducible site that needs the
  fewest changes. A register that needs an address cannot be fixed, since the emulator cannot
  reproduce the caller's address, so a site requiring one gives no twin. A twin also passes
  screen (i): when a stub result is out of set too, the twin fixes both, and a coupled or
  iterator stub means no twin.
  - The first desk run made `mesh_ps_set_new_duty` an infrastructure failure. One of its twins
    took a1 = 0 from the site in `mesh_nwk_duty_post_event`, which passes two global addresses in
    a2/a3, but kept the case's a2/a3. That was a call no caller makes. The `addr` class and the
    in-memory rule above close that gap.
- Report (coordinator ruling): a register counts as screened only when every site passes plain
  constants in it. 51 registers in 45 bodies are screened. `addr` registers (141) and
  non-constant ones (126) count as unconstrained, like loads.

Regrade of all 560 libmesh bodies against the screen (i) run. The run was made twice, once as a
desk run and once from a clean tree, with identical results.
- 978 more cases labelled beyond domain, all by arguments, in 89 bodies;
- 438 bodies unchanged and 45 failing as before;
- 76 accepted bodies lose 231 both-ways sites in all, and none gain;
- `mesh_find_root_competitor` goes from accepted to infrastructure_failure: without the
  out-of-domain cases, its fixture no longer reaches both outcomes of its branches. Its receipt,
  like any failed one, lists no labelled cases, so the report shows its 9 screen-(i) labels as
  −9.

Per body, `screen-2/report.json` gives:
- the argument status: unconstrained reasons, or screened and unconstrained registers with the
  reason (`addr`, `non_constant`), and the number of sites;
- the labels by kind;
- the outcome and both-ways count, before and after.

Ledger: only the 62 lowerings in screen-changed bodies are applied. 61 `branch_coverage` values
go down, with these strength and coverage changes:
- esp_mesh_send_root_switch, mesh_coding_ie_key and wifi_event_id2str go strong → partial;
- mesh_find_root_competitor goes candidate → unverified (receipt: unreproduced).

Held, and listed in the report:
- 10 raises in screen-changed bodies: the ledger is older and lower than even the screened
  value. Among them, esp_mesh_lookup_route and print_txupQ_pending would go partial → strong,
  and esp_mesh_push_to_tcpip_queue unreproduced → partial;
- 72 raises in other bodies;
- the 45 bodies already failing.
All raises wait for screen (iii), then per-body approval.

## libmesh domain screen (iii): globals (2026-12-19)

Each field a libmesh body loads from a global must hold a value some in-domain writer stores. This
applies on top of screens (i) and (ii), with the same labelling. Code: `targets._w5x_stub_domain`.
Test: `tools/test_w5x_stub_domain.py`, including a negative control: with the globals screen
disabled, the globals test fails.

- Writer census: `tools/mesh_global_writers.py` (`oracle/rv32/w5x_global_writers.json`) runs a
  forward dataflow over every function in the pinned Wi-Fi and PHY archives. Registers carry a data
  object's address plus an offset, resolved through `.LANCHORn` and section-symbol aliases with
  addr-alias following, as in `anchorrefs.py`. A static with no symbol of its own (such as
  `mesh_tx_task`) is the section, named after it. The census records each store (offset, width,
  constants or unknown, writer) and each escape. 425 bodies read 162 objects.
- Escape makes the whole object unconstrained. Its address is:
  - passed to an indirect call, to a function outside the archives, or to a function that writes
    through that argument (`tools/mesh_stub_coupling.py --args-only`);
  - the destination of memcpy, memset and similar;
  - stored as a value (stack spills included), returned, or combined with a non-constant;
  - referenced from data.
  An object is also unconstrained when ESP-IDF C source names it, or when a C3 ROM linker script
  (any revision) names it: reason `rom`, since the census reads no ROM code.
- Fields: for each field a body loads (offset, width), the value set is zero plus the constants of
  the stores that cover exactly that field. It is checked only for `.bss` objects at a fixed arena
  offset, meaning the family's LAYOUT entry by symbol or by section. A field is unconstrained when a
  writer stores a non-constant, when stores of another width overlap it, when it is initialized
  data (the image's bytes are loaded there, not the case's), or when its object links at a floating
  address.
- Of the 921 distinct fields loaded, 14 are screened. 800 escape, 94 have a non-constant writer and
  13 are initialized data. Counted per body and field: 107 screened, 2,023 escape, 454
  non-constant, 46 initialized data.
- No twins. Writers set fields together, so changing one field could make a state no writer
  produces. A screen-(i) or screen-(ii) twin is withheld when the case also fails this screen.
- **Limit: "screened" means each field is individually realizable, not that the state is
  realizable.** Fields are judged one at a time. A case can combine values that are each stored
  by some writer but never coexist, and this screen cannot catch an arm that depends on such a
  correlation. Per the coordinator's rule, an arm counts as screened only if every field it reads
  is screened. There is no arm-to-field dataflow, so the report marks a body `fully_screened` only
  when every stub result, argument register and global field it reads is screened. 28 bodies
  qualify, listed under `summary.bodies_fully_screened`.

Regrade of all 560 libmesh bodies against the screen (ii) run. The run was made twice, once as a
desk run and once from a clean tree, with identical results.
- 796 more cases labelled beyond domain, all by globals, in 70 bodies;
- 456 bodies unchanged and 46 failing as before;
- 57 accepted bodies lose 299 both-ways sites in all, and none gain;
- `esp_mesh_clear_parent.constprop.0.isra.0` goes from accepted to infrastructure_failure: its
  fixture no longer reaches both outcomes of its branches. Its receipt, like any failed one, lists
  no labelled cases, hence the −4 stub labels in the report's totals.

Per body, `screen-3/report.json` adds the global fields read, each screened (with its values) or
unconstrained with a reason (`escape`, `rom`, `idf_source`, `non_constant`, `mixed_width`,
`initialized_data`, `floating`), and `fully_screened`.

Ledger: only the 56 lowerings in screen-changed bodies are applied. 55 `branch_coverage` values go
down, with these strength and coverage changes:
- mesh_bcn_change_timeout_process goes strong → partial;
- esp_mesh_clear_parent.constprop.0.isra.0 goes candidate → unverified (receipt: unreproduced).

Held, and listed in the report: 1 raise in a screen-changed body (esp_mesh_set_config 23→25/43),
66 raises in other bodies, and the 46 bodies already failing. With the three screens done, raises
go to the coordinator body by body.

What this means for libmesh: with 800 of 921 fields escaping, few bodies can ever be fully
screened. In-domain state has to come from real transitions: the next step is a chain harness, as
`sc_pipeline` is for libsmartconfig.

## libmesh domain screens: no held body is fully screened (2026-12-19)

No `strength_hold` body is fully screened (`screen-3/report.json`, `summary.bodies_fully_screened`:
28 bodies, all with 0 or 1 branch sites, none held). The 186 holds stay until the chain harness
gives those bodies real-state cases. The one fully screened partial body, `wifi_event_id2str`,
has an infeasibility proof for its site +0x6, awaiting review: `PROOF-wifi_event_id2str-0x6.md`.

## libmesh chain harness, P1: image, OS model, scheduler (2026-12-19)

`oracle/rv32/mesh_chain.py` (approved P0/P1 plan). Later phases add net80211 steps (frames, Wi-Fi
events, timers), capture, replay and stored cases, as `sc_pipeline.py` does for libsmartconfig.

- **Image.** All of `libmesh.a` is linked real. Its 100 outside functions become hooked returns
  (results from cited models, else 0), except four C-library routines, which are linked as plain C.
  Outside data objects get their defining member's initial bytes. `g_osi_funcs_p` points at a
  hooked OSI table in `wifi_os_adapter.h` order, preprocessed for the C3.
- **OS model and scheduler.** FreeRTOS semantics on one core: queues, semaphores, mutexes, event
  groups and a heap. The highest-priority ready task runs, FIFO among equal priorities. A task
  blocks only inside an OSI call, and a higher-priority wake preempts the running task. Time
  slicing among equal priorities and timeout expiry are later-phase steps.
- **Smoke chain** (`tools/test_mesh_chain.py`, tier 2):
  - `esp_mesh_init`, `esp_mesh_set_config` (an ordinary `mesh_cfg_t`) and `esp_mesh_start` return
    ESP_OK on the real archive;
  - start creates the five mesh tasks with retail priorities (MNWK 15, MTX, MTXON and MRX 13,
    MTXBLK 7). Each preempts the application task and runs until it blocks on its queue;
  - the network task takes start's message and requests a scan (`esp_wifi_scan_start`): the next
    legal step is the scan-done event.
  - The scheduler tests include a negative control: a FIFO-only scheduler fails them.
- **Models.** Every model cites its source. `mesh-chain-p1/model-dependent-chains.json` lists each
  model and the chains resting on it, so chains can be dropped if a model proves wrong.
- **Outside data writers** (`mesh-chain-p1/outside-data-writers.json`, from
  `tools/mesh_global_writers.py`'s new `writers` field; anchor-aware). For the 15 outside data
  symbols libmesh names:
  - `g_mesh_is_started` and `esp_mesh_appie` are written only by libnet80211's
    `ieee80211_mesh_quick_init`/`deinit`. `esp_mesh_ps_duty` is written by
    `ieee80211_mesh_quick_init` and by libmesh. These writes must become side effects of the outside
    calls that reach them (P2).
  - `g_log_level` is written by `esp_wifi_internal_set_log_level`: an application step.
  - `g_mesh_is_root`, `g_mesh_topology` and `g_mesh_self_organized` are written by libmesh only.
    But `net80211_data_ptr_init` stores the addresses of `g_mesh_is_root`, `g_mesh_topology`,
    `g_mesh_is_started` and `g_mesh_init_ps_type` in a pointer table. Writes through that table
    are not traced yet (open for P2).
  - `WIFI_MESH_EVENT` and `g_mesh_self_organized` are initialized data: the image now uses their
    defining member's bytes, not zero.
  - Not tracked by the census:
    - `WIFI_EVENT` is an event-base identifier defined in ESP-IDF `wifi_init.c`; libmesh only
      passes it on.
    - `g_wifi_global_lock` is C3 ROM data (`esp32c3.rom.ld`), modelled as a valid mutex.
    - `is_esp_mesh_assoc` is a libnet80211 function that libmesh puts in a callback table (now
      stubbed as a function).
    - `g_osi_funcs_p` points at the harness's OSI table.
    - `esp_mesh_quick_funcs` is a libnet80211 table that libmesh fills with callbacks; the image
      gives it its member's initial bytes.

## libpp remaining items: desk gate analyses (2026-12-19)

- **`lmacReachLongLimit` and `lmacReachShortLimit` are no-c3-caller** (`libpp/dispositions.json`). Their only references are table slots, and only ROM `lmacDiscardMSDU` and ROM `lmacEndFrameExchangeSequence` read those slots. Both readers are unbound in a normal image. Neither is called from anywhere in ROM rev0, rev3 or rev101: each is referenced only by its own jump stub, and nothing references the stubs.
- **`lmac_record_txtime` joins group E (FTM)**, deferred with it. `lmacTxDone` calls it only when `g_wifi_menuconfig` word +64 has bit 3 set. That word is `feature_caps`: the FTM and BSS max idle checks read bits 2, 3 and 8 of the same word, matching `CONFIG_FEATURE_*_BIT`. Bit 3 is `CONFIG_FEATURE_FTM_RESPONDER_BIT`.
- **`pm_is_waked` and `ppCheckTxQIdle` stay parked** until a two-node mesh round with a second board of the same kind.
  - The new opt-in mesh scenario g makes this board the non-root child of a stock fixed root, with mesh power save.
  - With an ESP32-C6 as the stock root, the mesh did not form in two attempts. In the second attempt the child joined with power save stopped and the root ran without it.
  - The child's network search never saw a mesh AP from the root.
  - Both boards were restored to their factory images, with read-back.
