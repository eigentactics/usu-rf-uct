<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libbtdm_app desk 1: every outstanding BT controller body (2026-12-21)

**Scope.** Every `libbtdm_app.a` ledger entry whose coverage is not `whole`: 930 entries. The
ledger spells the archive two ways, with the same `archive_sha256` (2c503e2f…) and disjoint keys:
- `libbtdm_app.a`: 1,175 entries, 683 outstanding;
- `components/bt/controller/lib_esp32c3_family/esp32c3/libbtdm_app.a`: 340 entries, 247 outstanding.

They are one pinned archive, not duplicates; this pass covers both. The C3 archive holds no BR/EDR code: no member
or defined symbol has a Classic name (`lm_`/`ld_`/`lc_` link manager or controller, BR/EDR, SCO/eSCO,
inquiry, page, sniff; the only hits are the LE `llc_disconnect.o`, the variable `lc_mem_addr` and the
LE command `hci_set_evt_mask_page_2_cmd_handler`), so no body is Classic-only. No earlier BT disposition file
exists (`evidence/**/dispositions*.json` names no libbtdm_app body).

This is a desk pass only: no board round, no ledger change. The records are `desk-1.json` (every
entry, with its verdict) and `dispositions.json` (the proposals, in the snowball format).

| Verdict | Entries | Short form |
|---|---:|---|
| board proposal (flash body, live) | 280 | `board` |
| live, but the C cannot replace a static retail body | 1 | `open-static` |
| ROM-bound, live under the override caller set | 355 | `rom-bound` |
| held (private; see coordinator) | 125 | `held` |
| **no-c3-caller** (proposed) | 95 | |
| **disabled-by-esp-idf** (proposed) | 73 | |
| ROM-bound, no C caller even under override, ROM copy reachable | 1 | `rom-equiv-debt` |

## Domain used (ruled 2026-12-21)

The project domain is ESP-IDF's default sdkconfig, where `CONFIG_BT_ENABLED` is n and no
libbtdm_app body links at all. Earlier BT work did not use that: the reach rounds (c3-reach-03/09/10)
and snowball 01 (libbtbb) built BLE images, and snowball 01 disposed only bodies with no caller in
*any* C3 configuration or behind a further non-default option (cert test). This pass makes that
explicit:

> ESP-IDF v6.1.1's default sdkconfig with `CONFIG_BT_ENABLED=y`, every other option at its
> default: Bluedroid host, BLE 5.0 features y, VHCI, DTM/scan/advertising/connection/security y,
> CCA mode NONE, BLE QA test n, `ESP_PHY_MAC_BB_PD` n, `BLE_LOG_ENABLED` n,
> `BT_CTRL_CHECK_CONNECT_IND_ACCESS_ADDRESS` n, minimum chip revision 3.

Any HCI packet an application sends through `esp_vhci_host_send_packet` (declared in the C3
`esp_bt.h`) is in domain, as are peer actions over the air.

The coordinator adopted this domain on 2026-12-21 (COORDINATOR-NOTES, "rulings: BT controller domain
(bt-desk-1)"), with the no-c3-caller grounds used below (functions headers tell apps not to call,
undeclared exports, and ROM-bound bodies with no flash referrer and an unreachable ROM copy). The
second pass accepted `llm_rpa_renew_to_handler` as open-static (a later ROM-equivalence ruling, R5,
made it no-c3-caller) and applied the same held list to
`libbtdm_app_flash.a`. The `(proposed)` labels below predate those rulings.

## Method

- **Graph (`btreach.py`).** Every relocation in every section of the pinned C3 archives becomes an
  edge from the sized symbol that holds it to the symbol it names. Section symbols, `.LANCHORn` and
  other local labels resolve by address and addend; static (LOCAL) names resolve within their object;
  unnamed data (jump tables) stays a node of its own. `libbtdm_app_flash.a` is excluded:
  `components/bt/controller/CMakeLists.txt` links it or `libbtdm_app.a`, never both. No other pinned
  archive names any libbtdm_app global (`nm -u` over all of them: 0).
- **Roots (`bt-roots.json`).** The only ESP-IDF source built for the C3 that names libbtdm_app
  globals is `components/bt/controller/esp32c3/bt.c` (plus `lld_read_clock_us` in ble_log). Each
  reference is listed with its preprocessor guard:
  - 41 `live` roots, guarded only by `CONFIG_BT_ENABLED` and default-on options;
  - 7 `gated` roots behind non-default options;
  - 29 `stub` names that `esp32c3.rom.ble_cca.ld` and `esp32c3.rom.ble_test.ld` bind to 0 in the
    default configuration (`esp_rom/CMakeLists.txt`); edges into them are cut in the live closure.
