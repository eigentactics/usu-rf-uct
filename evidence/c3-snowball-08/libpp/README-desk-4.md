<!--
SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
-->
# libpp desk 4: the rest of libpp (2026-12-21)

**Scope.** Every libpp.a ledger entry whose coverage is not `whole`, in every member except
hal_tsf.o, hal_pwr.o, pp.o, pm.o and pm_beacon_offset.o. That is 139 entries:
- 63 already have a terminal disposition or a `group_c` entry in `dispositions.json`. They are listed
  unchanged under `already_disposed` in `desk-4.json`.
- The other 76 are decided here.

This is a desk pass only: no board round, no ledger change, and `dispositions.json` is unchanged.
The record is `desk-4.json`, in the per-body shape of `desk-2.json` and `libnet80211/dispositions.json`.

| Outcome | Bodies |
|---|---:|
| no-c3-caller (proposed) | 15 |
| disabled-by-esp-idf (proposed) | 8 |
| group_c, ROM-bound (`rssi_margin`) | 1 |
| board proposal | 46 |
| held (F-08) | 2 |
| open (analysis) | 4 |

## Method

- **Reference scan.** `refscan.py` (anchor- and addend-aware) covered the 76 plus controls →
  `desk-4/refscan.json`. Controls: `ppTxPkt` (7 references) and the dead `ic_bb_check_noise_init`
  (0).
- **Callers and mentions.** `tools/caller_census.py --archive libpp.a` gave roots, ESP-IDF mentions
  and the ROM linker and ELF entries. It was not committed; it regenerates in about 2 minutes.
- **Guards.** The guard at each call site was read in `objdump -dr --disassemble=NAME` of the pinned
  members. No disassembly is committed.
- **ROM slot readers.** Two censuses over the rev0, rev3 and rev101 ROM listings:
  - `~/scratch/sig6-verify/romslots2.py`, with its slot table set to these bodies' `pp_wdev_funcs`
    offsets;
  - `desk-4/fnslots.py`, a flow-insensitive per-function cross-check. In every ROM function that
    loads the table pointer, it lists the loads at a slot offset, both "any base" and "base traced
    to the table pointer".
- **romslots2 undercounts.** romslots2 missed one reader: rev0 `wDev_IndicateAmpdu` +484 at
  0x40042ea4, whose base register was loaded more than 40 instructions earlier. No conclusion below
  rests on romslots2 alone.

## No-c3-caller (15)

