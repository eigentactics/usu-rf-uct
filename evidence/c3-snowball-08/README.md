<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# ESP32-C3 snowball 08: libmesh.a

There are 560 bodies. 489 are outstanding:
- candidate: 162 strong, 186 partial, 25 unreproduced and 2 revoked;
- whole: 94 partial, 19 unreproduced and 1 revoked.

libpp (the C3 reach lane's libpp sections: gaps, dispositions, reach rounds and board images) is in [`libpp/README.md`](libpp/README.md).

libphy (the C3 reach lane's libphy sections: dispositions, JTAG and coverage reach, calibration states, stub audit) is in [`libphy/README.md`](libphy/README.md).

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
has an infeasibility proof for its site +0x6: `PROOF-wifi_event_id2str-0x6.md` (awaiting review on
2026-12-19; reviewed since in `infeasible-review-41/`, and the entry is `strong`).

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

## libmesh chain harness, P2 step 1: outside-written globals (2026-12-19)

- **The pointer table: ROM only reads.** `net80211_data_ptr_init` (libnet80211) stores the
  addresses of `g_mesh_is_root`, `g_mesh_topology`, `g_mesh_is_started` and `g_mesh_init_ps_type` in
  `g_mesh_*_ptr`, which are ROM data (`esp32c3.rom.ld`). Only that function references them in
  the pinned archives. In the C3 ROM ELFs (rev0, rev3, rev101), every load of those pointers is
  followed directly by a read through them (`lbu`/`lw`), in the `pm_*`, `pp*` and `lmac*`
  functions and `ieee80211_encap_esfbuf`. There is no store through them, none is passed on, and
  no store hits the pointer words. So nothing outside libmesh writes these globals through the
  table.
- **`g_log_level` = 3** from startup. `esp_wifi_init` → `esp_wifi_set_log_level`
  (`wifi_init.c`) passes the level for `CONFIG_LOG_MAXIMUM_LEVEL`, which by default equals
  `LOG_DEFAULT_LEVEL` = INFO (`log/Kconfig.level`). libnet80211's `esp_wifi_internal_set_log_level`
  stores it unchanged: `WIFI_LOG_INFO` = 3 (`esp_private/wifi.h`). This is a model, not a step:
  the setter is `esp_private` (coordinator ruling).
- **`ieee80211_mesh_quick.o` is linked real** (libnet80211; graded nowhere, so no libnet80211
  ledger effect). It defines and writes the mesh globals libmesh reads (`g_mesh_is_started`,
  `esp_mesh_appie`, `esp_mesh_ps_duty`, ...). libmesh reaches it through
  `esp_wifi_vnd_mesh_init`/`_deinit`, which post an ioctl whose handler
  (`wifi_mesh_ie_init_progress`/`_deinit_progress`) calls
  `ieee80211_mesh_quick_init(a0, a1, a2 != 0)` or `ieee80211_mesh_quick_deinit(a0)`. The ioctl
  runs its handler while the caller waits (reviews 28/33/36/38), so the model (`VND_MESH`) runs
  the real target to completion before the caller resumes. Only libmesh's path is modelled
  (Wi-Fi initialised and started, non-NULL arguments); anything else ends the chain as
  unmodelled.
- **Smoke chain after start:** `g_mesh_is_started` = 1 and `esp_mesh_appie` set, both by the real
  `ieee80211_mesh_quick_init`; `g_log_level` = 3. The models used are listed in
  `mesh-chain-p1/model-dependent-chains.json`.

### P2: the real scan path is deferred

A beacon heard during a scan reaches libmesh through libpp `ppRxPkt` → libnet80211 `sta_rx_cb` →
`sta_input` → `sta_recv_mgmt` → `ieee80211_parse_beacon` / `scan_parse_beacon`. `sta_input`
needs the station interface's node state in `g_ic`, which only net80211's own Wi-Fi init and start
build. Running that path for real would mean linking and running much of net80211's
initialization (about 233 outside symbols with libmesh, against libmesh's own 96), or
hand-building `g_ic` and the node, which is transcription. The harness therefore drives frames
into libmesh's own entries in `esp_mesh_quick_funcs`, with cited argument-shape models, and
models the scan getters. The real path waits for a reason to run net80211 init for real (for
example the Rust net80211 work).

### P2: callers of `esp_mesh_quick_funcs`, and one more no-c3-caller proposal

Every libmesh entry in `esp_mesh_quick_funcs` (offsets 0–124, and the power-save sub-table at +128)
has a caller in libnet80211 or libpp. Callers load the table in three ways: by name plus an
offset, by a relocation addend (`esp_mesh_quick_funcs+0x80`), or through the ROM pointer
`g_esp_mesh_quick_funcs_ptr`.
- The six `is_esp_mesh_*` parsers (offsets 80–100) are called by `ieee80211_parse_beacon` with a
  pointer to an IE in the received frame.
- The ROM copies of `sta_input` and `pm_on_beacon_rx` also load the table (offsets +28, +40,
  +148), but both are dead on the C3: their ROM bindings are commented out, and nothing in ROM
  calls them or their stubs or holds their addresses. The flash copies in libnet80211 and libpp are
  the live callers of those offsets.
- Offset 124, `esp_mesh_pm_rx_beacon_process`, has no caller. Its only reference is its address in
  the table, and no code anywhere, in any pinned archive or ROM, by any of the three forms or
  anchor-aware, loads or calls that slot. It is added to `dispositions.json` as a no-c3-caller
  proposal, with the full search record. It is not a held body, so the disposition closes reach
  only, and strength stays as the domain screens leave it (partial).

## libmesh chain harness, P2: frames, scan, scan-done (2026-12-19)

`oracle/rv32/mesh_chain.py`. The models are listed with their citations in
`mesh-chain-p2/review-package.md`, for one independent review. Chains record the models they use
(`mesh-chain-p1/model-dependent-chains.json`).

- **Caller tasks.** Calls are made by a caller task: the application (priority 1), the Wi-Fi task (23,
  libpp `pp_create_task`), or the event task (20, ESP-IDF `ESP_TASKD_EVENT_PRIO`). Idle callers are
  blocked. Nested real-code calls (`VND_MESH`) are tracked per task.
- **Frames (option b, not connected).** A beacon step runs libmesh's own entries from the real
  `esp_mesh_quick_funcs`, on the Wi-Fi task: `check_vnd_ie`, the IE classifiers in
  `ieee80211_parse_beacon`'s order, then `esp_mesh_parse_beacon` with the arguments `sta_recv_mgmt`
  passes when not connected. "Mesh on" is the real `g_ic`+116, which the real
  `ieee80211_mesh_quick_init` sets.
  - IE bytes are free (a peer's IE is received bytes). libmesh's own IE builders will supply seeds,
    never a restriction.
  - **Under-approximation:** only well-formed frames are built (every IE inside the frame), so the real
    IE walk would never stop early on them. This means fewer cases, never out of domain.
  - Deferred, because they need net80211 node or connection state: the connected case;
    `sta_recv_assoc`'s calls; the AP side's `parse_ps_ie`.
- **Scan.** libmesh's `esp_wifi_scan_start` starts a scan. Beacons delivered during it build the AP
  list, as `scan_add_ssid` does (`SCAN_MODEL`), including the mesh-IE copies and their power-save
  condition. A scan-done step posts `WIFI_EVENT_SCAN_DONE` to the handlers libmesh registered, on the
  event task. The scan getters are modelled at their boundary from the retail code (`GETTER_MODELS`).
  The 0x3001/0x3002 errors follow the Wi-Fi state (a step choice), never free results.
  - Under-approximations: one entry per BSSID per scan; primary channel from the step, second 0,
    authmode open; IE copies only from bytes inside the frame.
- **Smoke chain** (tier 2):
  - init, set_config and start;
  - a plain beacon during MNWK's scan adds one AP;
  - scan done runs `mesh_wifi_event_cb` once on the event task;
  - MNWK reads the list and, finding no mesh AP, scans again;
  - no fault.
- **Event bases.** NULL is `ESP_EVENT_ANY_BASE`, so `WIFI_EVENT` and `WIFI_MESH_EVENT` now point to
  distinct strings, as `ESP_EVENT_DEFINE_BASE` makes them. With both NULL, the harness had been
  registering libmesh's two handlers for every base. That was caught by a duplicate dispatch.
- **Open item:** outside data whose initializer is a relocated pointer reads as raw bytes (0). The image
  lists these objects. `WIFI_MESH_EVENT` is modelled. `g_wifi_nvs` (libnet80211's NVS state pointer)
  is NULL in the harness: no chain dereferences it yet, and it needs a model before one does.

## libmesh chain harness, P3: event loop, Wi-Fi interface state (2026-12-19)

`oracle/rv32/mesh_chain.py`. The models are in `mesh-chain-p3/review-package.md`.

- **Event loop.** A bounded queue (32), and a blocking post when it is full. The loop task dispatches by
  priority. A test fills the queue and has the Wi-Fi task (above the loop) post a 33rd event: the poster
  blocks, the loop drains, and the post returns ESP_OK. libmesh's own mesh events (`wifi_mesh_event_post`)
  now go through the loop instead of being dropped.
- **Wi-Fi interface state.** Mode changes and `esp_wifi_start`/`stop` post the STA and AP START/STOP
  events in libnet80211's order. The initial Wi-Fi state is a step choice among the legal public-API
  orders.
  - The smoke chain shows libmesh's own sequence. `esp_mesh_init` sets APSTA, which posts AP_START before
    libmesh registers its handler, so no handler runs. During start, MNWK's
    `mesh_process_parent_organized` sets STA, which posts AP_STOP, and libmesh handles it.
  - With Wi-Fi inited but not started, mesh init, config and start still succeed:
    `esp_wifi_vnd_mesh_init` gets 0x3002, and `esp_mesh_start` still returns ESP_OK.
- **AP station events.** Legal only while the AP is up. After start, libmesh has dropped the AP, so
  libmesh's handling of station joins is reached through the connect flow (P4).
- **Guards.** `g_wifi_nvs` (unmodelled pointer data) and the `scan_done` bound bypass end a chain as
  unmodelled rather than letting it proceed on an unmodelled state.
- **Open:**
  - whether `scan_cancel` posts SCAN_DONE (through `chm_cancel_op` → `scan_op_end` → `scan_done`);
  - the STA connect/disconnect flow (P4), including the received deauth/disassoc reason pass-through.

## libmesh chain harness: review 41 and its corrections (2026-12-19)

Review 41 (`infeasible-review-41/REVIEW.md`) checked the P2 models. Verdicts:
- rejected: BEACON_MODEL, SCAN_MODEL and GETTER_MODELS, each admitting states retail cannot reach;
- approved with changes: VND_MESH and the events model;
- approved: the data models, and the `wifi_event_id2str` +0x6 infeasible site.

The harness's own tests caught 1 of the reviewer's 6 model mutants.

- **Corrections.** All of them are in `oracle/rv32/mesh_chain.py`. They are listed with their citations
  in `mesh-chain-p3/review-package.md` section 2, for re-review. Highlights:
  - frames are built only if they pass `sta_recv_mgmt`'s drop gates;
  - net80211's vendor-IE pre-filters run in retail order, and the type-7 skip is gated on LR mode;
  - the scan list is RSSI-sorted and honours libmesh's scan config;
  - a scannum counter, the getter return values, the scan-done payload and the retail handler dispatch
    order are corrected;
  - a guard covers the nested VND handler.
- **Model fact tests.** `tools/test_mesh_chain_models.py` has one tier-1 fact test per retail fact (20),
  each with a negative-control mutation it must reject. Tier 2 re-derives the classifier order and the
  vendor OUIs from the pinned libnet80211. No chain is stored until the re-review passes.
- **`wifi_event_id2str` +0x6.**
  - The site is approved as infeasible: its only caller passes event id 1. It is entered in
    `tools/infeasible_sites.json`.
  - The body goes partial → strong (coordinator-approved). Its one branch site is one-way and
    reviewed-infeasible.
  - It is not a held body.

## libmesh chain harness P4a: the disconnect-reason model (2026-12-19)

`DISCONNECT_REASON_MODEL` gives the `WIFI_EVENT_STA_DISCONNECTED` reason byte libmesh reads when a peer
sends a deauthentication or disassociation, or fails an association. The value comes from
`oracle/rv32/reason_sweep.py`, which runs libnet80211's `ieee80211_sta_new_state` alone, with every callee
stubbed, over all 65,536 codes in each state net80211 passes them. Results:
- connected: the reason is the code's low byte;
- authenticating or associating: a few low bytes keep their value, most map to 202 or 203, and two
  (0 and 39 while associating) post no event.

The assumptions about the rig's zeroed state are stated with the table, together with the knob sweep
showing the reasons do not depend on them. Tier-1 fact test with a negative control; tier 2 re-runs the
sweep. Review package: `mesh-chain-p4/review-package.md`. The connect and disconnect steps follow in
later P4 batches; no chains are stored yet.

## libmesh chain harness: review 42 and its corrections (2026-12-19)

Review 42 (`infeasible-review-42/REVIEW.md`):
- **Rejected:** the event-loop, Wi-Fi-state and AP-station models.
- **Corrected:** review 41's dispatch-order prescription. esp_event dispatches in registration order.
- **Test adequacy:** the tests caught 4 of its 17 wrong mutants.

Corrections:
- the event-loop rules (self-post, poster wake, preemption after model posts, registration guards, MESH_EVENT
  posts);
- `esp_wifi_get_mode` and `esp_wifi_scan_stop`;
- the AP station event now ends the chain until P4 models association;
- page 0 is unmapped and the g_ic vif pointers are guarded;
- the beacon SSID source in walk order, and no DS IE or channel outside a scan;
- scan-start guards;
- the getter check order.

The tests are now written test-first. The reviewers' mutants form a tracked tier-2 suite
(`tools/mesh_chain_mutants.py`, `tools/test_mesh_chain_mutants.py`) that must kill every mutant; all 24 are
killed. The re-review package is `mesh-chain-p3/review-package.md` section 3. No chains are stored.

## libmesh domain screen (iv): image loads, and labelled mismatches reported (2026-12-20)

The 5 libmesh behaviour-failure bodies were regraded after screens (i)–(iii). No C bug was found: every
mismatching case was beyond domain. Two kinds of case accounted for all of them:
- **A stub result the callee cannot return,** already labelled by screen (i).
- **A pointer the case made up into the image.**
  - `scan_result_print`: an IE pointer of 0x2bb59.
  - `mesh_select_router`: a node pointer 2 bytes off a real node, whose misaligned `next` read
    assembles 0x10000.
  - `esp_mesh_parse_conflict_assoc_ie` and `_mesh_roots_process_conflict_table`: a case-made pointer
    into `.text`.

  Retail and candidate then read their own, different, image bytes.

Two coordinator rulings followed:
- **Screen (iv), image loads.** A data load by retail into the image's code, or into read-only data
  through a case-supplied pointer, labels the case. The details are in `oracle/rv32/image_load.py`.
  The ranges come from the linked image and the mapped code window, and misaligned reads are
  included. Tests are in `tools/test_image_load.py`, with negative controls and a source mutant per
  fact.
- **Labelled mismatches are reported, not failing.** In `verify.py` (`domain_label.mismatch_fails`),
  a labelled case's behaviour mismatch goes to `beyond_domain_mismatches` and does not fail the body.
  Unlabelled mismatches and infrastructure errors still fail.

The label rules and the rule change are packaged for their own review: `screen-4/review-package.md`.

### Regrade of all 560 libmesh bodies (`screen-4/report.json`)

The baseline is main's verifier on the same pinned pools; the regrade was made from a clean tree at
the code commit and matches the desk run.
- **Labels:** 21 cases labelled by image loads, in 11 bodies, none of them base cases.
- **Reported mismatches:** in 8 bodies.
- **Outcomes:** 6 bodies go behavior_failure → accepted. 2 go behavior_failure → infrastructure_failure:
  without the beyond-domain cases their fixtures lack both outcomes of some branches.
- **Ledger, applied:** 4 `branch_coverage` lowerings in screen-changed bodies:
  - esp_mesh_ap_list_clear 3/7 → 2/7;
  - esp_mesh_compute_my_votes 8/9 → 0/9;
  - esp_mesh_process_redundant_subchildren 17/31 → 15/31;
  - ieee80211_is_mesh_roots_valid 8/9 → 7/9.
- **Held for per-body approval (raises):**
  - _mesh_roots_process_conflict_table, mesh_select_router and scan_result_print: unreproduced →
    partial;
  - esp_mesh_ap_list_update_invalid, esp_mesh_best_effort_tx and mesh_select_parent: revoked →
    partial;
  - mesh_recv_process_flag: branch coverage 4/14 → 10/14.

  Several of these rows also carry a lower `branch_coverage`, held with them.
- **Not applied:** the coverage → unverified changes for the two bodies that were already failing
  before this screen.

### Review 45: only realized labels excuse a mismatch (2026-12-20)

Review 45 (screen-4 package) found that screens (i) and (iii), and in part (ii), label a case statically:
- by whether the body could call the stub or read the field;
- not by whether this case's run does.

1,379 of 3,720 stub and global labels never happen on the retail run, and 1,267 of those cases (131 bodies) are
fully in domain. So in-domain branch outcomes were dropped, and the mismatch rule could have excused a real
bug. None was hidden: every excused mismatch had a screen-(iv) code load on the same run.

Corrections:
- `mismatch_fails` now excuses a behaviour mismatch only when a label is realized on the case's retail run.
  Today that is only screen (iv)'s code load.
- Screen (iv)'s read-only-data branch is dropped: it labelled retail's own constant loads (R3).

The libmesh regrade at the code commit is unchanged: 519 accepted, 41 failing, and 17 excused mismatches in 8
bodies, all realized code loads. There are no ledger changes.

Path-sensitive (dynamic) labels for screens (i)–(iii) come next, with a regrade that will return the
unrealized cases' outcomes.

### Path-sensitive labels (review 45 R1, 2026-12-20)

Screens (i)–(iii) now attach conditions, and the retail run decides which happen (`oracle/rv32/label_realize.py`):
- a stub's actually delivered result (R4);
- a global field read with an out-of-set value;
- arguments the body uses, tracked by register provenance, with log-only uses excluded (R5).

Only realized conditions label a case or excuse a mismatch, and unrealized conditions are recorded per case.

The regrade of all 560 libmesh bodies:
- 78 bodies gain 276 both-ways sites, and `esp_mesh_process_options` becomes accepted;
- 2 bodies lose sites to newly realized labels;
- of review 45's 1,267 unrealized cases, 989 are no longer labelled.

The 2 lowerings are applied; `esp_mesh_flush_scan_result` goes strong → partial. The 79 raises are held for
approval. The package is `screen-dyn/review-package.md` (review 47), and the per-body detail is
`screen-dyn/report.json`.

### Review 47: only code loads excuse a mismatch again (2026-12-20)

Review 47 (screen-dyn) found that realization is sound in one direction: no unrealized condition hides an
out-of-domain state (12,562 counterfactual substitutions, 0 differences). In the other direction it
over-realizes:
- a stub value that is delivered but then discarded counts;
- an argument still live at any call or return counts.

So a real C mutant was accepted. Mutant A deletes `esp_mesh_ap_list_clear()` from
`mesh_nwk_process_nvs_settings`, and its 9 mismatches were excused.

Until consumption-based realization (R-A), callee arity (R-B) and divergence-tied excuses (R-C) land:
- `mismatch_fails` excuses only screen (iv)'s realized code loads;
- realized stub, global and argument labels still drop branch outcomes, but excuse nothing.

Mutants A and B (`candidate_monitor_timer_start` returning 0x5a5a instead of its tail call) are tier-2
controls that must fail. Both now fail. The libmesh regrade is unchanged: 520 accepted, 40 failing, and 17
excused mismatches in 8 bodies, all realized code loads.

The coordinator approved review 47's recommendation, minus three raises, and 76 raises are applied. They
were graded at the step-1 commit e278dc91 with the code-load-only excuse, and the outcomes are identical to
the screen-dyn regrade.

Strength changes:
- partial → strong: mesh_bcn_change_timeout_process. mesh_ps_set_new_duty and mesh_select_parent_try_layer stay partial: their
  branch coverage rises, but strong needs their verify.py exemption sites proven (the tier-1 strength audit);
- unreproduced → partial: _mesh_roots_process_conflict_table, esp_mesh_process_options (whose coverage
  also goes unverified → candidate);
- revoked → partial: mesh_select_parent.

The other 70 raise branch_coverage only.

Still held:
- mesh_nwk_process_ie_change and print_txupQ_pending (partial → strong with falsely labelled cases), until
  R-A/R-B;
- mesh_add_invalid_rc (the libmesh fence).

The 15 bodies whose code only over-realized labels reach carry an audit note and are re-graded after
R-A/R-B (`screen-dyn/report.json`).

README: libmesh 115 strong, 400 partial, 43 unreproduced, 2 revoked, 3,054 both-ways; totals 6,128 strong,
1,789 partial, 300 unreproduced, 7 revoked.

## libespnow refresh: census, hook audit, value check; mt_get_lmk 0xa proven (2026-12-21/22)

The libnet80211 refresh and fixture-hook-audit method, applied to libespnow (`libespnow-refresh/`).
- **One-way sites.** All 196 at the base are approved. No body was partial.
- **Hook audit.** 0 hits in 1,053 tracked runs. A deliberate hook mutation was caught (positive
  control).
- **Value check.** No arm takes a value retail cannot produce. 2 counted arms in 2 bodies, and 1 more
  site, are held (private); see coordinator.
- **Pool-only arms.** 25 counted arms are reached only by the searched pools. 24 are in domain: lazy
  lock creation and public arguments. One is not: `mt_get_lmk` 0xa with a0 NULL, whose only caller
  tests a0 first. That case is labelled in `oracle/rv32/domain_overrides.json`.
- **Ledger.** `mt_get_lmk` went from 3/5 strong to 2/5 partial. Review 69 (2026-12-22) then approved
  `PROOF-mt_get_lmk-a0.md`, and the body is strong again at 2/5. libespnow is 51/51 strong.