- **Closures.** `live` = reachable from the live roots; `any_config` = reachable from all roots.
  Edges into names retail binds to mask ROM are kept: under the 2026-12-18 ruling the caller set of a
  ROM-bound body is the `C3_ROM_OVERRIDE` image, where flash references and the slots the
  controller's C patches by name reach the C.
- **Classification (`desk1.py`).** Held first, then: outside both closures → no-c3-caller (or, when
  ROM-bound and `romrefs.py` finds mask-ROM code or data reaching the ROM copy, rom-equiv-debt);
  inside `any_config` only → disabled-by-esp-idf, citing the gate;
  live → board proposal or rom-bound, with a route derived from the name and member.

**Controls.**
- Positive: all 585 libbtdm_app bodies already `whole` (each with a board reach receipt) come out
  `live`; none is gated or dead.
- Cross-check: `evidence/c3-snowball-08/libpp/refscan.py` (independent anchor-aware scan) over the
  110 bodies outside every closure: for each one, the sections holding its references are a subset of
  btreach's in-edges (110/110); 37 have no reference at all. The refscan controls
  `hci_le_set_adv_param_cmd_handler` (1 reference, the HCI table) and `btdm_controller_init`
  (0 archive references; its caller is bt.c) behave as expected.
- ROM check (`romrefs.py`, results in `romrefs.json`, no disassembly): for the 7 ROM-bound bodies
  outside every closure it looks, in the rev0, rev3 and rev101 ROM ELFs, for direct calls or branches
  to the jump-table entry or the body, lui/auipc pairs that materialise either address, and ROM words
  that hold either. Controls: `hci_le_con_upd_cmd_handler` (in a ROM table) is found in every
  revision, and the pair scan finds 20-22 materialised text addresses per revision.
- A bug the controls caught on the way: the first graph run dropped relocations that name a static
  function directly, so every handler in a static HCI table looked dead (161 instead of 110). The
  fix (local names resolve within their object) is in `btreach.py`.

