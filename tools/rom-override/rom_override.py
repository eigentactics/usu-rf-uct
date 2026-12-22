#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""ROM-override variant of the Wi-Fi image: link our C for the ROM-bound ledger bodies.

ESP-IDF's esp32c3.rom.ld and esp32c3.rom.eco3.ld bind about 150 Wi-Fi, PP/LMAC and PHY names to
mask-ROM addresses with hard `NAME = 0x4000xxxx;` assignments. A linker-script assignment wins
over an object's definition, so retail and the reconstructed image both run the ROM copy and
the graded C for those ledger bodies (graded_built_audit.py's `rom` class) never runs.

`bodies` lists those ledger bodies: every Wi-Fi-family ledger entry whose symbol has a hard
assignment in one of the two ROM scripts this configuration links (CONFIG_ESP32C3_REV_MIN_FULL
< 101, so not eco7.ld; the BT controller's bt_funcs.ld bodies belong to the BT lanes). It
writes tools/rom-override/bodies.json; `--check` fails if that file is stale.

`ld OUT_DIR` writes, for one build (integration.cmake runs it when C3_ROM_OVERRIDE=ON):
  esp32c3.rom.c3override.ld, esp32c3.rom.eco3.c3override.ld
      copies of the IDF scripts with the selected assignments commented out, which
      integration.cmake links instead of the originals, so the C definitions win;
  esp32c3.rom.c3slots.ld, rom_slots.h
      only with `--tables rom` (the default): `c3_rom_NAME = <ROM address>;` and
      `#define NAME c3_rom_NAME`. integration.cmake force-includes the header into the RAM
      table initialisers (wdev_funcs_init.c fills pp_wdev_funcs, net80211_funcs_init.c fills
      net80211_funcs), so their slots keep the ROM addresses retail stores and only direct
      calls reach the C. `--tables c` leaves them alone: the slots then point at the C too.
      g_phyFuns_instance (rom_phyFuns) is filled by the ROM's own _init, so its slots stay
      ROM in both modes; phy_get_romfunc_addr() takes overridden addresses only on rev0, which
      it decides from chip726_phyrom_version_num (ROM_ONLY, so ROM's 2 on our rev3 boards).
  selected.txt, sources.txt
      the overridden symbols, and the stems of their sources, one per line.

`--bt` (C3_ROM_OVERRIDE_BT, fixtures/rom-override-02) adds the BT controller's ROM-bound bodies:
the libbtdm_app.a ledger entries whose symbol has a hard assignment in esp32c3.rom.bt_funcs.ld or
esp32c3.rom.eco3_bt_funcs.ld, which IDF links only for the IRAM controller (not
CONFIG_BT_CTRL_RUN_IN_FLASH_ONLY). `bodies` lists them in bodies-bt.json; `ld --bt` also writes
esp32c3.rom.bt_funcs.c3override.ld and esp32c3.rom.eco3_bt_funcs.c3override.ld. The controller's
RAM tables (r_*_funcs_p) are filled by ROM _init from ROM data and patched by the controller's C
by name, so there is no slot header for them: a patched slot that names an overridden body points
at the C, as `--tables c` does for the Wi-Fi tables.

`ld --retail` is the retail control (C3_ROM_OVERRIDE in a build without C3_RATE_HELPERS): the
retail archives' own copies of the selected bodies, which retail never runs, take the ROM's place.
It writes rom_override_retail.lf, which keeps each selected body whose retail section is
.text.NAME in IRAM (`member:NAME (noflash)`), as the C variant's IRAM fragments do for the C;
bodies in the archives' IRAM section classes follow ESP-IDF's own mappings. There is no slot
header: the retail table initialisers name the overridden bodies, so their slots point at the
retail copies too (as `--tables c`).

`bodies` also writes stubs.json: the ledger bodies (libbtdm_app.a and libbtdm_app_flash.a) whose
symbol esp32c3.rom.ble_cca.ld or esp32c3.rom.ble_test.ld binds to 0. ESP-IDF links those two for
this project's BLE configuration (CONFIG_BT_BLE_CCA_MODE_NONE, no CONFIG_BT_CTRL_BLE_TEST), for the
IRAM and the flash-only controller alike: the feature is compiled out and neither C nor ROM runs.

`ledger` keeps the ledger honest about these bodies (fixtures/rom-override-03): every entry in
bodies.json/bodies-bt.json gets "runs_from": "rom" and every entry in stubs.json "runs_from":
"stub", because a normal link never runs their C. "board_reached": PATH is set only where an
override board run showed the C running from a real caller (REACHED below). Notes and contract
text that claim a board pass for such a body are rewritten to say what the board run did run
(TEXT_FIXES). `--check` exits 1 if the ledger differs; `--apply` writes it. graded_built_audit.py
fails a build whose rom/stub classes disagree with the field.

    python3 -B tools/rom-override/rom_override.py bodies [--check]
    python3 -B tools/rom-override/rom_override.py ld OUT [--only A;B] [--exclude C;D] [--tables rom|c] [--bt]
    python3 -B tools/rom-override/rom_override.py ledger [--check | --apply]
"""
import argparse
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import graded_built_audit  # noqa: E402

BODIES = ROOT / "tools/rom-override/bodies.json"
BT_BODIES = ROOT / "tools/rom-override/bodies-bt.json"
SCRIPTS = ("esp32c3.rom.ld", "esp32c3.rom.eco3.ld")
BT_SCRIPTS = ("esp32c3.rom.bt_funcs.ld", "esp32c3.rom.eco3_bt_funcs.ld")
STUBS = ROOT / "tools/rom-override/stubs.json"
STUB_SCRIPTS = ("esp32c3.rom.ble_cca.ld", "esp32c3.rom.ble_test.ld")  # targets/esp32c3/baseline/sdkconfig.ble's choice
ZERO = re.compile(r"^\s*([A-Za-z_]\w*)\s*=\s*0\s*;")
LEDGER = ROOT / "ledger/esp32c3.json"
# Board evidence that a ROM-bound body's C ran on silicon, called from a real caller, in an
# override image: {path: (family, symbols)}. A reached.json maps symbol -> {caller per round}.
REACHED = {
    "evidence/rom-override-01/reached.json": "wifi",   # C3_COVERAGE, cumulative Wi-Fi pair
    "evidence/rom-override-02/bt-reached.json": "btdm",  # fail-then-pass on p1 (Bug #57)
    "evidence/romov-cov-01/reached.json": "wifi",  # C3_COVERAGE app-ab runs on p6 (coord-3)
    "evidence/romov-cov-02/reached-bt-healthy.json": "btdm",  # BLE soak, coverage shard 1/2 (healthy run c3s1)
    "evidence/romov-cov-04/reached-bt-union.json": "btdm",
    "evidence/c3-snowball-08/libbtdm_app/vhci-conn-peripheral-20261222T085011/reached-bt.json": "btdm",  # snowball 08 BLE VHCI connection round, measured peripheral (round 4b), four C3_ROM_OVERRIDE coverage shards (board-3)
    "evidence/c3-snowball-08/libbtdm_app/vhci-conn-central-20261222T081731/reached-bt.json": "btdm",  # snowball 08 BLE VHCI connection round, measured central (round 4a), four C3_ROM_OVERRIDE coverage shards (board-3)
    "evidence/c3-snowball-08/libbtdm_app/vhci-extadv-20261222T074803/reached-bt.json": "btdm",  # snowball 08 BLE VHCI extadv (round 3), four C3_ROM_OVERRIDE coverage shards (board-3)
    "evidence/c3-snowball-08/libbtdm_app/vhci-sweep-20261222T062526/reached-bt.json": "btdm",
    "evidence/c3-snowball-08/libbtdm_app/vhci-dtm-20261222T065718/reached-bt.json": "btdm",  # snowball 08 BLE VHCI DTM (round 2), four C3_ROM_OVERRIDE coverage shards (board-3)  # snowball 08 BLE VHCI sweep (round 1), four C3_ROM_OVERRIDE coverage shards (board-3)  # six healthy BLE coverage shards (coord-4)
    "evidence/romov-board-01/reached-p6-restarts.json": "wifi",  # AP-restart soak, p6
    "evidence/romov-board-01/reached-k6b-modem-ba.json": "wifi",  # modem-sleep + BA, k6b
    "evidence/romov-board-01/reached-k6b-modem-ba-c.json": "wifi",  # same, C table image
    "evidence/romov-coex-02/reached-p6-coex-rom.json": "wifi",  # Wi-Fi + BLE scan, p6
    "evidence/romov-coex-02/reached-p6-coex-c.json": "wifi",  # same, C table image
    # (evidence/c3-snowball-07/reached-romov-libpp*.json are not listed: they hold only flash (not
    # ROM-bound) libpp bodies that ran in an override image, which is reach evidence, not board_reached.)
    "evidence/c3-snowball-03/coex-d-romov-cov-20261218T023952/reached.json": "wifi",  # snowball 03 round D2: coex-station, C3_ROM_OVERRIDE_ONLY hw_timer_set/disable, coverage
    "evidence/c3-snowball-07/coex-romov-6-20261218T234521/reached.json": "wifi",  # snowball 07: coex-station, C3_ROM_OVERRIDE_ONLY the six coex pairs + hw_timer_set/disable, coverage
    "evidence/c3-snowball-08/libphy/a3-jtag-20261219T054435/reached.json": "wifi",  # snowball 08 libphy A3: JTAG hardware breakpoints on the naked trampolines and their C bodies (jtag_reach.py)
    "evidence/c3-snowball-08/libpp/ps-a2-20261219T140518/reached.json": "wifi",
    "evidence/c3-snowball-08/libpp/txop-d2-20261219T152303/reached.json": "wifi",
    "evidence/c3-snowball-08/libpp/dl-dl2-20261219T164751/reached.json": "wifi",
    "evidence/c3-snowball-08/libpp/pm-p1-20261219T190028/reached.json": "wifi",
    "evidence/c3-snowball-08/libnet80211/apiz1r-20261221T154834/reached.json": "wifi",  # snowball 08 libnet80211 round apiz1r: scenario z1 on the rig hostapd AP, C3_ROM_OVERRIDE_ONLY the 11 queue-item-2 bodies, tables rom, coverage
    "evidence/c3-snowball-08/libnet80211/apiqs3-20261222T040458/reached.json": "wifi",  # libnet80211 round apiqs3 (QUEUE-2 S3): scenario qs3, remain-on-channel while streaming, C3_ROM_OVERRIDE_ONLY ieee80211_output_pending_eb, tables c, coverage
    "evidence/c3-snowball-08/libnet80211/apiz7r-20261221T214923/reached.json": "wifi",  # libnet80211 round apiz7r (n80-triage Q1r): scenario z7, C3_ROM_OVERRIDE_ONLY the three Q1r bodies, tables c, coverage
    "evidence/c3-snowball-08/libpp/meshg-gover-20261219T233930/reached.json": "wifi",  # snowball 08 libpp mesh scenario g (non-root, mesh PS), C3_ROM_OVERRIDE_ONLY pm_is_waked, tables rom, coverage  # snowball 08 libpp p1: modem-sleep broadcast probe, C3_ROM_OVERRIDE_ONLY pm_disable_dream_timer, tables rom, coverage  # snowball 08 libpp DL2: legacy TXOP, downlink stream, busy stop; C3_ROM_OVERRIDE_ONLY the 9 group-D bodies, tables c, coverage  # snowball 08 libpp group D2: TXOP/AMPDU/aging/retry workload, C3_ROM_OVERRIDE_ONLY the 9 group-D bodies, tables c, coverage  # snowball 08 libpp group A2: power save with MAC/BB power-down, C3_ROM_OVERRIDE_ONLY the 13 class-A bodies, coverage
}
# These bodies did execute in the named historical captures, but only because an older override
# image still selected a C copy that has since been proved non-retail. Preserve that history in the
# notes without counting it as current board_reached evidence (#768 and #823).
HISTORICAL_REACHED = {
    ("chip726_phyrom_version_num", "wifi"): "reached only via rev0 path (pre-1a391dca)",
    ("rom_txbbgain_to_index", "wifi"): "reached only via rev0 path (pre-1a391dca)",
    ("rom_index_to_txbbgain", "wifi"): "reached only via rev0 path (pre-1a391dca)",
    ("rom_agc_reg_init", "wifi"): "reached only via rev0 path (pre-1a391dca)",
    ("rom_phy_xpd_rf", "wifi"): "reached only via rev0 path (pre-1a391dca)",
    ("rom_set_txcap_reg", "wifi"): "reached only via rev0 path (pre-1a391dca)",
    ("rom_pbus_xpd_tx_on", "wifi"): "reached only via rev0 path (pre-1a391dca)",
    ("rx11NRate2AMPDULimit", "wifi"): "reached only in pre-05975e31 override images",
    ("rssi_margin", "wifi"): "reached only in pre-05975e31 override images",
    ("pm_enable_sleep_delay_timer", "wifi"): "reached only in pre-05975e31 override images",
    ("pm_disable_sleep_delay_timer", "wifi"): "reached only in pre-05975e31 override images",
    ("ppResortTxAMPDU", "wifi"): "reached only in pre-05975e31 override images",
}
# (field, pattern, replacement) applied to the notes and contract of every runs_from entry
# without board_reached: the paired board run these texts cite ran the ROM copy (or nothing).
WHERE = {"rom": "the mask-ROM copy, not this C", "stub": "neither this C nor ROM (the name is bound to 0)"}
TEXT_FIXES = (
    ("notes", r"RV32 differential pass \+ paired C3 board pass \((capture-\w+)\)",
     "RV32 differential pass; the paired C3 board run (\\1) ran {where}"),
    ("notes", r"RV32 differential oracle verified and paired ESP32-C3 board verified\.",
     "RV32 differential oracle verified; the paired ESP32-C3 board run ran {where}."),
    ("notes", r"RV32 differential pass \+ paired ESP32-C3 board run \((capture-\w+)\)\.",
     "RV32 differential pass; the paired ESP32-C3 board run (\\1) ran {where}."),
    ("notes", r"first-try ESP32-C3 board pass(?= —|\))",
     "first-try ESP32-C3 board pass, in which this body ran {where}"),
    ("contract", r"^RV32-verified and board-verified replacement for (.*) \((Wave \d+)\)\.$",
     "RV32-verified replacement for \\1 (\\2); the board run ran {where}."),
    ("contract", r"verified by RV32 differential oracle and paired ESP32-C3 board check\.$",
     "verified by RV32 differential oracle; the paired ESP32-C3 board check ran {where}."),
    # Phrasings of entries that joined the ROM-bound lists on 2026-12-01 (fixtures/ledger-truth-01).
    ("notes", r"RV32 differential oracle \+ paired ESP32-C3 board verified \((capture-\w+)\)\.",
     "RV32 differential oracle verified; the paired ESP32-C3 board run (\\1) ran {where}."),
    ("contract", r"RV32 differential oracle \+ paired ESP32-C3 board verified\.$",
     "RV32 differential oracle verified; the paired ESP32-C3 board run ran {where}."),
)
# Appended to the notes of a board_reached entry: what the board did show.
REACHED_NOTE = ("Its C ran on silicon, from a real caller, only in a C3_ROM_OVERRIDE image "
                "(board_reached).")
COVERAGE_REACHED = "evidence/romov-cov-04/reached-bt-union.json"
COVERAGE_REACHED_NOTE = re.compile(
    r"Its C was reached on silicon, from a real caller, in a coverage-instrumented "
    r"ROM-override image \(shard [^)]+; C3_ROM_OVERRIDE; board_reached\)\.")
# A runs_from entry without board_reached may not claim a board pass in these words.
BOARD_CLAIM = re.compile(r"board[- ](pass|verified|check)(?!.{0,40}\bran\b)", re.I)
ASSIGN = re.compile(r"^\s*([A-Za-z_]\w*)\s*=\s*(0x[0-9a-fA-F]+)\s*;")
# ROM-bound bodies that stay on mask ROM in every override build (ours and the retail control).
# The archive's copy is an empty placeholder (`ret`), but the ROM copy, which every retail image
# runs, does real work. Linking the archive's behaviour in ROM's place therefore changes the image,
# even when our C matches the archive exactly; the per-body oracle grades against the archive and
# cannot see the difference. `stub_mismatches` finds the class (archive copy <= STUB_BYTES, ROM
# copy larger); test_rom_override fails if one is not listed here. A body whose two copies are the
# same size but return different constants (chip726_phyrom_version_num) needs a reader to find it.
# Bodies whose ledger entries gained a `source` on 2026-12-01 (fixtures/ledger-truth-01) and so
# joined the ROM-bound lists. rom-equiv-triage-03 accounts for all 236: seven hazards moved to
# ROM_ONLY; 87 tool-proven identical/equivalent pairs and 11 neutral hooks are selectable. Four
# more identical pairs stay pending because their C copies need controller-private data that the
# reconstructed source set does not define. The remaining 127 non-equal pairs stay pending until
# each has a per-pair manual argument. The later high-slot audit holds two additional, earlier
# bodies whose archive copies call hooks their ROM copies skip. Keep the full populations here so
# the audits cannot silently lose a row.
PENDING_EQUIV_REASON = ("per-pair read (rom-equiv-triage-04) found a ROM/archive difference, or the "
                        "pair awaits its second read; see the pair's row in pairs-read.json")
PENDING_DEPENDENCY_REASON = ("ROM-equivalent C body needs controller-private data that is not "
                             "reconstructed")
PENDING_HIGH_SLOT_REASON = ("exact high table-slot folding found an archive-only hook call; "
                            "the neutral linked hook is not a property of the ROM/archive pair")
TRIAGE_03_ALL = frozenset({
    "btdm_disable_adv_delay_impl",
    "coex_bt_release",
    "coex_bt_request",
    "coex_core_pti_get",
    "coex_core_release",
    "coex_core_request",
    "coex_core_status_get",
    "coex_event_duration_get",
    "coex_hw_timer_disable",
    "coex_hw_timer_enable",
    "coex_hw_timer_set",
    "coex_schm_interval_set",
    "coex_schm_lock",
    "coex_schm_unlock",
    "coex_wifi_release",
    "esp_crc8",
    "hci_le_con_upd_cmd_handler",
    "hci_le_ltk_req_neg_reply_cmd_handler",
    "hci_le_ltk_req_reply_cmd_handler",
    "hci_le_rd_phy_cmd_handler",
    "hci_le_rem_con_param_req_neg_reply_cmd_handler",
    "hci_le_rem_con_param_req_reply_cmd_handler",
    "hci_le_set_phy_cmd_handler",
    "hci_le_start_enc_cmd_handler",
    "ieee80211_align_eb",
    "ieee80211_copy_eb_header",
    "ieee80211_is_tx_allowed",
    "ieee80211_output_pending_eb",
    "ieee80211_recycle_cache_eb",
    "ieee80211_search_node",
    "ieee80211_set_tx_desc",
    "ieee80211_set_tx_pti",
    "ll_connection_param_req_handler",
    "ll_connection_param_rsp_handler",
    "ll_connection_update_ind_handler",
    "ll_enc_req_handler",
    "ll_enc_rsp_handler",
    "ll_pause_enc_req_handler",
    "ll_pause_enc_rsp_handler",
    "ll_phy_req_handler",
    "ll_phy_rsp_handler",
    "ll_phy_update_ind_handler",
    "ll_start_enc_req_handler",
    "ll_start_enc_rsp_handler",
    "llc_encrypt_ind_handler",
    "llc_ll_connection_param_req_pdu_send",
    "llc_ll_connection_param_rsp_pdu_send",
    "llc_ll_connection_update_ind_pdu_send",
    "llc_ll_enc_req_pdu_send",
    "llc_ll_enc_rsp_pdu_send",
    "llc_ll_pause_enc_req_pdu_send",
    "llc_ll_pause_enc_rsp_pdu_send",
    "llc_ll_phy_req_pdu_send",
    "llc_ll_phy_rsp_pdu_send",
    "llc_ll_start_enc_req_pdu_send",
    "llc_ll_start_enc_rsp_pdu_send",
    "llc_llcp_phy_upd_ind_pdu_send",
    "llc_op_con_upd_ind_handler",
    "llc_op_encrypt_ind_handler",
    "llc_op_phy_upd_ind_handler",
    "lld_adv_end_ind_handler",
    "lld_con_estab_ind_handler",
    "lld_con_offset_upd_ind_handler",
    "lld_con_param_upd_cfm_handler",
    "lld_per_adv_end_ind_handler",
    "lld_phy_upd_cfm_handler",
    "lld_scan_req_ind_handler",
    "r_Add2SelfBigHex256",
    "r_AddBigHex256",
    "r_AddBigHexModP256",
    "r_AddP256",
    "r_AddPdiv2_256",
    "r_GF_Jacobian_Point_Addition256",
    "r_GF_Jacobian_Point_Double256",
    "r_GF_Point_Jacobian_To_Affine256",
    "r_MultiplyBigHexByUint32_256",
    "r_MultiplyBigHexModP256",
    "r_MultiplyByU16ModP256",
    "r_SubtractBigHex256",
    "r_SubtractBigHexMod256",
    "r_SubtractBigHexUint32_256",
    "r_SubtractFromSelfBigHex256",
    "r_SubtractFromSelfBigHexSign256",
    "r_aes_ccm_continue",
    "r_aes_ccm_process_e",
    "r_aes_ccm_xor_128_lsb",
    "r_aes_ccm_xor_128_msb",
    "r_bigHexInversion256",
    "r_ecc_abort_key256_generation",
    "r_ecc_gen_new_public_key",
    "r_ecc_gen_new_secret_key",
    "r_ecc_generate_key256",
    "r_ecc_get_debug_Keys",
    "r_ecc_init",
    "r_ecc_is_valid_point",
    "r_ecc_multiplication_event_handler",
    "r_ecc_point_multiplication_win_256",
    "r_hci_acl_tx_data_alloc",
    "r_hci_acl_tx_data_received",
    "r_hci_ble_adv_report_filter_check",
    "r_hci_ble_adv_report_tx_check",
    "r_hci_build_acl_data",
    "r_hci_build_cc_evt",
    "r_hci_build_cs_evt",
    "r_hci_build_evt",
    "r_hci_build_le_evt",
    "r_hci_cmd_get_max_param_size",
    "r_hci_cmd_received",
    "r_hci_cmd_reject",
    "r_hci_tl_c2h_data_flow_on",
    "r_hci_tl_cmd_hdr_rx_evt_handler",
    "r_hci_tl_cmd_pld_rx_evt_handler",
    "r_hci_tl_get_pkt",
    "r_hci_tl_hci_pkt_handler",
    "r_hci_tl_hci_tx_done_evt_handler",
    "r_hci_tl_inc_nb_h2c_cmd_pkts",
    "r_hci_tl_save_pkt",
    "r_hci_tl_send",
    "r_hci_tx_done",
    "r_hci_tx_start",
    "r_hci_tx_trigger",
    "r_isValidSecretKey_256",
    "r_llc_aes_res_cb",
    "r_llc_con_move_cbk",
    "r_llc_con_plan_set_update",
    "r_llc_dl_chg_check",
    "r_llc_hci_con_param_req_evt_send",
    "r_llc_hci_con_upd_info_send",
    "r_llc_hci_enc_evt_send",
    "r_llc_hci_le_phy_upd_cmp_evt_send",
    "r_llc_hci_ltk_request_evt_send",
    "r_llc_iv_skd_rand_gen",
    "r_llc_ll_pause_enc_rsp_ack_handler",
    "r_llc_ll_reject_ind_ack_handler",
    "r_llc_ll_start_enc_rsp_ack_handler",
    "r_llc_loc_con_upd_proc_err_cb",
    "r_llc_loc_encrypt_proc_continue",
    "r_llc_loc_encrypt_proc_continue_hook",
    "r_llc_loc_encrypt_proc_err_cb",
    "r_llc_loc_phy_upd_proc_continue_hook",
    "r_llc_loc_phy_upd_proc_err_cb",
    "r_llc_pref_param_compute",
    "r_llc_rem_con_upd_proc_err_cb",
    "r_llc_rem_encrypt_proc_continue",
    "r_llc_rem_encrypt_proc_err_cb",
    "r_llc_rem_phy_upd_proc_continue",
    "r_llc_rem_phy_upd_proc_continue_hook",
    "r_llc_rem_phy_upd_proc_err_cb",
    "r_llc_sk_gen",
    "r_lld_adv_adv_data_set",
    "r_lld_adv_aux_ch_idx_set",
    "r_lld_adv_aux_evt_canceled_cbk",
    "r_lld_adv_aux_evt_start_cbk",
    "r_lld_adv_aux_evt_start_cbk_hook",
    "r_lld_adv_coex_check_ext_adv_synced",
    "r_lld_adv_coex_env_reset",
    "r_lld_adv_direct_adv_use_rpa_addr_state_get",
    "r_lld_adv_direct_adv_use_rpa_addr_state_set",
    "r_lld_adv_duration_update",
    "r_lld_adv_dynamic_pti_process",
    "r_lld_adv_end",
    "r_lld_adv_evt_canceled_cbk",
    "r_lld_adv_evt_start_cbk",
    "r_lld_adv_evt_start_cbk_hook",
    "r_lld_adv_ext_chain_connectable_construct",
    "r_lld_adv_ext_chain_construct",
    "r_lld_adv_ext_pkt_prepare",
    "r_lld_adv_frm_cbk",
    "r_lld_adv_frm_isr",
    "r_lld_adv_frm_isr_hook",
    "r_lld_adv_frm_skip_isr",
    "r_lld_adv_init",
    "r_lld_adv_pkt_rx",
    "r_lld_adv_pkt_rx_connect_ind",
    "r_lld_adv_pkt_rx_connect_post",
    "r_lld_adv_rand_addr_update",
    "r_lld_adv_restart",
    "r_lld_adv_scan_rsp_data_set",
    "r_lld_adv_set_tx_power",
    "r_lld_adv_start",
    "r_lld_adv_start_init_evt_param",
    "r_lld_adv_start_init_evt_param_hook",
    "r_lld_adv_start_schedule_asap",
    "r_lld_adv_start_set_cs",
    "r_lld_adv_stop",
    "r_lld_adv_sync_info_set",
    "r_lld_adv_sync_info_update",
    "r_lld_cca_bb_sync_found_handle",
    "r_lld_cca_con_evt_end_handle",
    "r_lld_cca_sw_alloc",
    "r_lld_cca_sw_free",
    "r_lld_cca_sw_init",
    "r_lld_ext_adv_dynamic_aux_pti_process",
    "r_lld_ext_adv_dynamic_pti_get",
    "r_lld_ext_adv_dynamic_pti_process",
    "r_lld_init_cal_anchor_point",
    "r_lld_init_compute_winoffset",
    "r_lld_init_connect_req_pack",
    "r_lld_init_end",
    "r_lld_init_evt_canceled_cbk",
    "r_lld_init_evt_end_type_check_state_get",
    "r_lld_init_evt_end_type_check_state_set",
    "r_lld_init_evt_end_type_get",
    "r_lld_init_evt_end_type_set",
    "r_lld_init_evt_start_cbk",
    "r_lld_init_evt_start_cbk_hook",
    "r_lld_init_frm_cbk",
    "r_lld_init_frm_eof_isr",
    "r_lld_init_frm_eof_isr_hook",
    "r_lld_init_frm_skip_isr",
    "r_lld_init_init",
    "r_lld_init_process_pkt_rx",
    "r_lld_init_process_pkt_rx_adv_ext_ind",
    "r_lld_init_process_pkt_rx_adv_ind_or_direct_ind",
    "r_lld_init_process_pkt_rx_aux_connect_rsp",
    "r_lld_init_process_pkt_tx",
    "r_lld_init_process_pkt_tx_cal_con_timestamp",
    "r_lld_init_process_pkt_tx_hook",
    "r_lld_init_sched",
    "r_lld_init_sched_hook",
    "r_lld_init_set_tx_power",
    "r_lld_init_start",
    "r_lld_init_stop",
    "r_lld_legacy_adv_dynamic_pti_get",
    "r_lld_legacy_adv_dynamic_pti_process",
    "r_llm_adv_con_len_check",
    "r_llm_adv_hdl_to_id",
    "r_llm_adv_set_all_release",
    "r_llm_adv_set_dft_params",
    "r_llm_adv_set_release",
    "r_llm_per_adv_slot_dur",
    "r_notEqual256",
    "r_phy_upd_proc_start",
    "r_rw_crypto_aes_ccm",
    "r_specialModP256",
    "wifi_is_started",
})
PENDING_EQUIV = frozenset({
    # rom-equiv-triage-04: each row read per pair; the reason is in pairs-read.json.
    "ieee80211_search_node",  # semantic: see rom-equiv-triage-04
    "r_llc_loc_encrypt_proc_continue",  # archive-only hook call; path back: a build guard pinning the hook body (#1320)
    "r_llc_rem_phy_upd_proc_continue",  # archive-only hook call; path back: a build guard pinning the hook body (#1320)
    "r_lld_adv_aux_evt_start_cbk",  # archive-only hook call; path back: a build guard pinning the hook body (#1320)
    "r_lld_adv_evt_start_cbk",  # archive-only hook call; path back: a build guard pinning the hook body (#1320)
    "r_lld_adv_start_init_evt_param",  # archive-only hook call; path back: a build guard pinning the hook body (#1320)
    "r_lld_init_evt_start_cbk",  # archive-only hook call; path back: a build guard pinning the hook body (#1320)
    "r_lld_init_frm_eof_isr",  # archive-only hook call; path back: a build guard pinning the hook body (#1320)
    "r_lld_init_process_pkt_tx",  # archive-only hook call; path back: a build guard pinning the hook body (#1320)
    "r_lld_init_sched",  # archive-only hook call; path back: a build guard pinning the hook body (#1320)
})

# rom-equiv-triage-04: pairs the per-pair read found equal (compiler-only, assert line numbers,
# a provably dead difference, or a designed indirection). They left PENDING_EQUIV and are selectable.
TRIAGE_04_EQUAL = frozenset({
    # C3 snowball 07 (evidence/c3-snowball-07/romequiv/PAIRS-coex-6.md): equal once coex_core_pre_init
    # has succeeded (ROM env pointers and the coexist_funcs table set); its boot-time allocation
    # failure is out of domain (coordinator ruling, 2026-12-18). Left PENDING_EQUIV.
    "coex_core_pti_get",
    "coex_core_request",
    "coex_core_status_get",
    "coex_schm_interval_set",
    "coex_schm_lock",
    "coex_schm_unlock",
    "coex_hw_timer_disable",
    "coex_hw_timer_set",
    "ieee80211_align_eb",
    "ieee80211_copy_eb_header",
    "ieee80211_output_pending_eb",
    "ieee80211_recycle_cache_eb",
    "ieee80211_set_tx_desc",
    "llc_op_con_upd_ind_handler",
    "lld_scan_req_ind_handler",
    "r_AddBigHexModP256",
    "r_AddPdiv2_256",
    "r_GF_Jacobian_Point_Addition256",
    "r_GF_Jacobian_Point_Double256",
    "r_MultiplyBigHexModP256",
    "r_MultiplyByU16ModP256",
    "r_SubtractBigHex256",
    "r_SubtractBigHexMod256",
    "r_SubtractFromSelfBigHex256",
    "r_aes_ccm_process_e",
    "r_bigHexInversion256",
    "r_ecc_abort_key256_generation",
    "r_ecc_generate_key256",
    "r_ecc_multiplication_event_handler",
    "r_ecc_point_multiplication_win_256",
    "r_hci_acl_tx_data_received",
    "r_hci_ble_adv_report_filter_check",
    "r_hci_build_acl_data",
    "r_hci_build_cc_evt",
    "r_hci_cmd_received",
    "r_hci_cmd_reject",
    "r_hci_tl_cmd_hdr_rx_evt_handler",
    "r_hci_tl_cmd_pld_rx_evt_handler",
    "r_hci_tl_get_pkt",
    "r_hci_tl_hci_pkt_handler",
    "r_hci_tx_done",
    "r_hci_tx_start",
    "r_llc_dl_chg_check",
    "r_llc_hci_con_upd_info_send",
    "r_llc_loc_con_upd_proc_err_cb",
    "r_llc_loc_encrypt_proc_err_cb",
    "r_llc_loc_phy_upd_proc_err_cb",
    "r_llc_rem_encrypt_proc_continue",
    "r_llc_rem_encrypt_proc_err_cb",
    "r_llc_rem_phy_upd_proc_err_cb",
    "r_lld_adv_aux_ch_idx_set",
    "r_lld_adv_aux_evt_canceled_cbk",
    "r_lld_adv_duration_update",
    "r_lld_adv_evt_canceled_cbk",
    "r_lld_adv_ext_chain_connectable_construct",
    "r_lld_adv_ext_pkt_prepare",
    "r_lld_adv_frm_cbk",
    "r_lld_adv_frm_skip_isr",
    "r_lld_adv_pkt_rx_connect_ind",
    "r_lld_adv_pkt_rx_connect_post",
    "r_lld_adv_rand_addr_update",
    "r_lld_adv_restart",
    "r_lld_adv_scan_rsp_data_set",
    "r_lld_adv_set_tx_power",
    "r_lld_adv_start",
    "r_lld_adv_start_schedule_asap",
    "r_lld_adv_start_set_cs",
    "r_lld_adv_sync_info_set",
    "r_lld_adv_sync_info_update",
    "r_lld_ext_adv_dynamic_aux_pti_process",
    "r_lld_ext_adv_dynamic_pti_get",
    "r_lld_ext_adv_dynamic_pti_process",
    "r_lld_init_cal_anchor_point",
    "r_lld_init_end",
    "r_lld_init_evt_canceled_cbk",
    "r_lld_init_frm_cbk",
    "r_lld_init_frm_skip_isr",
    "r_lld_init_init",
    "r_lld_init_process_pkt_rx_adv_ext_ind",
    "r_lld_init_process_pkt_rx_adv_ind_or_direct_ind",
    "r_lld_init_process_pkt_rx_aux_connect_rsp",
    "r_lld_init_process_pkt_tx_cal_con_timestamp",
    "r_lld_init_set_tx_power",
    "r_lld_legacy_adv_dynamic_pti_process",
    "r_llm_adv_con_len_check",
    "r_llm_adv_hdl_to_id",
    "r_llm_adv_set_all_release",
    "r_llm_adv_set_dft_params",
    "r_llm_per_adv_slot_dur",
    "r_specialModP256",
})

PENDING_HIGH_SLOT = frozenset({
    # Archive calls the +2120 hook at entry and exit; ROM does not.  The hook is return-0 today,
    # but that is an image property.  Reconsider only with a build guard that pins the linked hook.
    "r_lld_per_adv_frm_isr",
    # Same shape at +2128.  A real hook would change archive behavior while ROM still skips it.
    "r_lld_sync_frm_eof_isr",
})

PENDING_DEPENDENCY = frozenset({
    # Each pair is instruction-identical, but selecting it makes the removed BLE image resolve a
    # private archive datum that no selected member defines. Keep the accessors on ROM until the
    # globals have their own archive/ROM ownership and initialization evidence.
    "r_lld_init_evt_end_type_check_state_get",  # g_initor_evt_end_type_check
    "r_lld_init_evt_end_type_check_state_set",  # g_initor_evt_end_type_check
    "r_lld_init_evt_end_type_get",              # g_initor_evt_end_abort
    "r_lld_init_evt_end_type_set",              # g_initor_evt_end_abort
})
PENDING = PENDING_EQUIV | PENDING_DEPENDENCY | PENDING_HIGH_SLOT


# 2026-12-21 ruling R1 (evidence/c3-snowball-08/rom-equiv-debt): the hand-written-config ruling
# extends to esp_bt_controller_config_t, so an application may clear enc_en or ble_50_feat_supp.
# These archive handlers gate on that byte (r_sdk_config_get_opts_ext()+32 or +24, copied from the
# config by btdm_controller_init) and ROM's copies do not: terminal DIFFERS, moved from
# PENDING_EQUIV to ROM_ONLY.
OPTS_GATE_24 = frozenset({"hci_le_set_phy_cmd_handler", "ll_phy_req_handler", "ll_phy_rsp_handler", "llc_op_phy_upd_ind_handler", "lld_phy_upd_cfm_handler", "r_lld_adv_dynamic_pti_process"})
OPTS_GATE_32 = frozenset({"hci_le_ltk_req_neg_reply_cmd_handler", "hci_le_ltk_req_reply_cmd_handler", "hci_le_start_enc_cmd_handler", "ll_enc_req_handler", "ll_enc_rsp_handler", "ll_pause_enc_req_handler", "ll_pause_enc_rsp_handler", "ll_start_enc_req_handler", "ll_start_enc_rsp_handler", "llc_encrypt_ind_handler", "llc_op_encrypt_ind_handler", "lld_con_param_upd_cfm_handler"})
RULED_1221_ROM_ONLY = OPTS_GATE_24 | OPTS_GATE_32


ROM_ONLY = {
    "btdm_controller_rom_data_init":
        "ROM's copy (160 B) fills ROM .data_btdm (0x3fcdf09c..0x3fcdf0a8: misc_msg_handler_tab, "
        "which TASK_DESC_MISC points at) and zeroes the controller's ROM .bss up to 0x3fcdf0d0. "
        "Without it ke_task drops message 0x0901 (misc_free_em_buf) and ACL TX wedges after about "
        "30 packets: Bug C1-1, evidence/romov-acl-01.",
    "r_unloaded_area_init":
        "ROM's copy (12 B) tail-calls ip_funcs_eco_init(r_ip_funcs_p); the archive's copy is a bare "
        "ret. Same class as C1-1; no board symptom recorded.",
    "chip726_phyrom_version_num":
        "ROM's copy (eco3 0x40001c34) is `li a0,2; ret`; the libphy archive's copy, and our C, is "
        "`li a0,0; ret`. Its one caller, the image's phy_get_romfunc_addr (libphy, not ROM-bound), "
        "stores the result in phy_rom_version_byte and takes the rev0 path when it is 0: it installs "
        "11 archive bodies into g_phyFuns (+184 rom_agc_reg_init, +188 rom_bb_reg_init, +236 "
        "rom_txbbgain_to_index, +240 rom_index_to_txbbgain, ...) and skips the 5 rev3 ones retail "
        "installs (+648 ram1_wifi_set_tx_gain, +652 rom1_txpwr_cal_track, +588, +584, +572). Same "
        "class as C1-1 (the C matches the archive, which is right for a normal link), but the "
        "constant differs rather than the size, so stub_mismatches cannot find it: "
        "fixtures/rom-equiv-01/triage-02.md hazard 1, evidence/rom-chip726-01.",
    # triage-02 hazards 2-5 (evidence/rom-hazards-02). Same class: the C matches the
    # archive, the archive copy differs from the ROM copy every retail image runs, and every caller
    # in retail (image code calling the bound address, ROM through the pp_wdev_funcs slot) runs ROM.
    "rx11NRate2AMPDULimit":
        "ROM indexes its 15-entry table (0x3ff1b72c) by rate-17; the archive (CSWTCH.61) and our C "
        "index 16 entries by rate-16. Over all 256 rate codes the two differ only at 16 and 24 (HT "
        "MCS0): ROM 0, archive 6490. rcSetTxAmpduLimit stores the limit at rc+124 and "
        "ppCheckTxAMPDUlength stops aggregating past it, so retail sends no A-MPDU at MCS0 and an "
        "override image did. triage-02 hazard 3.",
    "rssi_margin":
        "The 'no RSSI yet' sentinel is 255 in ROM and 127 in the archive and our C. Over all "
        "32 x 256 (rssi, rate) inputs the copies differ only there: rssi 127 gives ROM 32, archive 0; "
        "rssi 255 gives ROM 0, archive 32. The image initialises the per-link RSSI to 127, so early "
        "in a link the TRC PER thresholds shift by up to 32. triage-02 hazard 4.",
    "pm_enable_sleep_delay_timer":
        "The archive copy (and our C) also stores 1 at g_pm+440 after arming the timer; ROM's only "
        "arms it (through g_pm_ptr, which the image's wdev_data_init sets to g_pm). The image's "
        "pm_wake_done skips pm_sleep while g_pm+440 is set, so an override station stayed awake "
        "until pm_sleep_delay_timeout_process where retail sleeps at once. In retail the byte is "
        "kept only by the image's *_disconnected_sleep_delay_timer pair and the two timeout "
        "handlers. triage-02 hazard 2; keep with pm_disable_sleep_delay_timer.",
    "pm_disable_sleep_delay_timer":
        "The archive copy (and our C) also clears g_pm+440; ROM's only disarms the timer. Kept on "
        "ROM with pm_enable_sleep_delay_timer (one of the pair alone would still differ from "
        "retail). triage-02 hazard 2.",
    "ppResortTxAMPDU":
        "After pulling an aged MPDU (or an acked one whose TID has a pending-BAR bit at +38) out of "
        "a TX A-MPDU, ROM takes its header as the Block Ack Request start and later calls "
        "ppFillAMPDUBar + ppReSendBar. The archive and our C take it only when the MPDU's "
        "descriptor has bit 19 (the head mark ppAssembleAMPDU sets) and otherwise reset it to "
        "NULL, so a non-head loss gave ppResumeTxAMPDU + ppProcessTxQ instead of a BAR. "
        "triage-02 hazard 5 (ppResortTxAMPDU).",
    # rom-equiv-triage-03 hazards. The five CCA entry points are deliberately disabled by the
    # ESP32-C3 BLE CCA linker script; selecting their substantial archive bodies would turn a
    # zero/absent retail feature into live code. The other two archive bodies added real behavior
    # after the mask-ROM build and are reached by the current image.
    "r_lld_cca_bb_sync_found_handle":
        "esp32c3.rom.ble_cca.ld deliberately binds this CCA entry point to zero. The archive/C "
        "body is substantial, so replacing the absent retail entry point would enable behavior "
        "that neither mask ROM nor the configured retail image provides. rom-equiv-triage-03.",
    "r_lld_cca_con_evt_end_handle":
        "esp32c3.rom.ble_cca.ld deliberately binds this CCA entry point to zero. The archive/C "
        "body is substantial, so replacing the absent retail entry point would enable behavior "
        "that neither mask ROM nor the configured retail image provides. rom-equiv-triage-03.",
    "r_lld_cca_sw_alloc":
        "esp32c3.rom.ble_cca.ld deliberately binds this CCA entry point to zero. The archive/C "
        "body is substantial, so replacing the absent retail entry point would enable behavior "
        "that neither mask ROM nor the configured retail image provides. rom-equiv-triage-03.",
    "r_lld_cca_sw_free":
        "esp32c3.rom.ble_cca.ld deliberately binds this CCA entry point to zero. The archive/C "
        "body is substantial, so replacing the absent retail entry point would enable behavior "
        "that neither mask ROM nor the configured retail image provides. rom-equiv-triage-03.",
    "r_lld_cca_sw_init":
        "esp32c3.rom.ble_cca.ld deliberately binds this CCA entry point to zero. The archive/C "
        "body is substantial, so replacing the absent retail entry point would enable behavior "
        "that neither mask ROM nor the configured retail image provides. rom-equiv-triage-03.",
    "r_lld_adv_frm_isr":
        "The archive/C copy adds a platform slot-240 query and asserts when option byte 24 is zero "
        "before the advertising-event notification; mask ROM performs the notification without "
        "that query or assertion. The image reaches this body directly. rom-equiv-triage-03.",
    "r_lld_init_start":
        "The archive/C copy calls r_ip_funcs_p+2104 (r_lld_init_start_hook) before and after its "
        "main work. That hook changes initiator descriptors, applies CSA bits, and starts RPA "
        "renewal; mask ROM makes neither call. HCI create-connection paths reach this body. "
        "rom-equiv-triage-03.",
    # rom-equiv-triage-04: the archive copy (and our C) differs from the mask-ROM copy in behaviour,
    # not in a hook or an option gate, so no argument can make the pair equal.
    "hci_le_con_upd_cmd_handler":
        "archive +0x3a..+0x78 (before ROM's first opts check, ROM +0x0..+0x3a): if llc_env[conidx] "
        "!= NULL and cmd interval_min (lhu param+2) <= 10, call r_ip_funcs_p+1992 "
        "(r_lld_con_count_get); if count > 1, or tx/rx PHY (env byte +28/+29) is 3 (coded), send "
        "r_ip_funcs_p+1588 (r_llc_cmd_stat_send)(conidx, opcode, 0x12) and return 0. ROM has no "
        "r_lld_con_count_get call and no 0x12 status (ROM's first status constant is 0x0C). rom-"
        "equiv-triage-04.",
    "ll_connection_param_req_handler":
        "archive +0x6c..+0x72 and +0x148..+0x16a: if PDU interval_min (lhu pdu+2) <= 10, call "
        "r_ip_funcs_p+1992 (r_lld_con_count_get); count > 1 or tx/rx PHY byte +28/+29 == 3 -> "
        "return 0x23 without starting the procedure. ROM has no r_lld_con_count_get call and no "
        "0x23 return. rom-equiv-triage-04.",
    "ll_connection_param_rsp_handler":
        "archive +0xa6..+0xb8: copies PDU halfwords +12 and +14 into the procedure struct at +20 "
        "and +22 (lhu a5,12(s1); sh a5,20(s0); lhu a5,14(s1); sh a5,22(s0)) before calling "
        "r_ip_funcs_p+1524. ROM +0x9e..+0xaa stores only +14, +34, +38; no load of pdu+12/+14 and "
        "no store to proc+20/+22. rom-equiv-triage-04.",
    "ll_connection_update_ind_handler":
        "archive (40 B) is an assertion stub: +0x0..+0x1e r_plf_funcs_p+12 (r_assert_param)(0, 0, "
        "\"llc_con_upd.c\", 1279), then return 0. ROM 474 B is the full LL_CONNECTION_UPDATE_IND "
        "handler. rom-equiv-triage-04.",
    "ll_phy_update_ind_handler":
        "archive (40 B) is an assertion stub: +0x0..+0x1e r_plf_funcs_p+12 (r_assert_param)(0, 0, "
        "\"llc_phy_upd.c\", 1271), then return 0. ROM 238 B is the full LL_PHY_UPDATE_IND handler. "
        "rom-equiv-triage-04.",
    "lld_adv_end_ind_handler":
        "archive llm_adv.o .text.lld_adv_end_ind_handler is a 40-byte stub: +0x0..+0x1e "
        "r_assert_err(0, .LC0, 3418) via r_plf_funcs_p+8, +0x22 return 0. ROM body 0x4002af3e (2068"
        " B) is the full LLD_ADV_END_IND handler: p_llm_env activity lookup, r_llm_cmd_cmp_send, "
        "r_llc_start, r_lld_adv_start, r_hci_send_2_host, ke_msg_alloc, bt_rf_coex_hooks_p calls, "
        "memcpy/memset, etc. rom-equiv-triage-04.",
    "lld_con_estab_ind_handler":
        "archive (38 B) is an assertion stub: +0x0..+0x1c r_plf_funcs_p+8 (r_assert_err)(0, "
        "\"llc_con_upd.c\", 1758), then return 0. ROM 252 B is the full handler. rom-equiv-"
        "triage-04.",
    "r_lld_adv_pkt_rx":
        "RX-status error mask: ROM +0x7c 'lui 0x4000; addi 61' = 0x403D vs archive +0x72 'lui "
        "0x6000; addi 61' = 0x603D, applied to lhu(EM+20*rxidx+2) before 'bne a5,zero,@66' (skip "
        "packet). rom-equiv-triage-04.",
    "r_lld_init_process_pkt_rx":
        "(1) RX status mask: ROM +0x34/+0x46 lui s6,0x4; addi s6,s6,61 (0x403d); archive "
        "+0x36/+0x46 lui s6,0x6; addi 61 (0x603d) - archive additionally drops packets with status "
        "bit 0x2000. (2) archive +0x11a..+0x12a calls r_sdk_config_get_opts_ext via "
        "r_plf_funcs_p+240 and, if opts byte +24 == 0, skips the type dispatch (goes to "
        "rxdesc_free); ROM has no such call. Assert line 864 vs 972. rom-equiv-triage-04.",
    "hci_le_set_phy_cmd_handler":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +24 "
        "(esp_bt_controller_config_t.ble_50_feat_supp) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
    "ll_phy_req_handler":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +24 "
        "(esp_bt_controller_config_t.ble_50_feat_supp) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
    "ll_phy_rsp_handler":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +24 "
        "(esp_bt_controller_config_t.ble_50_feat_supp) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
    "llc_op_phy_upd_ind_handler":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +24 "
        "(esp_bt_controller_config_t.ble_50_feat_supp) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
    "lld_phy_upd_cfm_handler":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +24 "
        "(esp_bt_controller_config_t.ble_50_feat_supp) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
    "r_lld_adv_dynamic_pti_process":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +24 "
        "(esp_bt_controller_config_t.ble_50_feat_supp) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
    "hci_le_ltk_req_neg_reply_cmd_handler":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +32 "
        "(esp_bt_controller_config_t.enc_en) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
    "hci_le_ltk_req_reply_cmd_handler":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +32 "
        "(esp_bt_controller_config_t.enc_en) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
    "hci_le_start_enc_cmd_handler":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +32 "
        "(esp_bt_controller_config_t.enc_en) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
    "ll_enc_req_handler":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +32 "
        "(esp_bt_controller_config_t.enc_en) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
    "ll_enc_rsp_handler":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +32 "
        "(esp_bt_controller_config_t.enc_en) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
    "ll_pause_enc_req_handler":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +32 "
        "(esp_bt_controller_config_t.enc_en) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
    "ll_pause_enc_rsp_handler":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +32 "
        "(esp_bt_controller_config_t.enc_en) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
    "ll_start_enc_req_handler":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +32 "
        "(esp_bt_controller_config_t.enc_en) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
    "ll_start_enc_rsp_handler":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +32 "
        "(esp_bt_controller_config_t.enc_en) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
    "llc_encrypt_ind_handler":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +32 "
        "(esp_bt_controller_config_t.enc_en) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
    "llc_op_encrypt_ind_handler":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +32 "
        "(esp_bt_controller_config_t.enc_en) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
    "lld_con_param_upd_cfm_handler":
        "The archive copy (and our C) returns early unless r_sdk_config_get_opts_ext() byte +32 "
        "(esp_bt_controller_config_t.enc_en) is set; the mask-ROM copy has no such gate. An "
        "application may clear the field (ruling 2026-12-21 R1), so the copies differ in domain. "
        "rom-equiv-triage-04; evidence/c3-snowball-08/rom-equiv-debt.",
}
STUB_BYTES = 4
# ROM-bound names with no ROM code to shadow (the 30 r_*_hook bodies): the bt_funcs script binds
# each to a word in this zero-filled range of ROM's .fixed.text (no function, no jump-table entry
# in the rev3 ROM ELF), and the archive's copy (`li a0,0; ret`) is the only code. They are the
# opposite of the ROM_ONLY shape, so the stub audit accounts for them by address, not by size.
HOOK_SLOT_RANGE = (0x40001c60, 0x40001ce8)
# RAM tables our C fills by symbol name, and the translation unit that fills each.
TABLE_INIT = {"wdev_funcs_init": "pp_wdev_funcs", "net80211_funcs_init": "net80211_funcs"}


def ld_dir():
    return Path(os.environ["IDF_PATH"]) / "components/esp_rom/esp32c3/ld"


def bindings(directory, scripts=SCRIPTS):
    """{symbol: (script, address)} for the hard assignments in scripts."""
    found = {}
    for script in scripts:
        for line in (Path(directory) / script).read_text().splitlines():
            m = ASSIGN.match(line)
            if m:
                found.setdefault(m[1], (script, m[2].lower()))
    return found


def table_slots(source_text, symbol):
    return re.search(rf"\b{re.escape(symbol)}\b", source_text) is not None


def bodies(directory, ledger=graded_built_audit.LEDGER, bt=False):
    bound = bindings(directory, BT_SCRIPTS if bt else SCRIPTS)
    entries = json.loads(Path(ledger).read_text())["entries"]
    tables = {} if bt else {stem: (ROOT / f"targets/esp32c3/baseline/main/rate_helpers/{stem}.c").read_text()
                            for stem in TABLE_INIT}
    rows = []
    for key, symbol, family, source in graded_built_audit.ledger_entries(ledger):
        if family != ("btdm" if bt else "wifi") or symbol not in bound:
            continue
        entry = entries[key]
        script, address = bound[symbol]
        rows.append({
            "symbol": symbol, "archive": Path(entry.get("archive", "libnet80211.a")).name,
            "member": entry["member"], "section": entry["section"], "source": source,
            "rom_script": script, "rom_address": address,
            "table_init": sorted(TABLE_INIT[s] for s, text in tables.items() if table_slots(text, symbol)),
        })
    return sorted(rows, key=lambda r: r["symbol"])


def stubs(directory, ledger=graded_built_audit.LEDGER):
    zero = {}
    for script in STUB_SCRIPTS:
        for line in (Path(directory) / script).read_text().splitlines():
            m = ZERO.match(line)
            if m:
                zero.setdefault(m[1], script)
    rows = [{"key": key, "symbol": symbol, "family": family, "rom_script": zero[symbol]}
            for key, symbol, family, _source in graded_built_audit.ledger_entries(ledger)
            if family in ("btdm", "btdm_flash") and symbol in zero]
    return sorted(rows, key=lambda r: r["key"])


def bound_keys(ledger_path=LEDGER):
    """{ledger key: "rom" | "stub"} for every ledger body a normal link never runs."""
    keys = {(symbol, family): key for key, symbol, family, _ in graded_built_audit.ledger_entries(ledger_path)}
    out = {}
    for path, family in ((BODIES, "wifi"), (BT_BODIES, "btdm")):
        for row in json.loads(path.read_text())["bodies"]:
            out[keys[(row["symbol"], family)]] = "rom"
    for row in json.loads(STUBS.read_text())["bodies"]:
        out[row["key"]] = "stub"
    return out


def reached_keys(ledger_path=LEDGER):
    """{ledger key: evidence path} for the ROM-bound bodies an override board run reached."""
    keys = {(symbol, family): key for key, symbol, family, _ in graded_built_audit.ledger_entries(ledger_path)}
    out = {}
    for path, family in REACHED.items():
        report = json.loads((ROOT / path).read_text())
        # romov_reach.py retains run and overflow totals around the symbol map. Older fixtures
        # predate that report shape and contain the symbol map directly.
        symbols = report.get("reached", report)
        if report.get("method") == "jtag-hardware-breakpoints" and not any(
                run.get("armed") is True for run in (report.get("runs") or {}).values()):
            continue  # jtag_reach.py: no run had every breakpoint armed
        for symbol in symbols:
            if (symbol, family) in HISTORICAL_REACHED:
                continue
            out.setdefault(keys[(symbol, family)], path)  # the first evidence file keeps a body
    return out


def reached_note_keys(ledger_path=LEDGER):
    """{ledger key: precise note} for current board reach evidence.

    The original evidence predates shard metadata and retains its established note. The final
    BT union names the one coverage shard whose entry probe observed each body.
    """
    keys = {(symbol, family): key for key, symbol, family, _ in graded_built_audit.ledger_entries(ledger_path)}
    out = {}
    for path, family in REACHED.items():
        report = json.loads((ROOT / path).read_text())
        symbols = report.get("reached", report)
        for symbol, observation in symbols.items():
            identity = (symbol, family)
            if identity in HISTORICAL_REACHED or keys[identity] in out:
                continue
            note = REACHED_NOTE
            if path == COVERAGE_REACHED:
                shards = [name.removeprefix("caller_") for name in observation
                          if name.startswith("caller_")]
                if len(shards) != 1:
                    raise SystemExit(f"{path}: {symbol} has {len(shards)} coverage shards, expected one")
                note = ("Its C was reached on silicon, from a real caller, in a coverage-instrumented "
                        f"ROM-override image (shard {shards[0]}; C3_ROM_OVERRIDE; board_reached).")
            out[keys[identity]] = note
    return out


def historical_reached_keys(ledger_path=LEDGER):
    """{ledger key: history note} excluded from the current board_reached count."""
    keys = {(symbol, family): key for key, symbol, family, _ in graded_built_audit.ledger_entries(ledger_path)}
    return {keys[identity]: note for identity, note in HISTORICAL_REACHED.items()}


def fix_text(entry, where):
    changed = dict(entry)
    for field, pattern, replacement in TEXT_FIXES:
        if field in changed:
            changed[field] = re.sub(pattern, replacement.format(where=where), changed[field])
    return changed


def sync_ledger(ledger, ledger_path=LEDGER):
    """Set runs_from/board_reached and fix board-pass text in ledger (parsed JSON) in place.
    Returns [(key, field)] changed."""
    bound, reached = bound_keys(ledger_path), reached_keys(ledger_path)
    reached_notes = reached_note_keys(ledger_path)
    historical = historical_reached_keys(ledger_path)
    stale = sorted(set(reached) - set(bound))
    if stale:
        raise SystemExit(f"board_reached for bodies that are not ROM-bound: {', '.join(stale)}")
    changes = []
    for key, entry in ledger["entries"].items():
        want = bound.get(key)
        if entry.get("runs_from") != want:
            changes.append((key, "runs_from"))
            if want:
                entry["runs_from"] = want
            else:
                entry.pop("runs_from", None)
        if entry.get("board_reached") != reached.get(key):
            changes.append((key, "board_reached"))
            if key in reached:
                entry["board_reached"] = reached[key]
            else:
                entry.pop("board_reached", None)
        if want:
            fixed = fix_text(entry, WHERE[want])
            if key in historical:
                notes = re.sub(r"\s*" + re.escape(REACHED_NOTE), "", fixed.get("notes", "")).rstrip()
                notes = notes.replace("the paired ESP32-C3 board run ran the mask-ROM copy, not this C",
                                      "the historical ESP32-C3 override board run reached this C")
                notes = notes.replace("first-try ESP32-C3 board pass, in which this body ran the "
                                      "mask-ROM copy, not this C",
                                      "historical ESP32-C3 override board run reached this C")
                if "reached this C" not in notes and "Its C ran on silicon" not in notes:
                    notes = (notes + (" " if notes.endswith(".") else ". ") if notes else "")
                    notes += "Its C ran on silicon in the historical C3_ROM_OVERRIDE capture."
                history = historical[key]
                if history not in notes:
                    notes = (notes + (" " if notes.endswith(".") else ". ") if notes else "") + history + "."
                fixed["notes"] = notes
            if key in reached and reached_notes[key] not in fixed.get("notes", ""):
                notes = re.sub(r"\s*" + re.escape(REACHED_NOTE), "", fixed.get("notes", "")).rstrip()
                notes = re.sub(r"\s*" + COVERAGE_REACHED_NOTE.pattern, "", notes).rstrip()
                fixed["notes"] = ((notes + (" " if notes.endswith(".") else ". ")) if notes else "") + reached_notes[key]
            for field in ("notes", "contract"):
                if fixed.get(field) != entry.get(field):
                    changes.append((key, field))
                    entry[field] = fixed[field]
    return changes


def board_claims(ledger):
    """Keys of runs_from entries without board_reached whose notes or contract still claim a
    board pass."""
    return sorted(key for key, entry in ledger["entries"].items()
                  if entry.get("runs_from") and not entry.get("board_reached")
                  and any(BOARD_CLAIM.search(entry.get(f, "")) for f in ("notes", "contract")))


def render_bodies(rows):
    return json.dumps({"generated_by": "tools/rom-override/rom_override.py bodies",
                       "count": len(rows), "bodies": rows}, indent=1) + "\n"


def load_bodies(bt=False):
    rows = json.loads(BODIES.read_text())["bodies"]
    return rows + json.loads(BT_BODIES.read_text())["bodies"] if bt else rows


def split(value):
    return [s for s in re.split(r"[;,\s]+", value or "") if s]


def revoked(ledger_path=LEDGER):
    """Ledger keys whose evidence_strength is `revoked`: today's oracle shows their C diverging from
    retail (evidence/c3-strength-audit-01). The override never links them; the mask ROM copy runs."""
    entries = json.loads(Path(ledger_path).read_text())["entries"]
    return {k for k, e in entries.items() if e.get("evidence_strength") == "revoked"}


def select(rows, only=(), exclude=(), revoked_keys=None):
    revoked_keys = revoked() if revoked_keys is None else revoked_keys
    names = [r["symbol"] for r in rows]
    unknown = sorted((set(only) | set(exclude)) - set(names))
    if unknown:
        raise SystemExit(f"not ROM-bound ledger bodies: {', '.join(unknown)}")
    pinned = sorted(set(only) & set(ROM_ONLY))
    if pinned:
        raise SystemExit(f"ROM_ONLY bodies stay on mask ROM: {', '.join(pinned)}")
    pending = sorted(set(only) & PENDING)
    if pending:
        reasons = []
        if set(pending) & PENDING_EQUIV:
            reasons.append(PENDING_EQUIV_REASON)
        if set(pending) & PENDING_DEPENDENCY:
            reasons.append(PENDING_DEPENDENCY_REASON)
        if set(pending) & PENDING_HIGH_SLOT:
            reasons.append(PENDING_HIGH_SLOT_REASON)
        raise SystemExit(f"PENDING bodies stay on mask ROM ({'; '.join(reasons)}): {', '.join(pending)}")
    refused = sorted(set(only) & revoked_keys)
    if refused:
        raise SystemExit(f"revoked bodies stay on mask ROM (their C diverges from retail): {', '.join(refused)}")
    chosen = [n for n in names if (not only or n in only) and n not in exclude and n not in ROM_ONLY
              and n not in PENDING and n not in revoked_keys]
    return chosen


def defined_sizes(path, nm="riscv32-esp-elf-nm"):
    """{symbol: size} for the text symbols path defines (the first definition of a name wins)."""
    import subprocess
    out = subprocess.run([nm, "-S", "--defined-only", str(path)], capture_output=True, text=True,
                         check=True).stdout
    sizes = {}
    for line in out.splitlines():
        fields = line.split()
        if len(fields) == 4 and fields[2] in "TtWw":
            sizes.setdefault(fields[3], int(fields[1], 16))
    return sizes


def stub_mismatches(rows, archive_sizes, rom_sizes):
    """(mismatches, uncompared). mismatches: bodies whose archive copy is an empty placeholder
    (<= STUB_BYTES) while the ROM copy the retail image runs is larger. uncompared: bodies missing
    from either side, which the caller must account for. archive_sizes: {archive: {symbol: size}};
    rom_sizes: {symbol: size}."""
    mismatches, uncompared = [], []
    for r in rows:
        mine, rom = archive_sizes.get(r["archive"], {}).get(r["symbol"]), rom_sizes.get(r["symbol"])
        if mine is None or rom is None:
            uncompared.append(r["symbol"])
        elif mine <= STUB_BYTES < rom:
            mismatches.append(r["symbol"])
    return sorted(mismatches), sorted(uncompared)


def write_ld(out, chosen, directory, tables, rows, bt=False):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    bound = bindings(directory)
    wanted = set(chosen)
    for script in SCRIPTS + (BT_SCRIPTS if bt else ()):
        lines = []
        for line in (Path(directory) / script).read_text().splitlines():
            m = ASSIGN.match(line)
            if m and m[1] in wanted:
                line = f"/* C3_ROM_OVERRIDE: linked from C */ /* {line.strip()} */"
            lines.append(line)
        target = out / script.replace(".ld", ".c3override.ld")
        update(target, "\n".join(lines) + "\n")
    slots = []
    header = ["/* Generated by tools/rom-override/rom_override.py: keep RAM-table slots on ROM. */"]
    in_tables = {r["symbol"] for r in rows if r["table_init"]}
    if tables == "rom":
        for name in (n for n in chosen if n in in_tables):
            slots.append(f"c3_rom_{name} = {bound[name][1]};")
            header.append(f"#define {name} c3_rom_{name}")
    update(out / "esp32c3.rom.c3slots.ld", "\n".join(["/* ROM addresses for RAM-table slots */"] + slots) + "\n")
    update(out / "rom_slots.h", "\n".join(header) + "\n")
    update(out / "selected.txt", "".join(f"{n}\n" for n in chosen))
    by_symbol = {r["symbol"]: r for r in rows}
    stems = sorted({Path(by_symbol[n]["source"]).stem for n in chosen if "source" in by_symbol[n]})
    update(out / "sources.txt", "".join(f"{s}\n" for s in stems))


def retail_fragment(chosen, rows):
    """An ldgen fragment keeping the retail copies of the chosen bodies in IRAM.

    A .text.NAME body maps by symbol (`member:NAME (noflash)`). A body in a numbered section
    (.wifiextrairam.47, .wifislpiram.18, ...: classes ESP-IDF maps to IRAM only under some
    Kconfig options) maps by its exact section name, through a sections/scheme pair per object,
    since the same numbered name means another body in another object. .iram1.* is IRAM already.
    """
    by_archive, numbered = {}, {}
    for row in rows:
        if row["symbol"] not in chosen or row["section"].startswith(".iram1"):
            continue
        member = Path(row["member"]).stem
        if row["section"] == f".text.{row['symbol']}":
            by_archive.setdefault(row["archive"], []).append(f"{member}:{row['symbol']} (noflash)")
        else:
            numbered.setdefault((row["archive"], member), set()).add(row["section"])
    lines = ["# Generated by tools/rom-override/rom_override.py ld --retail: retail copies of",
             "# the ROM-bound bodies run from IRAM, as ROM code is always executable."]
    for (archive, member), sections in sorted(numbered.items()):
        tag = f"c3_romov_{Path(archive).stem}_{member}"
        lines += ["", f"[sections:{tag}]", "entries:"] + [f"    {s}" for s in sorted(sections)]
        lines += ["", f"[scheme:{tag}]", "entries:", f"    {tag} -> iram0_text"]
        by_archive.setdefault(archive, []).append(f"{member} ({tag})")
    for archive in sorted(by_archive):
        lines += ["", f"[mapping:c3_rom_override_retail_{Path(archive).stem}]", f"archive: {archive}", "entries:"]
        lines += [f"    {entry}" for entry in sorted(by_archive[archive])]
    return "\n".join(lines) + "\n"


def update(path, text):
    if not path.exists() or path.read_text() != text:
        path.write_text(text)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("bodies")
    b.add_argument("--check", action="store_true")
    b.add_argument("--ld-dir", type=Path)
    w = sub.add_parser("ld")
    w.add_argument("out", type=Path)
    w.add_argument("--ld-dir", type=Path)
    w.add_argument("--only", default="")
    w.add_argument("--exclude", default="")
    w.add_argument("--tables", choices=("rom", "c"), default="rom")
    w.add_argument("--bt", action="store_true", help="also the BT controller's ROM-bound bodies (bodies-bt.json)")
    w.add_argument("--retail", action="store_true", help="retail control: also write rom_override_retail.lf")
    g = sub.add_parser("ledger")
    g.add_argument("--check", action="store_true")
    g.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "ledger":
        ledger = json.loads(LEDGER.read_text())
        changes = sync_ledger(ledger)
        claims = board_claims(ledger)
        values = list(ledger["entries"].values())
        counts = {kind: sum(e.get("runs_from") == kind for e in values) for kind in ("rom", "stub")}
        counts["board_reached"] = sum(bool(e.get("board_reached")) for e in values)
        print(f"ledger: runs_from rom {counts['rom']}, stub {counts['stub']}, board_reached "
              f"{counts['board_reached']}; {len(changes)} field change(s) needed")
        if claims:
            print(f"ledger: {len(claims)} ROM-bound bodies still claim a board pass: {', '.join(claims[:10])}")
        if args.apply:
            LEDGER.write_text(json.dumps(ledger, indent=2) + "\n")
            return 1 if claims else 0
        return 1 if (args.check and changes) or claims else 0
    directory = args.ld_dir or ld_dir()
    if args.command == "bodies":
        text = render_bodies(stubs(directory))
        if args.check and (not STUBS.exists() or STUBS.read_text() != text):
            sys.exit(f"{STUBS} is stale; rerun rom_override.py bodies")
        if not args.check:
            STUBS.write_text(text)
            print(f"wrote {STUBS} ({json.loads(text)['count']} bodies)")
        for path, bt in ((BODIES, False), (BT_BODIES, True)):
            text = render_bodies(bodies(directory, bt=bt))
            if args.check:
                if not path.exists() or path.read_text() != text:
                    sys.exit(f"{path} is stale; rerun rom_override.py bodies")
                continue
            path.write_text(text)
            print(f"wrote {path} ({json.loads(text)['count']} bodies)")
        return 0
    if args.retail and args.tables != "c":
        sys.exit("--retail needs --tables c: the retail table initialisers name the bodies")
    rows = load_bodies(bt=args.bt)
    bound = bindings(directory, SCRIPTS + (BT_SCRIPTS if args.bt else ()))
    stale = [r["symbol"] for r in rows if bound.get(r["symbol"], (None, None))[1] != r["rom_address"]]
    if stale:
        sys.exit(f"bodies.json does not match {directory}: {', '.join(stale)}")
    chosen = select(rows, split(args.only), split(args.exclude))
    write_ld(args.out, chosen, directory, args.tables, rows, bt=args.bt)
    if args.retail:
        update(Path(args.out) / "rom_override_retail.lf", retail_fragment(set(chosen), rows))
    print(f"rom-override: {len(chosen)} of {len(rows)} ROM-bound bodies linked from C (tables: {args.tables}"
          f"{', with the BT controller' if args.bt else ''})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
