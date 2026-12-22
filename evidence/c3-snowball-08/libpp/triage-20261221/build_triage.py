#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Build ../triage-20261221.json: one status for every libpp ledger candidate (pp-triage).

The libpp counterpart of libnet80211/triage-20261221/build_triage.py. Inputs: ledger/esp32c3.json,
../dispositions.json, ../desk-3.json, ../desk-4.json, ../desk-4-ftm-audit.json, and the decisions
below (2026-12-21; the README section "Triage (2026-12-21)" gives the reasons). It also writes
this triage's terminal entries and desk 3's 28 terminal entries into ../dispositions.json (idempotent). No unmerged ref
carries libpp state at triage time: claude/c3-reach's rounds apiz5 and apiz6 instrument
libnet80211 only, and every pp-desk branch is merged.

    python3 -B evidence/c3-snowball-08/libpp/triage-20261221/build_triage.py

Statuses (exactly one per candidate):
  disposed                  terminal entry in dispositions.json (desk 3's 28 copied in here, with
                            source tags, per the coordinator's 2026-12-21 ruling)
  disposed-new              terminal entry added by this triage under the coordinator's 2026-12-21
                            rulings (dispositions.json)
  reached-pending-merge     promoted by an unmerged board round (none for libpp)
  held                      held (private); see coordinator. Counted only; names not tracked.
  already-run-not-entered   a libpp-instrumented round ran its route and it was not entered or not
                            credited; "why" says why, "route" gives the fix
  board-route               no libpp-instrumented round has run its route; "route" names the round
  blocked                   needs a non-board prerequisite first (named in "route")

A round counts as having run a route only if it instrumented the body (C3_COVERAGE=libpp.a, a
libpp shard holding it, a JTAG breakpoint on it, or override coverage that gives receipts). A
libnet80211-only round that called the public API is noted, not counted.
"""
import json
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
EVID = HERE.parent

# Commit that last wrote each dispositions.json key -> where it is argued.
DESK = {
    "3bcdb9d8": "README 'libpp: 193 no-c3-caller dispositions (2026-12-19)'",
    "39414d60": "README 'libpp dispositions: two no-c3-caller bodies; ppResortTxAMPDU to the ROM-bound group'",
    "611203d6": "README 'libpp: two esf_buf default handlers out of domain'",
    "fe310bfe": "README 'libpp downlink image' (Disposition)",
    "4bd6e037": "README 'libpp group C: TKIP and PMF' (Results)",
    "446dbcd3": "README 'libpp remaining items: desk gate analyses'",
    "6e2ca731": "commit 6e2ca731 (ic_reset_rx_ba rig-gap after a bounded writer trace)",
    "b30e4d99": "commit b30e4d99 (ppRecycleAmpdu rig-gap, block-ack initiation gate)",
    "0c4071b4": "README 'libpp TXOP bookkeeping: saturating legacy round, two rig-gaps'",
    "00f6620f": "README 'libpp hal_tsf.o desk pass (pp-desk-1)'; dispositions.json desk_notes",
    "5da6bb09": "README 'libpp hal_tsf.o desk pass (pp-desk-1)'; coordinator 2026-12-21 compiled-out-gate ruling",
    "2077d917": "README 'libpp hal_tsf.o desk pass (pp-desk-1)'; desk-1 rulings",
    "a8f496d2": "README-desk-4.md (desk 4, and desk 4b rulings)",
    "d0e86f9a": "README-desk-4.md 'Desk 4b, second commit: the FTM initiator API does not link'",
}

# Held (private); see coordinator. The list is the coordinator's and is not tracked (coordinator
# 2026-12-21, "rulings: claims audit"). Default path: local/embargo/pp-triage-held.json (a JSON list of
# ledger keys); override with PP_TRIAGE_HELD.
HELD = json.loads(Path(os.environ.get("PP_TRIAGE_HELD", ROOT / "local/embargo/pp-triage-held.json")).read_text())

# Terminal dispositions added by this triage (written into dispositions.json "dispositions").
NEW_DISPOSITIONS = {
    "wdev_process_tsf_timer": {
        "member": "wdev.o (libpp.a)",
        "now": "rig-gap",
        "reason_and_attempts": (
            "Its only reference is wDev_ProcessFiq (whole), which calls it when the PWR interrupt status word "
            "(hal_pwr_interrupt_get_event) has a bit in 0x1e0 (desk-4.json, refscan). That is the same trigger as "
            "pm_on_tsf_timer, whose only route is signal 27 posted by this body: desk 3's store census of the "
            "interrupt-enable register over flash and the rev0/rev3/rev101 ROMs finds only tsf_hal_set_timer_intr_enable "
            "and hal_enable_tsf_timer, both no-c3-caller, and the register is undocumented, so its read is "
            "unconstrained (12-18 ruling). Coordinator 2026-12-21 ('libpp desk-3 questions') ruled pm_on_tsf_timer "
            "rig-gap on that basis: a hardware status the rig cannot induce. This body sits on the same trigger, one "
            "call earlier. Desk 4 left it open only because it had no writer census of the enable register; desk 3's "
            "census is that census. Attempts: none of the libpp rounds (reach R1-R5, tw1, ps-a1/a2, txop, dl, sec, "
            "pm-p1, meshg, apiz3/3b) entered it."),
        "source": "libpp/triage-20261221 (pp-triage 2026-12-21); accepted by the coordinator 2026-12-21",
    },
    "wDev_ftm_record_t2t3": {
        "member": "wdev.o (libpp.a)",
        "now": "disabled-by-esp-idf",
        "reason_and_attempts": (
            "Coordinator 2026-12-21 ruling 'the FTM initiator API does not link in a default build', applied by the "
            "coordinator to this body on 2026-12-21 (pp-triage). Its only caller is wDev_record_ftm_data_local +0xb2, "
            "for a received unicast FTM frame (category 4, action 33) without the more-data/retry flags; "
            "wDev_ProcessRxSucData hands a frame to wDev_record_ftm_data only when it matched one of the board's own "
            "interfaces. A peer sends such a frame only in reply to an FTM request from the board, and the code that "
            "sends that request (esp_wifi_ftm_initiate_session's chain) does not link without "
            "CONFIG_ESP_WIFI_FTM_ENABLE (default n). Attempt: apiz3b instrumented it (libpp.a@4/8) with feature_caps "
            "bit 2 on ordinary traffic and did not enter it; its sibling bodies on the same path "
            "(wDev_record_ftm_data, wDev_record_ftm_data_local, hal_mac_ftm_get_t3) became whole there."),
        "source": "libpp/triage-20261221 (pp-triage 2026-12-21; coordinator ruling)",
    },
}

# The six MAC power-down callees (coordinator 2026-12-21: no opt-in round; census, then disabled-by-esp-idf).
MACSLEEP_BASIS = (
    "Caller census (pp-triage 2026-12-21; libpp/refscan.py, desk-3/wdevslots.py, desk-3/romslots.py, "
    "desk-3/romcallers.py, and relocation/anchor scans of every pinned archive and the rev0/rev3/rev101 ROM listings). "
    "{caller}. wdev_mac_special_reg_store/_load are called only from wdev_mac_sleep/_wakeup (and fill pp_wdev_funcs "
    "+528/+524, read only by ROM wdev_mac_sleep/_wakeup); wdev_mac_sleep/_wakeup are called only from pm_mac_sleep/"
    "_wakeup (and fill +508/+512, read only by ROM pm_mac_sleep/_wakeup); all six names are ROM-bound "
    "(esp32c3.rom.ld 712-713, 805-808), so the flash bodies run only in the override caller set. pm_mac_sleep/"
    "_wakeup are entered from (a) ESP-IDF's MAC/BB power-down callbacks, registered only under CONFIG_MAC_BB_PD "
    "(sdkconfig.rename of ESP_PHY_MAC_BB_PD: default n, depends on FREERTOS_USE_TICKLESS_IDLE, default n; "
    "wifi_init.c:422-429); (b) libnet80211 wifi_hw_start/wifi_hw_stop and wifi_rf_phy_enable/_disable (flash and the "
    "ROM copies through pp_wdev_funcs +592/+588), every call gated on g_mac_sleep_en, whose only writer is "
    "esp_wifi_internal_set_mac_sleep (esp_private/wifi.h; ESP-IDF calls it only inside #if CONFIG_MAC_BB_PD, "
    "wifi_init.c:157-202; ROM code only loads it through g_mac_sleep_en_ptr); (c) rev0 ROM ppTask's +592 read, gated "
    "on wDevMacSleep byte 1, which only wdev_mac_sleep/_wakeup write. So with the default sdkconfig none of them runs. "
    "ps-a2 (an opt-in CONFIG_ESP_PHY_MAC_BB_PD image) ran the callers; no further opt-in round (coordinator 2026-12-21).")
MACSLEEP = {
    "hal_beacon_ie_crc_get": ("hal_mac.o", "Its only reference is a call in wdev_mac_special_reg_store"),
    "hal_beacon_ie_crc_set": ("hal_mac.o", "Its only reference is a call in wdev_mac_special_reg_load"),
    "hal_disable_mac": ("hal_mac.o", "Its only reference is a call in wdev_mac_sleep"),
    "hal_enable_mac": ("hal_mac.o", "Its only reference is a call in wdev_mac_wakeup"),
    "hal_ba_session_store": ("hal_ampdu.o", "Its only reference is a call in wdev_mac_special_reg_store"),
    "hal_ba_session_restore": ("hal_ampdu.o", "Its only reference is a call in wdev_mac_special_reg_load"),
}
for _k, (_m, _c) in MACSLEEP.items():
    NEW_DISPOSITIONS[_k] = {"member": f"{_m} (libpp.a)", "now": "disabled-by-esp-idf",
                            "reason_and_attempts": MACSLEEP_BASIS.format(caller=_c),
                            "source": "libpp/triage-20261221 (pp-triage 2026-12-21; coordinator ruling)"}

R = "board-route"
A = "already-run-not-entered"
B = "blocked"
DECIDED = {
    # PP1: one board, our AP, C3_COVERAGE=libpp.a, JTAG attached
    "dbg_lmac_statis_dump": (R, "PP1-I", "esp_wifi_statis_dump",
        "P-STATIS. apiy step 1 and apiz1 phase 2 called esp_wifi_statis_dump under libnet80211-only coverage."),
    "dbg_lmac_rxtx_statis_dump": (R, "PP1-I", "dbg_lmac_statis_dump", "P-STATIS (module bit 0x2)"),
    "dbg_lmac_hw_statis_dump": (R, "PP1-I", "dbg_lmac_statis_dump", "P-STATIS (module bit 0x4)"),
    "dbg_lmac_diag_statis_dump": (R, "PP1-I", "dbg_lmac_statis_dump", "P-STATIS (module bit 0x8)"),
    "dbg_lmac_ps_statis_dump": (R, "PP1-I", "dbg_lmac_statis_dump", "P-STATIS (module bit 0x10)"),
    "esf_buf_statis_dump": (R, "PP1-I", "dbg_lmac_statis_dump", "P-STATIS (module bit 0x1)"),
    "ic_set_bar_rate": (R, "PP1-I", "esp_wifi_config_11b_rate",
        "P-11B. apih called the API under libnet80211-only coverage (it reached the +0x8a call)."),
    "ppSetBarRate": (R, "PP1-I", "ic_set_bar_rate", "P-11B; cleared to run (coordinator 2026-12-21, desk-3 questions)"),
    "rcSetBarRate": (R, "PP1-I", "ppSetBarRate", "P-11B; not held (coordinator 2026-12-21, desk-4 questions)"),
    "ic_trc_update_def_rate": (R, "PP1-I", "esp_wifi_config_11b_rate", "P-11B"),
    "trc_update_def_rate": (R, "PP1-I", "ic_trc_update_def_rate", "P-11B; four arms (ifx 0/1 x disable 0/1)"),
    "esp_mesh_set_6m_rate": (R, "PP1-I", "app (public esp_mesh_internal.h)", "P-6M"),
    "ic_set_bssid": (R, "PP1-J", "wifi_set_rx_policy (station start, join)",
        "P-JTAG-ASM: a naked asm tail call, so only a JTAG plain breakpoint measures it."),
    "wDev_enable_low_rate": (R, "PP1-P", "ieee80211_phy_init",
        "P-LR. apiy steps 7-8 and apiz5 step 4 set LR under libnet80211-only coverage. Also rides on n80 Q2 "
        "(SoftAP with LR) with libpp.a@2/8."),
    "hal_mac_enable_low_rate": (R, "PP1-P", "wDev_enable_low_rate", "P-LR (tail call)"),
    "rc11BRate2SchedIdx": (R, "PP1-P", "rcUpdateRate (rc+116)",
        "P-TRC-PHYMODE, 11b-only phase. Gate rc+14 == 2 has no known writer (PP-D1); if not entered, PP-D1 decides."),
    "rcLoRaRate2SchedIdx": (R, "Q2+pp", "rcUpdateRate (rc+116)",
        "P-TRC-PHYMODE, LR phymode: needs an LR peer, so it rides on n80 Q2 (SoftAP and stations with LR) with "
        "libpp.a@8/8. Same rc+14 gate as rc11BRate2SchedIdx (PP-D1)."),
    "is_off_channel": (A, "PP1-B", "wifi_set_band_mode_process / send_wake_null_timeout_process",
        "tw1 step H (APSTA reconnect, full libpp coverage) did not enter it. Which gate failed is not shown; tw1 "
        "set WIFI_PS_NONE just before step H. Fix: PP1-B calls esp_wifi_set_band_mode while connected (the second "
        "caller, not tried in any libpp round), and PP1-C repeats APSTA with the default PS. Also rides on n80 Q3 "
        "M4 with libpp.a@8/8: apif-b entered send_wake_null_timeout_process on the mesh child, and desk 3 reads "
        "the call as unconditional."),
    "pm_enable_send_wake_null_on_channel": (A, "PP1-C", "send_wake_null_timeout_process",
        "jtag7 and tw1 armed a JTAG breakpoint on it and neither hit; tw1's APSTA step never reached its caller "
        "(is_off_channel was not entered either). Fix: APSTA with default PS and a scan started at the STA "
        "CONNECTED event, so the 300 ms wake-null timer fires off the home channel; JTAG (naked source)."),
    "ic_get_next_bcnoffset": (A, "PP1-C", "cnx_softap_csa",
        "tw1 step H ran P-CSA mirrored (SoftAP on 6, the STA joins our AP on 1) under full libpp coverage and did "
        "not enter it. libnet80211 was not instrumented, so which cnx_softap_csa gate failed is not shown, and no "
        "station was associated to the SoftAP. Fix: PP1-C (SoftAP on 1, STA to our AP on 6, default PS) with "
        "libnet80211 coverage too; and n80 Q2's last step with stations associated (libpp.a@8/8)."),
    "wDev_Get_Next_BcnOffset": (A, "PP1-C", "ic_get_next_bcnoffset (tail call)", "as ic_get_next_bcnoffset (tw1); libpp.a@6/8 on Q2"),
    "pm_coex_customized_wifi_time_slice": (R, "PP1-K", "scan_op_end",
        "P-KEEPALIVE-SCAN: g_pm+576 is set only by pm_keep_alive_timeout_process. ps-a1 idled past the keep-alive "
        "time with no scan running."),
    "hal_mac_rx_set_base": (R, "PP1-R", "wDev_AppendRxBlocks", "P-RXEXHAUST"),
    "wdev_dump_rx_linked_list": (R, "PP1-R", "wDev_AppendRxBlocks",
        "P-RXEXHAUST, riding along: it needs the MAC to ignore a reload for 99,999 polls. If PP1-R does not enter "
        "it, it becomes rig-gap (a MAC stall the rig cannot induce)."),
    "rc11GRate2SchedIdx": (A, "PP-D1", "rcUpdateRate (rc+116)",
        "dl1 and dl1s associated in 11g (full libpp coverage) with sustained and saturating uplink; rcUpdatePhyMode "
        "and rcUpdateRate ran, but the rc+14 == 2 arm did not. Its writer is unresolved (desk 4). PP1-P repeats "
        "11bg at no cost; after that, PP-D1."),
    # PP2: ROM override + JTAG on the default chain
    "ic_ebuf_recycle_tx": (R, "PP2", "ieee80211_mgmt_output and the other TX paths (override)",
        "P-ROMOV-JTAG: ROM-bound, uninstrumented (startup-hang exclusion); jtag7 did not arm it. Any join on the "
        "override image with a JTAG plain breakpoint."),
    "lmacRxDone": (R, "PP2", "wDev_IndicateFrame (flash), slot +476",
        "P-ROMOV-JTAG: a naked register-preserving shim; JTAG plain breakpoint on the override image."),
    # PP3: coex-station rerun
    "pm_coex_go_to_sleep": (A, "PP3", "pm_coex_slice_timeout_process (tail call)",
        "c3-snowball-07/libpp-coex-cov-wpa2-20261218T111025 recorded it as the caller of pm_go_to_sleep, so it "
        "ran, but that image linked the retail body, so it was not credited. Fix: rerun apps/coex-station with "
        "its C linked and C3_COVERAGE=libpp.a, checking the image instruments it first."),
    # PP4: control-frame probe
    "wDev_IndicateCtrlFrame": (R, "PP4", "wDev_ProcessRxSucData",
        "P-CTRLFRAME: never run. Only our own devices' control frames count (coordinator 2026-12-21); rig-gap "
        "unless our AP card or C3 peers send subtypes 0-7, 14 or 15 (PP4 precheck)."),
    # Ride-alongs on the libnet80211 queue
    "pm_on_probe_resp_rx": (R, "Q1+pp", "sta_recv_mgmt",
        "Rides on n80 Q1 (one board, our hostapd AP) as an extra phase with libpp.a@4/8. Precheck: hostapd must "
        "answer probe requests while not beaconing; if it does not, rig-gap (coordinator 2026-12-21, desk-3 "
        "questions). ps-a1's 2 s beacon pause was too short for the beacon-loss probe."),
    "ic_update_trc_params": (R, "Q2+pp", "ieee80211_update_channel (loop over associated nodes)",
        "P-SOFTAP-CHAN: needs a SoftAP channel change with a station associated; rides on n80 Q2's last step "
        "(libpp.a@4/8). Open question (desk 4): the writer of node+172; if it is the peer's HT40 state, rig-gap."),
    "pm_is_dream": (A, "Q3+pp", "esp_mesh_pm_tbtt_timeout_process",
        "meshg-gnorm entered its caller's ppCheckTxQIdle call but instrumented libpp.a@2/8 only; pm_is_dream is in "
        "libpp.a@6/8. Fix: a scenario-g phase (measured non-root child under mesh PS, TX idle at TBTT) on n80 Q3 "
        "with libpp.a@6/8."),
    # Needs a ruling (no route without frame injection)
    # Blocked
    "rcGet11BHighestRateIdx": (B, "PP-D1", "rcGetHighestRateIdx",
        "needs a non-zero byte +25 in ic_set_trc's config argument; no public setting that writes it is known "
        "(desk 4)."),
    "rcGet11GHighestRateIdx": (B, "PP-D1", "rcGetHighestRateIdx", "as rcGet11BHighestRateIdx"),
    "rcGet11NHighestRateIdx": (B, "PP-D1", "rcGetHighestRateIdx", "as rcGet11BHighestRateIdx"),
    "esf_buf_recycle_default_handler": (B, "AD-1", "esf_buf_recycle (default arm), ROM slot +308",
        "analysis debt: showing the default arm is never taken needs a typed census of the buffer's +26 type "
        "byte, i.e. a points-to lemma (coordinator 2026-12-21 heap-field ruling)."),
    "wDev_ftm_set_t1t4": (B, "AD-2", "lmacTxFrame (TX descriptor bit 29)",
        "analysis debt: proposed disabled-by-esp-idf (only attach-installed FTM sends are known to set bit 29), "
        "but the TX descriptor is heap, so the writer census needs a points-to lemma."),
    "rssi_margin": (B, "ROM-EQ", "ROM-bound; rom_override.ROM_ONLY",
        "group_c (coordinator 2026-12-21): runs from ROM in every image; ROM-equivalence debt."),
    "pm_enable_sleep_delay_timer": (B, "ROM-EQ", "ROM-bound; rom_override.ROM_ONLY (triage-02 hazard 2)",
        "coordinator 2026-12-21 (desk-3 questions): stays ROM-equivalence debt; no board route is possible."),
}

QUEUE = [
    {"id": "PP1", "priority": 1, "name": "libpp public-API and station sweep",
     "boards": "the measured board; our AP on the bench card (NetworkManager AP as in ps-a1, or hostapd)",
     "coverage": "C3_COVERAGE=libpp.a (full, as tw1/dl1); JTAG attached for ic_set_bssid and "
                 "pm_enable_send_wake_null_on_channel (jtag_breakpoints.py --attach, jtag_reach.py --plain). "
                 "Phase C also wants libnet80211 coverage (to see cnx_softap_csa's arm); if one image cannot "
                 "carry both, run C again with C3_COVERAGE_ARCHIVES=libnet80211.a;!ieee80211_sta_new_state;"
                 "libpp.a@6/8;libpp.a@8/8 (the apiz3 pattern).",
     "phases": {
        "I": "After esp_wifi_init, before esp_wifi_start: esp_wifi_statis_dump(0x1f), then once per bit (0x1, "
             "0x2, 0x4, 0x8, 0x10); esp_mesh_set_6m_rate(true), then (false); esp_wifi_config_11b_rate("
             "WIFI_IF_STA, true), (STA, false), (WIFI_IF_AP, true), (AP, false). Log output only. Expected: "
             "the six P-STATIS bodies, the five P-11B bodies, esp_mesh_set_6m_rate.",
        "J": "Start and join (station start and association). Expected: ic_set_bssid (JTAG).",
        "P": "Rejoin under esp_wifi_set_protocol(WIFI_IF_STA, 11B only) with 10 s of uplink; then 11B|11G with "
             "10 s of uplink; then 11B|11G|11N|LR and a join; then APSTA with the SoftAP protocol including LR. "
             "Expected: wDev_enable_low_rate, hal_mac_enable_low_rate (ieee80211_phy_init); rc11BRate2SchedIdx "
             "and rc11GRate2SchedIdx only if the rc+14 == 2 arm runs (else PP-D1).",
        "B": "Connected on the home channel: esp_wifi_set_band_mode(WIFI_BAND_MODE_2G_ONLY). Expected: "
             "is_off_channel from wifi_set_band_mode_process.",
        "C": "APSTA with the default PS (WIFI_PS_MIN_MODEM; tw1 had set PS none): SoftAP on channel 1, then the "
             "STA joins our AP on channel 6; at the STA CONNECTED event start a passive scan of channels 1 and 6. "
             "Expected: ic_get_next_bcnoffset and wDev_Get_Next_BcnOffset (cnx_softap_csa), is_off_channel and "
             "pm_enable_send_wake_null_on_channel (JTAG) from send_wake_null_timeout_process.",
        "K": "STA joined (default PS), no traffic, until just before the keep-alive time (A1 used 15 s); then a "
             "passive scan of channel 6 only with a long dwell (e.g. 1,500 ms, repeated) spanning the keep-alive "
             "timeout. Expected: pm_coex_customized_wifi_time_slice from scan_op_end.",
        "R": "Last: re-init from a hand-written wifi_init_config_t with the smallest static_rx_buf_num "
             "esp_wifi_init accepts (12-18 ruling); join; our AP sends a downlink UDP burst (rig_traffic.py) to "
             "an app whose RX path drains slowly. Expected: hal_mac_rx_set_base from wDev_AppendRxBlocks; "
             "wdev_dump_rx_linked_list only if the MAC stalls (otherwise rig-gap)."},
     "reaches": ["dbg_lmac_statis_dump", "dbg_lmac_rxtx_statis_dump", "dbg_lmac_hw_statis_dump",
                 "dbg_lmac_diag_statis_dump", "dbg_lmac_ps_statis_dump", "esf_buf_statis_dump", "ic_set_bar_rate",
                 "ppSetBarRate", "rcSetBarRate", "ic_trc_update_def_rate", "trc_update_def_rate",
                 "esp_mesh_set_6m_rate", "ic_set_bssid", "wDev_enable_low_rate", "hal_mac_enable_low_rate",
                 "rc11BRate2SchedIdx", "rc11GRate2SchedIdx", "is_off_channel",
                 "pm_enable_send_wake_null_on_channel", "ic_get_next_bcnoffset", "wDev_Get_Next_BcnOffset",
                 "pm_coex_customized_wifi_time_slice", "hal_mac_rx_set_base", "wdev_dump_rx_linked_list"],
     "notes": "Radio rules as the apiz rounds: C3 at 10 dBm read back, channels 1 and 6 only, our AP at its floor, "
              "per-round random SSID/passphrase deleted afterwards. Nothing crafted; phase R's traffic is ordinary "
              "frames from our AP. Phases I, B and K need no peer and can fold into any image's init or tail."},
    {"id": "PP2", "priority": 2, "name": "ROM override with JTAG on the default chain (P-ROMOV-JTAG)",
     "boards": "the measured board; our AP",
     "coverage": "a normal-sdkconfig image with C3_ROM_OVERRIDE_ONLY=ic_ebuf_recycle_tx,lmacRxDone; JTAG plain "
                 "breakpoints on both (coverage leaves them uninstrumented: startup-hang exclusion, naked shim)",
     "steps": ["1. The default chain: station start, join, a little traffic. Any management TX enters "
               "ic_ebuf_recycle_tx; any RX enters lmacRxDone."],
     "reaches": ["ic_ebuf_recycle_tx", "lmacRxDone"],
     "notes": "No light sleep and no opt-in Kconfig. P-MACSLEEP is dropped: its six callees are "
              "disabled-by-esp-idf (coordinator 2026-12-21; census in dispositions.json). Could fold into any "
              "override round on the default chain."},
    {"id": "PP3", "priority": 4, "name": "coex-station rerun with pm_coex_go_to_sleep's C linked",
     "boards": "the measured board (apps/coex-station: BLE advertising, Wi-Fi default PS) and our AP",
     "coverage": "C3_COVERAGE=libpp.a; check first that the image instruments pm_coex_go_to_sleep",
     "reaches": ["pm_coex_go_to_sleep"],
     "notes": "Repeats c3-snowball-07/libpp-coex-cov-wpa2-20261218T111025, where its callers became whole."},
    {"id": "PP4", "priority": 6, "name": "control-frame probe (P-CTRLFRAME)",
     "boards": "the measured board associated to our AP",
     "coverage": "libpp.a@1/8 (or full)",
     "reaches": ["wDev_IndicateCtrlFrame"],
     "notes": "Coordinator 2026-12-21: only reaches caused by our own devices count; control frames from other devices "
              "do not, and nothing about them is recorded. So first a count-only bench check of whether our AP card "
              "or our C3 peers transmit any control frame of subtypes 0-7, 14 or 15 (counted by transmitter = one of "
              "our own addresses only). If none do, wDev_IndicateCtrlFrame is rig-gap with no board round; if one "
              "does, a round where only that device's frames can cause the reach. Can fold into PP1 as a tail."},
    {"id": "Q1+pp", "priority": 5, "name": "ride-along on n80 Q1 (one board, our hostapd AP)",
     "coverage": "add libpp.a@4/8 to Q1's C3_COVERAGE_ARCHIVES",
     "reaches": ["pm_on_probe_resp_rx"],
     "notes": "Extra phase: modem sleep, then stop the AP's beacons long enough for the beacon-loss AP probe while "
              "hostapd still answers probe requests. Bench precheck: does our hostapd answer probes with beaconing "
              "stopped? If not, rig-gap (coordinator 2026-12-21). Q1 phase S could also carry P-KEEPALIVE-SCAN as "
              "an idle variant with libpp.a@6/8, if PP1-K has not run."},
    {"id": "Q2+pp", "priority": 3, "name": "ride-along on n80 Q2 (measured SoftAP with two of our C3 stations, LR)",
     "coverage": "add libpp.a@2/8, @4/8, @6/8, @8/8 to Q2's coverage; if the image will not fit, split the shards "
                 "over two runs (apiz3/apiz3b)",
     "reaches": ["rcLoRaRate2SchedIdx", "ic_update_trc_params"],
     "also": ["wDev_enable_low_rate", "hal_mac_enable_low_rate", "ic_get_next_bcnoffset", "wDev_Get_Next_BcnOffset"],
     "notes": "Q2 already sets protocol 11B|11G|11N|LR on the SoftAP and the peers (P-LR on the AP side; the LR "
              "phymode for rcLoRaRate2SchedIdx). Extra last step: with both stations associated, the measured "
              "board's STA joins our AP on channel 6, so the SoftAP switches from 1 with CSA "
              "(cnx_softap_csa: ic_get_next_bcnoffset, wDev_Get_Next_BcnOffset) and ieee80211_update_channel walks "
              "the associated nodes (ic_update_trc_params, P-SOFTAP-CHAN). apiz5 ran this scenario for "
              "libnet80211 only."},
    {"id": "Q3+pp", "priority": 3, "name": "ride-along on n80 Q3 (mesh rounds)",
     "coverage": "add libpp.a@6/8 (pm_is_dream) and libpp.a@8/8 (is_off_channel) on the measured board; JTAG for "
                 "pm_enable_send_wake_null_on_channel",
     "reaches": ["pm_is_dream"],
     "also": ["is_off_channel", "pm_enable_send_wake_null_on_channel"],
     "notes": "Extra phase: scenario g (measured non-root child under mesh PS, stock fixed root, device duty 10, "
              "non-blocking sends, TX idle at TBTT) for pm_is_dream. M4 (measured child) with libpp.a@8/8 reaches "
              "is_off_channel from send_wake_null_timeout_process, which apif-b entered on the child."},
]

PREREQS = [
    {"id": "PP-D1", "kind": "desk", "what": "Anchor-aware writer census of rc+14 (rcUpdateRate's rc+116 arm) and of "
     "byte +25 of ic_set_trc's config argument (rcGetHighestRateIdx's dispatch). Decides the three "
     "rc*Rate2SchedIdx and three rcGet*HighestRateIdx bodies: a public writer gives a PP1-P variant; none gives "
     "disabled-by-esp-idf or no-c3-caller. If the rc struct is heap, a points-to lemma is needed (analysis debt)."},
    {"id": "AD-1", "kind": "analysis-debt", "what": "Typed census of esf_buf +26 (points-to lemma); decides "
     "esf_buf_recycle_default_handler."},
    {"id": "AD-2", "kind": "analysis-debt", "what": "Writer census of TX descriptor eb+44 word 0 bit 29 "
     "(points-to lemma); decides wDev_ftm_set_t1t4 (proposed disabled-by-esp-idf)."},
    {"id": "ROM-EQ", "kind": "rom-equivalence", "what": "rssi_margin and pm_enable_sleep_delay_timer are "
     "rom_override.ROM_ONLY; they stay ROM-equivalence debt (coordinator 2026-12-21)."},
]

NOT_QUEUED = {
    "P-FTM-INIT / P-FTM-RESP": "Done: apiz3/apiz3b promoted wDev_record_ftm_data, wDev_record_ftm_data_local, "
                               "hal_mac_ftm_get_t3 and lmac_record_txtime; the API-path bodies and "
                               "wDev_ftm_record_t2t3 are disabled-by-esp-idf (2026-12-21 link ruling).",
    "P-MACSLEEP": "Dropped: the six callees are disabled-by-esp-idf (CONFIG_MAC_BB_PD, default n; no opt-in round, "
                  "coordinator 2026-12-21).",
    "pm_illegal_beacon_logger": "rig-gap (crafted beacons are not allowed; coordinator 2026-12-21).",
}

# Rounds that instrumented libpp (libnet80211 rounds count only where they carried libpp shards).
ALREADY_RUN = {
    "libpp": ["reach-20261219T0840 (R1-R5)", "jtag7", "tw1", "ps-a1", "ps-a2", "oc-jtag", "txop-d1", "txop-d2",
              "dl-dl1", "dl-dl2", "dl-dl1s", "sec-c1", "sec-c2", "pm-p1", "meshg-gnorm", "meshg-gover",
              "c3-snowball-07 libpp-coex-cov-wpa2, libpp-romov-cov-wpa2-softap"],
    "libnet80211 with libpp shards": ["apiz3 (libpp.a@1,7,8/8)", "apiz3b (libpp.a@4,5/8)"],
    "libnet80211 only (libpp not instrumented)": ["apih", "apii", "apii2", "apij", "apjt", "apjt2", "apik", "apil",
              "apim", "apin", "apio", "apip", "apiq", "apiq2", "apif-e", "apif-b", "apif-u", "apif-w", "apif-v",
              "apif-x", "apiy", "apiz1", "apiz1r", "apiz4a", "apiz4b", "apiz5", "apiz6"],
}


def blame_commits(path):
    out = subprocess.run(["git", "blame", "--line-porcelain", str(path)],
                         capture_output=True, text=True, check=True, cwd=ROOT).stdout
    found, sha = {}, None
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 3 and len(parts[0]) == 40 and all(c in "0123456789abcdef" for c in parts[0]):
            sha = parts[0][:8]
        elif line.startswith("\t  \"") and not line.startswith("\t   ") and line.rstrip().endswith(": {"):
            found.setdefault(line.strip()[:-3].strip('"'), sha)
    return found


def main():
    ledger = json.loads((ROOT / "ledger/esp32c3.json").read_text())["entries"]
    disp_path = EVID / "dispositions.json"
    disp = json.loads(disp_path.read_text())
    desk3 = json.loads((EVID / "desk-3.json").read_text())["entries"]
    terminal3 = {"no-c3-caller", "disabled-by-esp-idf", "rig-gap"}
    # Write this triage's terminal entries, and desk 3's (coordinator 2026-12-21: copy them, with source tags).
    for key, entry in NEW_DISPOSITIONS.items():
        disp["dispositions"][key] = entry
    for key, e in sorted(desk3.items()):
        if e.get("status") in terminal3 and key not in disp["dispositions"]:
            disp["dispositions"][key] = {"member": f"{e['member']} (libpp.a)", "now": e["status"],
                                         "reason_and_attempts": e["reason"],
                                         "source": "libpp/desk-3.json (pp-desk-3; copied by pp-triage 2026-12-21)"}
    disp_path.write_text(json.dumps(disp, indent=1, ensure_ascii=False) + "\n")
    cand = sorted(k for k, v in ledger.items() if v.get("archive") == "libpp.a" and v.get("coverage") != "whole")
    blame = blame_commits(disp_path)
    rows = {}
    held_count = 0
    for key in cand:
        if key in HELD:
            held_count += 1
            continue
        row = {"member": ledger[key]["member"]}
        d = disp["dispositions"].get(key)
        if key in NEW_DISPOSITIONS:
            row.update(status="disposed-new", disposition=NEW_DISPOSITIONS[key]["now"],
                       cite="dispositions.json (pp-triage 2026-12-21, coordinator rulings of 2026-12-21); "
                            "README 'Triage (2026-12-21)'")
        elif d is not None and d.get("source", "").startswith("libpp/desk-3.json"):
            row.update(status="disposed", disposition=d["now"],
                       cite="dispositions.json, source desk-3.json (pp-desk-3, merged 9d3e8609; rulings applied in "
                            "16c82e9e; copied 2026-12-21); README-desk-3.md")
        elif d is not None:
            sha = blame.get(key, "?")
            row.update(status="disposed", disposition=d["now"],
                       cite=f"dispositions.json, last written in {sha}: {DESK.get(sha, 'commit ' + sha)}")
        elif key in DECIDED:
            status, rnd, caller, why = DECIDED[key]
            row.update(status=status, route=rnd, expected_caller=caller)
            row["why" if status != "board-route" else "note"] = why
        else:
            row.update(status="untriaged")
        rows[key] = row
    counts = {"held": held_count} if held_count else {}
    for row in rows.values():
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    for q in QUEUE:
        for k in q["reaches"] + q.get("also", []):
            assert rows[k]["status"] in ("board-route", "already-run-not-entered"), (k, rows[k])
    assert "untriaged" not in counts, [k for k, r in rows.items() if r["status"] == "untriaged"]
    report = {
        "schema": "c3-snowball-triage/1",
        "archive": "libpp.a (cc2a0cf5...)",
        "date": "2026-12-21",
        "base": "origin/main at the commit that adds this file",
        "pending_refs": {},
        "candidates": len(rows) + held_count,
        "held": {"count": held_count, "note": "held (private); see coordinator; names not tracked"},
        "counts": dict(sorted(counts.items())),
        "rounds_already_run": ALREADY_RUN,
        "board_queue": sorted(QUEUE, key=lambda q: q["priority"]),
        "prerequisites": PREREQS,
        "not_queued": NOT_QUEUED,
        "bodies": rows,
    }
    (EVID / "triage-20261221.json").write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report["counts"]), "of", len(rows))


if __name__ == "__main__":
    main()