Regenerate (about 2 s; the held list is the coordinator's, untracked):

    . $IDF_PATH/export.sh
    python3 -B evidence/c3-snowball-08/libbtdm_app/btreach.py evidence/c3-snowball-08/libbtdm_app/bt-roots.json local/bt/reach.json
    python3 -B evidence/c3-snowball-08/libbtdm_app/romrefs.py evidence/c3-snowball-08/libbtdm_app/romrefs.json \
        bt_rf_coex_hooks_p_set btdm_con_maxevtime_cal_impl btdm_controller_get_compile_version_impl \
        btdm_enable_scan_continue_impl btdm_get_prevent_sleep_flag_impl lld_con_evt_sd_evt_time_set \
        vnd_hci_command_handler_wrapper hci_le_con_upd_cmd_handler r_ke_msg_send
    python3 -B evidence/c3-snowball-08/libbtdm_app/desk1.py local/bt/reach.json local/bt/held.json \
        evidence/c3-snowball-08/libbtdm_app/desk-1.json evidence/c3-snowball-08/libbtdm_app/dispositions.json \
        evidence/c3-snowball-08/libbtdm_app/romrefs.json
    # the flash-only controller archive (second pass)
    python3 -B evidence/c3-snowball-08/libbtdm_app/btreach.py evidence/c3-snowball-08/libbtdm_app/bt-flash-roots.json local/bt/reach-flash.json
    python3 -B evidence/c3-snowball-08/libbtdm_app/desk1.py local/bt/reach-flash.json local/bt/held.json \
        evidence/c3-snowball-08/libbtdm_app/desk-flash.json local/bt/perbody-flash.json \
        evidence/c3-snowball-08/libbtdm_app/romrefs.json
    # ... then the archive gate, which writes dispositions-flash.json (see "libbtdm_app_flash.a" below)

## no-c3-caller (95, proposed)

Each has no route from anything a C3 image runs in any configuration. The reason per body is in
`dispositions.json`.
- **No reference at all (32):** no relocation names the body, its section or an anchor alias,
  apart from its own jump table. Examples: `ble_acl_data_cb_register`, `ble_con_evt_cb_register`,
  `bt_plf_set_log_level`, `btdm_gpio_init`, `btdm_enable_scan_forever`, `esp_get_ble_isr_err_counter`,
  `f_ll_ping_req_handler`, `pll_track_state_get`. `snap_elapsed_ms` is counted here too: its only
  caller is `ble_debug_controller_snap`, which nothing references.
- **Espressif-internal VS test commands (50):** reached only from `esp_ble_internalTestFeaturesEnable`,
  which no ESP-IDF header declares. The C3 `esp_bt_vs.h` says these commands are not linked unless
  it is called, are for Espressif's internal use, and that applications should not call it. This
  covers the `hci_vs_ble_qa_*` handlers, `hci_vendor_ble_qa_test_cmd_handler`, the `esp_ble_qa_*` and
  `ble_ll_*` helpers they call, and `esp_ble_controller_status_check`.
- **Echo VS command (1):** `hci_dbg_common_echo_cmd_handler`, reached only from
  `bt_stack_enableEchoVsCmd`. No header declares it, and `esp_bt_vs.h` says these init functions are
  for Espressif's host only; neither ESP-IDF host calls it.
- **Headerless exports (3):** the `lld_le_pkt_err_*` helpers, reached only from the undeclared
  `esp_ble_*_rxerr_*` exports.
- **Flash copies behind a ROM table (3):** `hci_le_ext_create_con_cmd_upk`, `hci_le_set_ext_adv_en_cmd_upk`
  (via `hci_cmd_desc_tab_le`); `hci_host_nb_cmp_pkts_cmd_pkupk` (via `hci_cmd_desc_tab_ctrl_bb`) is
  the third of this kind. `esp32c3.rom.ld` binds the table names to the mask-ROM tables, no flash code
  references the flash tables, and the ROM tables point at the ROM's own copies, which carry the same
  names in the rev0/rev3/rev101 ROM ELFs. This is the libpp `hal_mac_rx_*` situation.
- **ROM-bound, reached by nothing (6):** `bt_rf_coex_hooks_p_set`, `btdm_con_maxevtime_cal_impl`,
  `btdm_controller_get_compile_version_impl`, `btdm_enable_scan_continue_impl`,
  `btdm_get_prevent_sleep_flag_impl`, `lld_con_evt_sd_evt_time_set`. `esp32c3.rom.bt_funcs.ld` binds
  each name to mask ROM. No flash code names the body (three are named only by the dead exports
  above), so the controller's C patches no slot with it and even the override image has no caller.
  The ROM copies are not reached either (`romrefs.json`: in rev0, rev3 and rev101 only the
  jump-table entry's own jump targets the body; nothing calls the entry, materialises either
  address or stores it). This is the libpp `wDev_IndicateAmpdu` precedent (coordinator 2026-12-19).

## disabled-by-esp-idf (73, proposed)

| Gate (default) | Entries |
|---|---:|
| `CONFIG_BT_BLE_CCA_MODE` NONE: `btdm_cca_feature_enable` (only for mode SW), `ble_cca_funcs_reset` (mode != NONE), and 15 names `esp32c3.rom.ble_cca.ld` binds to 0 | 51 |
| `CONFIG_BT_CTRL_BLE_TEST` n: 12 names `esp32c3.rom.ble_test.ld` binds to 0 | 12 |
| `CONFIG_ESP_PHY_MAC_BB_PD` n (`CONFIG_MAC_BB_PD` in bt.c) | 6 |
| `CONFIG_BT_CTRL_CHECK_CONNECT_IND_ACCESS_ADDRESS` n | 2 |
| `CONFIG_BLE_LOG_LL_ENABLED` (inside `BLE_LOG_ENABLED`, n) | 2 |

- The 27 ld-stubbed names already carry `runs_from: stub` from `tools/rom-override` (`stubs.json`).
  With their Kconfig option on, most of them resolve to mask ROM through `esp32c3.rom.bt_funcs.ld`
  (the 2026-12-17 HW-CCA finding), so even then the C runs only in an override image.
- **`llm_rpa_renew_to_handler` (open-static).** The ledger has `runs_from: stub`, and that is right
  for the C: the C defines the global name, which `ble_test.ld` binds to 0, and tier 2's
  `graded_built_audit` confirms it (it fails if the field is removed). The retail body, however, is
  a static (LOCAL) function in `llm_task.o`, and the assignment does not reach it. Correction
  (2026-12-21, `../rom-equiv-debt/`): the retail link discards that body and its
  `llm_msg_handler_tab`, because `r_llm_msg_handler_tab_p_get` is ROM-bound, so the body is
  no-c3-caller (ruling R5). The ledger is left unchanged. (An earlier fix, dropping `runs_from` and
  excluding static symbols from `rom_override.py`'s stub list, failed tier 2 on exactly this and was
  withdrawn.)

## ROM-equivalence debt (1)

`vnd_hci_command_handler_wrapper` is ROM-bound (`esp32c3.rom.bt_funcs.ld`), and no flash code names
it, so the override image has no caller. But a ROM data table holds the ROM copy's address in every
revision (`romrefs.json`), so the ROM copy can run. Under the 2026-12-18 ruling it gets no one-site
proofs and stays open ROM-equivalence debt.

## Board proposals (280 flash, 355 ROM-bound)

Every live body has an in-domain route. Routes by name and member (`desk-1.json` `route`):

| Route | flash | ROM-bound |
|---|---:|---:|
| controller core (init/enable/disable/deinit, scheduler, radio, sleep) | 69 | 94 |
| HCI command or event traffic over VHCI | 57 | 59 |
| connection with the C3 peer: connection events, LLCP procedures, central create-connection | 47 | 127 |
| advertising (legacy, extended, periodic) through HCI | 43 | 37 |
| public controller APIs (`esp_bt_controller_*`, `esp_ble_tx_power_*`, sleep) | 28 | 12 |
| DTM (HCI LE test commands; DTM is on by default) | 13 | 11 |
| security: HCI LE encrypt/LTK/P-256 commands, pairing, LE ping | 12 | 15 |
| vendor-specific or unknown HCI command over VHCI | 11 | 0 |

Proposed rounds, in yield order (board agent only):
1. **Controller-only VHCI sweep** (`CONFIG_BT_CONTROLLER_ONLY`, already in `sdkconfig.defaults`):
   send each LE HCI command the controller supports, including the white list, resolving list, data
   length, default PHY, host channel classification, random address, TX power reads, host flow
   control and the ESP vendor commands that bt.c enables. No peer needed.
2. **DTM round** over the same image: LE transmitter/receiver/enhanced test and test end, at the
   0 dBm BLE cap, channels per the radio rules.
3. **Extended and periodic advertising** through HCI (advertiser side only). Not run for now
   (coordinator 2026-12-21).
4. **Connection rounds with the C3 peer:** both roles, connection-parameter update, PHY update,
   channel-map update, data length, feature and version exchange, pairing and LE ping, disconnect.
5. **Lifecycle round:** init/enable/disable/deinit/re-init cycles, TX power set/get, modem sleep.
6. **ROM-override BT rounds** (`C3_ROM_OVERRIDE_BT`, as reach-10) for the 355 ROM-bound bodies, with
   the same workloads.

Rounds 1-4 are prepared (images, runbook and expected bodies per round): `ROUNDS.md`, `rounds.json`.

## libbtdm_app_flash.a: archive-level disabled-by-esp-idf (btflash-desk, 2026-12-21)

**Gate.** ESP-IDF v6.1.1 links `libbtdm_app_flash.a` (sha256 7b17f76f…) instead of `libbtdm_app.a`,
never alongside it, and only with `CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY`
(`components/bt/controller/CMakeLists.txt`, the C3 branch of `register_bt_ctrl_libs()`). The same
option also drops the BT ROM scripts (`esp32c3.rom.bt_funcs.ld`, `eco3_bt_funcs`, `eco7_bt_funcs`:
`components/esp_rom/CMakeLists.txt`). The option is `default n` (`controller/esp32c3/Kconfig.in`),
and the only way to turn it on without setting it is a chain of options that are all default n:
- `BT_CTRL_RUN_IN_FLASH_ONLY` is selected only by `BT_CTRL_LE_LOG_EN` (default n);
- `BT_CTRL_LE_LOG_EN` defaults to y only with `BLE_LOG_LL_ENABLED`, which sits inside
  `if BLE_LOG_ENABLED` (default n). It is selected only by `BT_LOG_CRITICAL_ONLY_CTRL`, inside
  `if BT_LOG_CRITICAL_ONLY` (a menuconfig, default n). bt-desk-1's note missed this second path; it is
  also off by default;
- `BLE_LOG_ENABLED` is selected only by `BT_LOG_CRITICAL_ONLY`. Nothing `imply`s any of these options.

So no image of the BT domain (default sdkconfig plus `CONFIG_BT_ENABLED=y`, coordinator 2026-12-21)
contains any body of this archive. Following the libwapi and libble_mesh precedent (claims audit and
bt-desk-1 rulings, 2026-12-21), `dispositions-flash.json` proposes archive-level
`disabled-by-esp-idf` for all 1,366 outstanding entries that are not held. No per-body
classification is needed for the gate. No ledger entry of this archive is `whole` (all 1,539 are
candidates), so no opt-in note is needed. There are no ledger changes and no coverage claims.

**Checks (`flash_gate.py`).** It fails closed unless:
- the CMake branch and every Kconfig fact above hold in the pinned ESP-IDF source. It reads every
  `Kconfig*` file in `components/`, with help text removed, to find the selectors;
- optionally, the build evidence holds:
  - `flash-gate-app/` built with its `sdkconfig.defaults` (`CONFIG_BT_ENABLED=y` only) yields
    `# CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY is not set`;
  - its map loads 5,687 `libbtdm_app.a` member lines and no `libbtdm_app_flash.a` member;
  - the positive control (`+ sdkconfig.flash-only`) loads 5,619 `libbtdm_app_flash.a` lines and no
    `libbtdm_app.a` member.

The app uses public APIs only: controller init/enable, VHCI register and send.

Mutation controls: each of these makes the script fail with the matching message:
- `BT_CTRL_RUN_IN_FLASH_ONLY` set to default y;
- `BLE_LOG_ENABLED` set to default y;
- `BT_LOG_CRITICAL_ONLY` set to default y;
- an extra `select BT_CTRL_RUN_IN_FLASH_ONLY` added under `BT_CTRL_DTM_ENABLE`;
- the CMake branch flipped;
- the two maps swapped.

**Per-body record kept.** bt-desk-1's per-body pass over the flash-only configuration (`btreach.py`
from `bt-flash-roots.json`, then `desk1.py`; regenerated byte-identically on 2026-12-21) is kept per
body as `flash_only_config`:
- 1,145 bodies are reached there, through the gated ESP-IDF roots in `flash_only_roots`;
- 221 have no caller even there, with the reason in `flash_only_reason`. This set includes the
  internal VS-test, echo and headerless-export clusters, and the bodies reached only through
  `r_ip_funcs_ro`, `r_modules_funcs_ro`, `r_plf_funcs_ro` and `r_cca_funcs_ro`, which nothing
  references in this archive. Rechecked on 2026-12-21: `tools/caller_census.py --archive
  libbtdm_app_flash.a` finds no caller of these 221, in this archive, that the flash-only closure
  reaches. Their other ESP-IDF mentions are ROM linker-script lines (not linked in the flash-only
  configuration), header comments, or `extern` declarations in bt.c with no use.