Each of these has no route from anything a C3 image runs.
- **Transitive from a dead or private-only caller:**
  - `bb_intr_handl` (from `ic_bb_check_noise_init`);
  - `rc_get_G6M_sched` (from `ic_get_G6M_sched`);
  - `trc_get_80211_tx_rate_config` (from `ic_get_80211_tx_rate_config`);
  - `ic_beacon_offset_set_rx_beacon_standard` (from libnet80211's no-c3-caller API);
  - `ic_register_pp_tx_done_cb` (from `esp_wifi_set_tx_done_cb`, declared only in `esp_private`);
  - `wDev_RxSecError` (from dead `wDev_IndicateAmpdu`).
- **No reference at all.** `hal_mac_rx_disable`, `hal_mac_rx_enable` and
  `hal_mac_rx_read_rxdscrlast`. The rev0 and rev3 ROMs have internal symbols of the same names,
  which are ROM's own copies.
- **Slot readers are all dead ROM copies:**
  - **`wDev_SnifferRxAmpdu`.** Its callers are dead `wDev_IndicateAmpdu` and slot +484, which only
    the rev0 ROM `wDev_IndicateAmpdu` reads. That ROM function is reachable only through its stub,
    and nothing calls the stub. This voids the README's G1 item: no downlink A-MPDU round can reach
    it.
  - **`wdev_csi_hw_bug_check`.** Slot +468 is read only by rev0 ROM `wDev_IndicateFrame`,
    `wDev_IndicateAmpdu` and `wDev_ProcessRxSucData`. Each is reachable only through a stub nothing
    calls. Separately, the default `ESP32C3_REV_MIN_3` refuses to boot on rev0.
- **ROM-bound, with no caller even under override.** These are open ROM-equivalence debt under the
  12-18 ruling.
  - **`hal_mac_is_low_rate_enabled`:**
    - Its flash caller, `wDev_is_low_rate_enable`, has no references.
    - Slot +96 has a single traced reader: ROM `rcGetSched`. No esp32c3 linker script binds that
      function, and nothing calls its stub.
    - The remaining traced +96 hits are reused registers. `TRC_PER_IS_GOOD` loads its rc argument,
      and `sta_input` reads through `net80211_funcs`.
  - **`wDev_GetNoiseFloor`:** no reference anywhere. The rev0 "hit" is the startup clearloop's
    `.bss` end bound.
- **Unused timer-table entries.** `pp_timer_noise_check` and `pp_timer_tbtt` are `g_pp_timer_info`
  entries 0 and 1.
  - Signal-8 messages come only from `pp_timer_process`, at 12 constant-index call sites, all with
    index 2..13.
  - libnet80211's `ieee80211_timer_process` callers all use signal 7.
  - No ROM code posts signal 8.

## Disabled-by-esp-idf (8)

- **GPIO debug.** `wifi_set_gpio_debug_cb` and `wifi_gpio_debug_max_event_get` are called only
  under `CONFIG_ESP_COEX_GPIO_DEBUG`.
- **Desk A2 class K roots.** `ic_update_tsf_tick_interval` and `pm_coex_pwr_configure` are
  transitive from roots desk A2 kept in class K.
- **`pp_timer_resample`.** Its only poster runs from libpp's weak `pm_beacon_offset_funcs_init`.
  `wifi_init.c:791-797` overrides that function unless `CONFIG_ESP_WIFI_SLP_SAMPLE_BEACON_FEATURE`
  is set.
- **FTM callbacks.** `ic_register_ftm_callbacks` and `wdev_ftm_set_callbacks` are reached only
  through libnet80211's weak `ieee80211_ftm_attach`. `wifi_init.c:593-603` replaces it with a stub
  unless `CONFIG_ESP_WIFI_FTM_ENABLE` is set. See the FTM note below.
- **`lmac_update_tx_statistic`.** Its only reader in any revision is rev101 ROM `lmacTxDone` (slot
  +744). That copy runs only when `esp32c3.rom.eco7.ld` binds `lmacTxDone`, which happens only for
  `CONFIG_ESP32C3_REV_MIN_FULL >= 101` (the default is 3). A Kconfig choice that selects a
  ROM-binding linker script is not an `#if` in source; the coordinator ruled on 2026-12-21 that it is
  disabled-by-esp-idf (desk 4b below).

## Board proposals (46)

Each body carries its call site and guard in `desk-4.json`; the routes are summarised under
`routes`.
- **P-STATIS (6).** `esp_wifi_statis_dump(0x1f)` reaches `dbg_lmac_statis_dump` and its five
  sub-dumps. The API is public and ungated. Its earlier entry was in a libnet80211-coverage round.
- **P-11B (4).** `esp_wifi_config_11b_rate`, called between init and start, reaches
  `ic_set_bar_rate`, `rcSetBarRate` (through pp.o's `ppSetBarRate`), `ic_trc_update_def_rate` and
  `trc_update_def_rate`. `rcSetBarRate` only writes the configured BAR rate. It is not BAR frame
  handling; the coordinator confirmed on 2026-12-21 that it falls outside the hold (desk 4b below).
- **P-MACSLEEP (6).** `hal_beacon_ie_crc_get`/`_set`, `hal_disable_mac`/`hal_enable_mac` and
  `hal_ba_session_store`/`_restore`.
  - Their callers are the ROM-bound `wdev_mac_*` bodies, entered in ps-a2. Each calls these
    unconditionally.
  - ps-a2's override coverage of linked callees was not shipped. So: rerun ps-a2 with JTAG
    breakpoints, or let `romov_reach.py` credit callees.
  - The BA-slot arms of the store/restore pair are held for strength (F-08); reach only.
- **P-ROMOV-JTAG (2).** `ic_ebuf_recycle_tx` and `lmacRxDone` are ROM-bound and selectable, but
  uninstrumented. Use override plus JTAG on the default chain.
- **P-JTAG-ASM (1).** `ic_set_bssid`'s RISC-V body is a naked asm tail call, which coverage cannot
  hook, so R1's "not entered" says nothing.
  - Routes: `ic_set_vif` → `wifi_set_rx_policy(1)` → +0x92, and `sta_recv_assoc` → policy 6.
  - Use a JTAG breakpoint.
- **P-CSA (2).** `ic_get_next_bcnoffset` and `wDev_Get_Next_BcnOffset`, through `cnx_softap_csa`.
  The scenario is APSTA with the SoftAP on channel 1 and the STA joining our AP on channel 6.
- **P-6M (1).** `esp_mesh_set_6m_rate` is public (`esp_mesh_internal.h`); the app calls it before
  start.
- **P-KEEPALIVE-SCAN (1).** `pm_coex_customized_wifi_time_slice`. `scan_op_end` calls it only while
  g_pm+576 is set.
  - The anchor-aware writer scan finds one store of 1, in `pm_keep_alive_timeout_process`.
  - Scenario: the keep-alive timer fires during an off-channel scan.
- **P-LR (2).** `wDev_enable_low_rate` and `hal_mac_enable_low_rate`, from `ieee80211_phy_init`
  with an interface LR flag set (desk A scenario D).
- **P-TKIPFRAG (2).** `ic_obtain_key` and `hal_crypto_is_key_valid`, on `ppRxFragmentProc`'s TKIP
  reassembly path. They need downlink fragments under TKIP. This is a rig-gap candidate.
- **P-RXEXHAUST (2).** `hal_mac_rx_set_base` (RX list empty or finished) uses a hand-written small
  `static_rx_buf_num`. `wdev_dump_rx_linked_list` needs the MAC to ignore a reload for 99,999 polls;
  it is likely a rig-gap.
- **P-SOFTAP-CHAN (1).** `ic_update_trc_params`. Open question: the writer of node+172. If that is
  a peer's HT40 state, this is a rig-gap.
- **P-TRC-PHYMODE (6).**
  - **The three `Rate2SchedIdx` bodies.** `rcUpdatePhyMode` installs them at rc+116 by phymode.
    - Callers: flash `rcUpdateRate` (rc+14 == 2, more than 125 ms elapsed), ROM-bound
      `rcGetAmpduSched`, and `rcUpdateTxDoneAmpdu2`.
    - Only the `rcUpdateRate` route is proposed. The two A-MPDU callers depend on TX BA session
      state from a received ADDBA response (F-08).
    - Open question: the writer that sets rc+14 to 2.
  - **The three `rcGet11*HighestRateIdx` bodies.** They need a non-zero byte +25 in `ic_set_trc`'s
    config argument; its writer is not resolved. The `trc_onAmpduOp` write is not touched.
- **P-CTRLFRAME (1).** `wDev_IndicateCtrlFrame`, the CSI copy for control subtypes 0-7, 14 and 15.
  It is not a held path.
  - First, a counting-only probe for whether our AP card sends any such subtype.
  - If it sends none: rig-gap.
- **P-FTM-INIT and P-FTM-RESP (9).** Default sdkconfig with hand-written `feature_caps`.
  - **Initiator: the BSSID-check pair.** `ic_rx_disable_bssid_check` and
    `ic_rx_enable_bssid_check`, with their hal tails, are reached through
    `esp_wifi_ftm_initiate_session` and `esp_wifi_ftm_end_session`. Both are public and ungated.
  - **Initiator: the RX timestamp bodies.** `wDev_record_ftm_data`, `wDev_record_ftm_data_local`
    and `hal_mac_ftm_get_t3` need feature_caps bit 2 and any received unicast action frame.
    `wDev_ftm_record_t2t3` needs a received FTM frame.
  - **Responder.** `lmac_record_txtime` needs bit 3 and any TX completion.

## Held (2) and open (4)

- **Held (F-08); see coordinator.**
  - `hal_agreement_clr_rx_ba`: its only caller is the rig-gap `ic_reset_rx_ba`.
  - `hal_ba_session_restore_by_hw_index`: its only caller is `ampdu_process_multicast_address_qos_frame`.
- **Open:**
  - **`esf_buf_recycle_default_handler`.** Still waits on the typed buffer census of the +26 type
    byte, which is an interior-pointer trap.
  - **`wdev_process_tsf_timer`.** It runs on TSF-timer interrupt bits 5..8, and the TSF-timer
    enable helpers are no-c3-caller. The desk has no writer census of the interrupt-enable
    register.
  - **`wDev_ftm_record_t1t4` and `wDev_ftm_set_t1t4`.** The proposal is disabled-by-esp-idf. They
    need a responder session, or TX descriptor bit 29. Only handlers that the stubbed
    `ieee80211_ftm_attach` registers create these. Before settling it, the coordinator needs a full
    writer census of the descriptor word.

## For the coordinator

1. **FTM attach stub.** Under the default sdkconfig, `ieee80211_ftm_attach` is ESP-IDF's stub. So
   the FTM action handlers, TX callbacks, timers and wdev FTM callbacks are never installed,
   whatever `feature_caps` says. Desk A2's F1/F2 scenarios (libnet80211) assumed the full attach.
   Responder sessions cannot form in the default configuration.
2. **ROM-binding Kconfig choice.** Rule on `lmac_update_tx_statistic`: is a non-default Kconfig
   choice that selects a ROM-binding linker script (`ESP32C3_REV_MIN_101`, `eco7.ld`) a ground for
   disabled-by-esp-idf?
3. **`rcSetBarRate`.** Confirm it falls outside the F-08 hold (a config writer, not frame
   handling).
4. **`rssi_margin`.** Add it to `group_c`, as for `ppResortTxAMPDU` (ROM_ONLY, triage-02 hazard 4).

## Desk 4b (2026-12-21): rulings applied, FTM re-audit

**Rulings applied.** The coordinator ruled on 2026-12-21 (COORDINATOR-NOTES).
- **FTM attach stub.** Bodies reachable only through what `ieee80211_ftm_attach` installs are
  disabled-by-esp-idf. Bodies that public APIs reach without the attach stay in domain.
- **`lmac_update_tx_statistic`:** disabled-by-esp-idf, since the rev101 ROM binding is non-default.
- **`rcSetBarRate`:** outside F-08.
- **`rssi_margin`:** joins `group_c`.

**Libpp records.** `desk-4.json` carries the rulings. `wDev_ftm_record_t1t4` moves from open to
disabled-by-esp-idf, which makes the libpp counts:

| Outcome | Bodies |
|---|---:|
| no-c3-caller | 15 |
| disabled-by-esp-idf | 9 |
| group_c | 1 |
| board proposal | 46 |
| held | 2 |
| open | 3 |

`dispositions.json` gains the 24 terminal dispositions, each with `source: libpp/desk-4.json`, and
`rssi_margin` in `group_c`.

**FTM re-audit.** The record is `desk-4-ftm-audit.json`. It covers 80 entries:
- desk A2's 21 withdrawn FTM entries in libnet80211;
- every libnet80211 FTM entry, including the whole entries reached in the opt-in
  `ESP_WIFI_FTM_ENABLE` images;
- the three FTM callbacks;
- this desk's libpp FTM bodies.

**FTM method.**
- `desk-4/ftm_graph.py` attributes every anchor-aware `refscan.py` referrer to its function, giving
  `desk-4/ftm-graph.json`.
- `desk-4/ftm_reach.py` propagates forward from every referrer outside the FTM set and from the four
  public `esp_wifi_ftm_*` APIs. It never passes through the bodies ESP-IDF stubs out by default
  (`ieee80211_ftm_attach` and `ftm_initiator_cleanup`, `wifi_init.c:593-603`), nor through
  `ieee80211_register_ftm_timer`, which only the attach calls.
- **Responder-session gate.** No edge is followed that needs a responder session. Sessions are added
  only below the attach-registered `public_recv_action_ftm_req`; this gate cuts
  `ftm_responder_on_peer_leave` → `ftm_free_resp_session` and `lmac_record_txtime` →
  `wDev_ftm_record_t1t4`.

**FTM result.** 40 entries are in domain, 36 disabled-by-esp-idf, 3 no-c3-caller (as before), and 1
open.
- **libnet80211 `dispositions.json`:**
  - **18 of the 21 withdrawals return to `bodies` as disabled-by-esp-idf, each with a `history`
    line.** These are the responder session, allocation and burst helpers, the measurement send,
    the FTM timers and their processes, and `public_send_action_ftm_resp`.
  - **3 stay withdrawn as board candidates** (moved to disabled-by-esp-idf by the second commit below):
    `cnx_is_any_node_connected`,
    `ftm_initiator_offchan_negotiate_sess` and `ftm_request_timeout`. All three run under
    `esp_wifi_ftm_initiate_session`, via `ftm_initiator_start_session` or `roc_op_start`.
  - **4 candidates are added as disabled-by-esp-idf:** `ftm_record_t1t4_cb`, `ftm_set_t1t4_cb`,
    `ieee80211_ftm_measurement_txcb` and `public_recv_action_ftm_req`.
- **11 whole entries are attach-only:**
  - `ieee80211_ftm_attach`, `ieee80211_register_ftm_timer`;
  - `ieee80211_send_ftmr` and its process;
  - `public_send_action_ftm_req`, `public_recv_action_ftm_resp`;
  - `ieee80211_ftm_request_txcb`, `ftm_record_t2t3_cb`;
  - `ftm_send_request`, `ftm_initiator_process_resp`, `ftm_initiator_cleanup`.

  They were reached only in the opt-in images. The ledger is unchanged: the coordinator's 2026-12-21
  FTM attach ruling keeps them whole with their "reached under the opt-in `ESP_WIFI_FTM_ENABLE`"
  notes, which the ledger already carries.
- **The initiator API set stays in domain** (superseded the same day: see "the FTM initiator API does
  not link" below). These are `esp_wifi_ftm_*`, `ftm_start_initiator_local`,
  session start, negotiate, abort and end, `ftm_parse_data` and post-event. Whole entries in it stay
  whole.
  - **Caution for the board agent.** Without the attach, the initiator's request send has no
    registered send handler, the FTM timers are not set up, and no response handler runs. So a
    default-build F2 exercises only the start, abort and end paths, with retail as the oracle.
- **Open:** `wDev_ftm_set_t1t4`. The desk found no setter of TX descriptor bit 29. The proposal is
  disabled-by-esp-idf once a descriptor-word writer census confirms that only attach-installed FTM
  sends set it.

## Desk 4b, second commit: the FTM initiator API does not link (2026-12-21)

**The ruling.** A default-config app that calls `esp_wifi_ftm_initiate_session` fails to link.
`ftm_get_phy_comp` needs the `est_PHY_*_FTM_COMP_*` globals, which come from
`ftm_load_calibration.c`, and ESP-IDF builds that file only under `CONFIG_ESP_WIFI_FTM_ENABLE`
(board round apiz1). The coordinator ruled on this the same day (COORDINATOR-NOTES).

**Moved to disabled-by-esp-idf (7).** These are the non-whole bodies whose only route ran under the
initiator API:
- `cnx_is_any_node_connected`, `ftm_initiator_offchan_negotiate_sess` and `ftm_request_timeout`. They
  leave `withdrawn` in libnet80211 `dispositions.json`.
- `ic_rx_disable_bssid_check`, `hal_rx_disable_bssid_check`, `ic_rx_enable_bssid_check` and
  `hal_rx_enable_bssid_check`. They are added to libpp `dispositions.json`.

**Whole entries are unchanged.**

**Kept in domain, raised with the coordinator (5).** These are `lmac_record_txtime`,
`wDev_record_ftm_data`, `wDev_record_ftm_data_local`, `hal_mac_ftm_get_t3` and
`wDev_ftm_record_t2t3`.
- **Why they are not on the API path.** Their route does not go through the FTM API.
  - `wDev_ProcessRxSucData` and `lmacTxDone` call them on the live RX/TX path whenever
    `feature_caps` bit 2 or bit 3 is set.
  - Both callers link in every build, and `feature_caps` is a public field under the 12-18 ruling.
- **Why the ruling may still cover them.** The ruling limits itself to FTM-only paths. These bodies
  are FTM bodies, but their path is not FTM-only.
- So I did not move them. If the coordinator still wants them disabled, they move with one edit each.
- **Ruled (coordinator 2026-12-21, "rulings: claims audit").** The first four are in domain (the live
  RX/TX path with `feature_caps` bits 2/3 set, no FTM API); rounds apiz3/3b have since made all four
  `whole`. `wDev_ftm_record_t2t3` is disabled-by-esp-idf (it needs a board-sent FTM request); pp-triage
  `b25e4426` records it in `dispositions.json`.

**Counts now.**
- FTM audit: 24 in domain (20 whole plus the four live-path bodies, now whole), 52 disabled-by-esp-idf,
  3 no-c3-caller, 1 open (after the claims-audit rulings).
  The claims audit (2026-12-21) applied the link ruling to the whole entries too: rerunning
  `desk-4/ftm_reach.py` with `esp_wifi_ftm_initiate_session` cut leaves 8 of the 28 whole in-domain
  entries reachable only under the initiator API (`whole_initiator_api_only` in
  `desk-4-ftm-audit.json`: the API itself, `wifi_ftm_start_initiator_process`,
  `ftm_start_initiator_local`, `ftm_initiator_start_session`, `ftm_initiator_negotiate_session`,
  `ftm_get_phy_comp`, `ftm_burst_dur_to_usec`, `ftm_validate_initiator_config`). They are
  disabled-by-esp-idf and stay whole on their opt-in reach. The other 20 have a non-FTM caller
  (`cnx_sta_leave`, `cnx_node_leave`, `ieee80211_add_extcap`, `ieee80211_ifdetach`,
  `wifi_destroy_softap`) or a public FTM API other than `esp_wifi_ftm_initiate_session` (end
  session, report, responder offset), which the link ruling does not name.
- libpp desk 4:

| Outcome | Bodies |
|---|---:|
| no-c3-caller | 15 |
| disabled-by-esp-idf | 13 |
| group_c | 1 |
| board proposal | 42 |
| held | 2 |
| open | 3 |