The earlier proposal (1,145 disabled-by-esp-idf, 221 no-c3-caller) is superseded by the single
archive-level disposition. Both labels are terminal, and the gate covers every body.

| Verdict | Entries |
|---|---:|
| disabled-by-esp-idf (archive level) | 1,366 |
| … reached in the flash-only configuration | 1,145 |
| … no caller even there | 221 |
| held (private; see coordinator), the same BT held list (ruling 2026-12-21) | 173 |

Regenerate. Build both images, then run `flash_gate.py` (the held list is the coordinator's and is
untracked; the builds take about 2 min each):

    . $IDF_PATH/export.sh
    cp -r evidence/c3-snowball-08/libbtdm_app/flash-gate-app local/bt/fg-default
    cp -r evidence/c3-snowball-08/libbtdm_app/flash-gate-app local/bt/fg-flash
    (cd local/bt/fg-default && idf.py set-target esp32c3 build)
    (cd local/bt/fg-flash && idf.py -D SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.flash-only" set-target esp32c3 build)
    python3 -B evidence/c3-snowball-08/libbtdm_app/flash_gate.py "$IDF_PATH" local/bt/held.json \
        local/bt/perbody-flash.json evidence/c3-snowball-08/libbtdm_app/dispositions-flash.json \
        --sdkconfig local/bt/fg-default/sdkconfig --map local/bt/fg-default/build/flash_gate.map \
        --map-flash local/bt/fg-flash/build/flash_gate.map

BLE Mesh (`libble_mesh.a`, both variants) is in `../libble_mesh/README.md`: archive-level
disabled-by-esp-idf (`CONFIG_BLE_MESH` default n).

## Held (125)

These stay candidates: held (private); see coordinator. Their names are not tracked:
`desk-1.json` records only the count (coordinator 2026-12-21), and the list is the coordinator's.

## BLE VHCI round 1 (sweep): 109 bodies whole (2026-12-22)

This is round 1 of `ROUNDS.md` on one board with no radio: the sweep never sends an enable with enable=1.
BLE TX was -12 dBm, set and read back for every power type. Evidence: `vhci-sweep-20261222T062526/`
(`round.json`, per-shard `cov<K>of4/` and `reached-bt.json`).

**Changes to the sweep before it passed** (each a coordinator ruling or ESP-IDF's own usage):
- The Host Number Of Completed Packets step for an unknown handle is removed.
- All periodic-advertising steps are removed as a block. Both were retail faults; details are with the
  coordinator.
- The vendor ADV flow-control update (OCF 0x010a) is sent without awaiting a completion. ESP-IDF's host sends
  it that way (`HCI_CMD_MSG_F_SRC_NOACK`), and the controller sends none.
- `tools/test_ble_vhci_rounds.py` now also checks that periodic advertising appears only in round 3b.

**Result.**
- Retail, removed and removed-romov passed. Their BLE HCI, PASS and VALUE lines are identical.
- All 8 coverage shards passed: `removed-cov1..4of4` and `removed-romov-cov1..4of4` (held bodies
  uninstrumented).
- The override shards are pooled by `romov_reach.py --bt` and registered in `rom_override.REACHED` and
  `reach_receipts.OVERRIDE_RUNS`.
- The board's factory image was read back before every session and restored afterwards (factory-ok).

**Promoted candidate → whole:** 109 libbtdm_app bodies (`promote --fixture
c3-snowball-08/libbtdm_app/vhci-sweep-20261222T062526`). None of them is held or carries a disposition.

## BLE VHCI round 2 (DTM): 20 bodies whole (2026-12-22)

Round 2 of `ROUNDS.md` on one board with no peer:
- DTM transmitter and receiver tests on BLE RF channels 39 (2480 MHz) and 12 (2426 MHz) only;
- 14 TX tests of 150 ms at -24 dBm, with every BLE power type set and read back.

Evidence: `vhci-dtm-20261222T065718/`.
- Retail, removed and removed-romov passed, and their BLE HCI, PASS and VALUE lines are identical.
- All 8 coverage shards passed.
- The override shards are pooled by `romov_reach.py --bt` and registered as in round 1.
- The board's factory image was read back before every session and restored afterwards (factory-ok).

**Promoted candidate → whole:** 20 libbtdm_app bodies, none held or disposed.

## BLE VHCI round 3 (extadv, legacy PDUs): 3 bodies whole (2026-12-22)

Round 3 of `ROUNDS.md` on one board with no peer:
- non-connectable, non-scannable legacy advertising on channels 37–39, about 5 s at -12 dBm;
- no scanning, no AUX or periodic advertising (round 3b stays unrun).

Evidence: `vhci-extadv-20261222T074803/`.
- Retail, removed and removed-romov passed with identical BLE HCI, PASS and VALUE lines, and all 8 coverage
  shards passed.
- The override shards are registered as in rounds 1–2.
- The board was restored and read back (factory-ok).

**Promoted candidate → whole:** 3 libbtdm_app bodies, none held or disposed. Round 1's sweep had already
reached most of this round's routes.

## BLE VHCI round 4 (connection, both roles): 35 bodies whole (2026-12-22)

Round 4 of `ROUNDS.md` used two of our own boards. The peer runs the other role's peer image (retail
controller). Each image runs two sessions: LE Create Connection, then LE Extended Create Connection.
- **Links.** Directed advertising and an initiator that names only the test addresses, so neither board scans.
- **Channels.** Data channels 22–34 (Wi-Fi channel 11's band) are never in the map.
- **Keys.** A per-session LTK from LE Rand, never stored or printed.
- **Power.** -12 dBm on both boards.
- **Held bodies.** Held receive-path bodies run only as ordinary traffic (reach-only ruling) and are left
  uninstrumented.

Evidence: `vhci-conn-central-20261222T081731/` (4a, measured central) and
`vhci-conn-peripheral-20261222T085011/` (4b, measured peripheral).
- In each role, retail, removed and removed-romov passed with identical BLE HCI, PASS and VALUE lines, and
  all 8 coverage shards passed.
- The override shards are registered as in rounds 1–3.
- The measured board was restored to factory and the peer to as-found after every session, both read back.

**Promoted candidate → whole:** 35 libbtdm_app bodies (33 in 4a, 2 more in 4b), none held or disposed.
Round 3b (`peradv`) stays unrun, per the BLE ruling.
