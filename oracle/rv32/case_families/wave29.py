# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave29', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave29_callbacks as w29
    osi_tbl = arena + 0x3900
    base = [
        (arena + 0x840, pack("<I", osi_tbl)),
        (osi_tbl + 4, pack("<I", w29.addr("osi_cb_4"))),
        (osi_tbl + 28, pack("<I", w29.addr("osi_is_in_isr"))),
        (osi_tbl + 32, pack("<I", w29.addr("osi_spin_lock_create"))),
        (osi_tbl + 36, pack("<I", w29.addr("osi_spin_lock_delete"))),
        (osi_tbl + 72, pack("<I", w29.addr("osi_mutex_create"))),
        (osi_tbl + 76, pack("<I", w29.addr("osi_rmutex_create"))),
        (osi_tbl + 80, pack("<I", w29.addr("osi_mutex_delete"))),
        (osi_tbl + 84, pack("<I", w29.addr("osi_lock"))),
        (osi_tbl + 88, pack("<I", w29.addr("osi_unlock"))),
        (osi_tbl + 156, pack("<I", w29.addr("osi_task_delay"))),
        (osi_tbl + 160, pack("<I", w29.addr("osi_ms_to_ticks"))),
        (osi_tbl + 176, pack("<I", w29.addr("osi_free"))),
        (osi_tbl + 180, pack("<I", w29.addr("osi_event_post"))),
        (osi_tbl + 352, pack("<I", w29.addr("osi_calloc"))),
        (osi_tbl + 360, pack("<I", w29.addr("osi_malloc"))),
        (osi_tbl + 372, pack("<I", w29.addr("osi_zalloc"))),
    ]
    if name == "wifi_ant_update_empty_func":
        yield case((), base)
        return
    if name == "esp_wifi_sta_get_aid_local":
        out, vap, bss = arena + 0x1000, arena + 0x1200, arena + 0x1400
        for v, b, raw in ((0, 0, 0), (vap, 0, 0), (vap, bss, 0xc005), (vap, bss, 0xffff)):
            yield case((out,), [*base, (out, pack("<H", 0x55aa)), (ic + 16, pack("<I", v)),
                                (vap + 228, pack("<I", b)), (bss + 38, pack("<H", raw))])
        return
    if name == "esp_wifi_ftm_end_session_local":
        for rv in (0, 0x101, 0xffffffff):
            yield case((), [*base, (w29.RET_MAP["ftm_initiator_end_session_local"], pack("<I", rv))])
        return
    if name == "esp_wifi_ftm_get_report_local":
        buf = arena + 0x1000
        for p, n, rv in ((arena + 0x1200, 0, 0), (arena + 0x1400, 7, 0x102)):
            yield case((buf,), [*base, (buf, pack("<IB", p, n)),
                                (w29.RET_MAP["ftm_initiator_get_report_local"], pack("<I", rv))])
        return
    if name == "esp_wifi_ftm_resp_set_offset_local":
        buf = arena + 0x1000
        for off, rv in ((0, 0), (-123, 0), (32767, 0x102)):
            yield case((buf,), [*base, (buf, pack("<h", off)),
                                (w29.RET_MAP["ftm_responder_set_offset"], pack("<I", rv))])
        return
    if name == "esp_wifi_internal_reg_netstack_buf_cb_local":
        buf = arena + 0x1000
        for a, b in ((0, 0), (0x12345678, 0x9abcdef0)):
            yield case((buf,), [*base, (buf, pack("<II", a, b))])
        return
    if name == "esp_wifi_send_deauth_local":
        buf = arena + 0x1000
        for rsn in (0, 2, 200):
            yield case((buf,), [*base, (buf, bytes([rsn]))])
        return
    if name == "wifi_get_init_state":
        for st in (0, 1, 3):
            yield case((), [*base, (arena + 0x3400, pack("<I", st))])
        return
    if name == "wifi_is_stop_in_progress":
        for fl in (0, 1):
            yield case((), [*base, (arena + 0x3404, bytes([fl]))])
        return
    if name == "wifi_api_unlock":
        for is_wifi, lock in ((1, 0x1234), (0, 0), (0, 0x5678)):
            yield case((), [*base, (w29.RET_MAP["current_task_is_wifi_task"], pack("<I", is_wifi)),
                            (arena + 0x3408, pack("<I", lock))])
        return
    if name == "wifi_init_completed":
        for lret, st in ((1, 3), (0, 1), (0, 3)):
            yield case((), [*base, (w29.RET_MAP["wifi_api_lock"], pack("<I", lret)),
                            (arena + 0x3400, pack("<I", st))])
        return
    if name == "wifi_station_get_config":
        for rv in (0, 0x3001):
            yield case((arena + 0x1000,), [*base, (w29.RET_MAP["wifi_station_get_config_local"], pack("<I", rv))])
        return
    if name == "wifi_softap_cacl_mac":
        dst, src = arena + 0x1000, arena + 0x1020
        for d, s, mac in ((0, src, b"\x11\x22\x33\x44\x55\x00"), (dst, 0, b"\x11\x22\x33\x44\x55\x00"),
                          (dst, src, b"\xaa\xbb\xcc\xdd\xee\x05"), (dst, src, b"\x10\x20\x30\x40\x50\xff")):
            yield case((d, s), [*base, (src, mac)])
        return
    if name == "wifi_register_user_ie_manufacturer_recv_cb":
        for cb in (0, 0x42001234):
            yield case((cb,), base)
        return
    if name == "wifi_unregister_user_ie_manufacturer_recv_cb":
        yield case((), [*base, (ic + 0x9c, pack("<I", 0xdeadbeef))])
        return
    if name == "wifi_osi_ready":
        for p in (0, osi_tbl):
            yield case((), [(arena + 0x840, pack("<I", p))])
        return
    if name == "net80211_funcs_deinit":
        for p in (0, arena + 0x1200):
            yield case((), [*base, (arena + 0x848, pack("<I", p))])
        return
    if name == "esp_wifi_restart":
        for zret, iret in ((0, 0), (arena + 0x1200, 0), (arena + 0x1200, 0x3001)):
            yield case((), [*base, (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                            (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name == "esp_wifi_clear_fast_connect":
        for init in (0, 1):
            yield case((), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init))])
        return
    if name == "esp_wifi_get_ps":
        out = arena + 0x1000
        for init, ptr, ps in ((0, out, 2), (1, 0, 2), (1, out, 0), (1, out, 2)):
            yield case((ptr,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (w29.RET_MAP["pm_get_sleep_type"], pack("<I", ps))])
        return
    if name in ("esp_wifi_get_promiscuous_filter", "esp_wifi_get_promiscuous_ctrl_filter"):
        out = arena + 0x1000
        for init, ptr in ((0, out), (1, 0), (1, out)):
            yield case((ptr,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init))])
        return
    if name in ("esp_wifi_set_promiscuous_rx_cb", "esp_wifi_beacon_offset_configure",
                "esp_wifi_beacon_offset_set_rx_beacon_standard", "esp_wifi_register_80211_tx_cb",
                "esp_wifi_statis_dump"):
        for init, arg in ((0, 0x1234), (1, 0), (1, 0x5678)):
            yield case((arg,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init))])
        return
    if name == "esp_wifi_set_tx_done_cb":
        for init, rv in ((0, 0), (1, 0), (1, 0x102)):
            yield case((0x42001000,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                       (w29.RET_MAP["ic_register_pp_tx_done_cb"], pack("<I", rv))])
        return
    if name == "esp_wifi_get_promiscuous":
        out = arena + 0x1000
        for init, ptr, val in ((0, out, 1), (1, 0, 1), (1, out, 0), (1, out, 1), (1, out, 2)):
            yield case((ptr,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (ic + 491, bytes([val]))])
        return
    if name == "esp_wifi_internal_set_sta_ip":
        for init, st in ((0, 2), (1, 0), (1, 1), (1, 2), (1, 3)):
            yield case((), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                            (ic + 489, bytes([st]))])
        return
    if name == "esp_wifi_get_auto_connect":
        out = arena + 0x1000
        for init, ptr, val in ((0, out, 1), (1, 0, 1), (1, out, 0), (1, out, 5)):
            yield case((ptr,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (nvs + 145, bytes([val]))])
        return
    if name == "esp_wifi_get_event_mask":
        out = arena + 0x1000
        for init, ptr, mask in ((0, out, 0x55), (1, 0, 0x55), (1, out, 0x12345678)):
            yield case((ptr,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (arena + 0x340c, pack("<I", mask))])
        return
    if name == "esp_wifi_set_csi_rx_cb":
        for init, a, b in ((0, 0x1111, 0x2222), (1, 0x3333, 0x4444)):
            yield case((a, b), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init))])
        return
    if name == "esp_wifi_set_sta_rx_probe_req":
        for cb in (0, 0x42008888):
            yield case((cb,), base)
        return
    if name == "esp_wifi_internal_set_mac_sleep":
        for cb4, en in ((0, 0), (0, 1), (1, 0), (1, 1)):
            yield case((en,), [*base, (w29.RET_MAP["osi_cb_4"], pack("<I", cb4))])
        return
    if name == "esp_wifi_internal_set_log_level":
        for lvl in (0, 3, 7, 8, 0xffffffff):
            yield case((lvl,), base)
        return
    if name in ("esp_wifi_internal_is_tsf_active", "esp_wifi_internal_update_light_sleep_wake_ahead_time",
                "esp_wifi_internal_update_modem_sleep_default_params",
                "esp_wifi_internal_update_light_sleep_default_params",
                "esp_wifi_set_sleep_min_active_time", "esp_wifi_set_keep_alive_time",
                "esp_wifi_beacon_monitor_configure", "esp_wifi_set_sleep_wait_broadcast_data_time"):
        cb_map = {
            "esp_wifi_internal_is_tsf_active": ("ic_is_sta_tsf_active", ()),
            "esp_wifi_internal_update_light_sleep_wake_ahead_time": ("ic_update_light_sleep_wake_ahead_time", (1234,)),
            "esp_wifi_internal_update_modem_sleep_default_params": ("ic_update_modem_sleep_default_params", (1, 2, 3)),
            "esp_wifi_internal_update_light_sleep_default_params": ("ic_update_light_sleep_default_params", (10, 20)),
            "esp_wifi_set_sleep_min_active_time": ("ic_set_sleep_min_active_time", (50,)),
            "esp_wifi_set_keep_alive_time": ("ic_set_keep_alive_time", (30,)),
            "esp_wifi_beacon_monitor_configure": ("ic_beacon_monitor_configure", (arena + 0x1000,)),
            "esp_wifi_set_sleep_wait_broadcast_data_time": ("ic_set_sleep_wait_broadcast_data_time", (15,)),
        }
        cb_name, cargs = cb_map[name]
        for rv in (0, 0x102):
            yield case(cargs, [*base, (w29.RET_MAP[cb_name], pack("<I", rv))])
        return
    if name in ("esp_wifi_internal_reg_netstack_buf_cb", "esp_wifi_internal_get_config_channel",
                "esp_wifi_internal_band_get_config_channel", "esp_wifi_internal_issue_disconnect",
                "esp_wifi_internal_get_negotiated_channel", "esp_wifi_internal_get_negotiated_bandwidth",
                "esp_wifi_sta_get_aid", "esp_wifi_sta_get_negotiated_phymode"):
        arg_map = {
            "esp_wifi_internal_reg_netstack_buf_cb": (0x1111, 0x2222),
            "esp_wifi_internal_get_config_channel": (1, arena + 0x1000, arena + 0x1004),
            "esp_wifi_internal_band_get_config_channel": (2, 1, arena + 0x1000, arena + 0x1004),
            "esp_wifi_internal_issue_disconnect": (7,),
            "esp_wifi_internal_get_negotiated_channel": (1, 2, arena + 0x1000, arena + 0x1004),
            "esp_wifi_internal_get_negotiated_bandwidth": (1, 2, arena + 0x1000),
            "esp_wifi_sta_get_aid": (arena + 0x1000,),
            "esp_wifi_sta_get_negotiated_phymode": (arena + 0x1000,),
        }
        for rv in (0, 0x3001):
            yield case(arg_map[name], [*base, (w29.RET_MAP["esp_wifi_ipc_internal"], pack("<I", rv))])
        return
    if name == "esp_wifi_improve_contention_ability":
        for en in (0, 1):
            yield case((en,), base)
        return
    if name == "esp_wifi_ap_get_sta_aid":
        mac, aid = arena + 0x1000, arena + 0x1010
        for m, a, rv in ((0, aid, 0), (mac, 0, 0), (mac, aid, 0), (mac, aid, 0x3001)):
            yield case((m, a), [*base, (w29.RET_MAP["esp_wifi_ipc_internal"], pack("<I", rv))])
        return
    if name == "esp_phy_apply_phy_init_data":
        ch = arena + 0x1000
        for ch_val in (1, 6, 13, 0xff):
            yield case((arena + 0x1200,), [*base, (ch, bytes([ch_val])),
                                           (w29.RET_MAP["chm_get_current_channel"], pack("<I", ch))])
        return
    if name == "esp_mesh_get_ap_assoc_expire":
        for v in (0, 60):
            yield case((), [*base, (arena + 0x341c, pack("<I", v))])
        return
    if name == "esp_mesh_scan_get_ap_ie_len":
        for topo, rv in ((0, 0), (1, 0x102)):
            yield case((arena + 0x1000,), [*base, (arena + 0x3be0, pack("<I", topo)),
                                           (w29.RET_MAP["esp_wifi_scan_get_cur_ap_info"], pack("<I", rv))])
        return
    if name == "esp_mesh_scan_get_ap_record":
        for topo, rv in ((0, 0), (1, 0x102)):
            yield case((arena + 0x1000, arena + 0x1200), [*base, (arena + 0x3be0, pack("<I", topo)),
                                                          (w29.RET_MAP["esp_wifi_scan_get_cur_ap_record"], pack("<I", rv))])
        return
    if name == "esp_mesh_is_root_conflicts_allowed":
        for v in (0, 1):
            yield case((), [*base, (arena + 0x3420, bytes([v]))])
        return
    if name == "esp_mesh_clear_parent_candidate":
        for zret in (0, arena + 0x1200):
            yield case((), [*base, (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_mesh_get_storage":
        for v in (0, 1, 2):
            yield case((), [*base, (ic + 533, bytes([v]))])
        return
    if name == "esp_wifi_set_non_mesh_connections":
        vap, bss = arena + 0x1200, arena + 0x1400
        for v, b, en in ((0, 0, 1), (vap, 0, 1), (vap, bss, 0), (vap, bss, 1)):
            yield case((en,), [*base, (ic + 20, pack("<I", v)), (vap + 236, pack("<I", b))])
        return
    if name == "esp_wifi_eb_tx_status_success_internal":
        eb, sub = arena + 0x1000, arena + 0x1200
        for init, p, st in ((0, eb, 1), (1, 0, 1), (1, eb, 0), (1, eb, 1), (1, eb, 2)):
            yield case((p,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                              (eb + 44, pack("<I", sub)), (sub + 19, bytes([st]))])
        return
    if name == "esp_wifi_internal_get_mac_clock_time":
        for t in (0, 0x12345678, 0xdeadbeef):
            yield case((), [*base, (arena + 0x890, pack("<I", t))])
        return
    if name == "wifi_assert":
        for cond in (1, 42):
            yield case((cond, arena + 0x1000, arena + 0x1020, 99), base)
        return
    # Wave 29b (53 functions)
    if name == "wifi_api_lock":
        for osi, cur_lock, created, is_wifi in (
            (0, 0, 0, 0), (osi_tbl, 0, 0, 0), (osi_tbl, 0, 0x1111, 0),
            (osi_tbl, 0x2222, 0, 1), (osi_tbl, 0x2222, 0, 0),
        ):
            yield case((), [*base, (arena + 0x840, pack("<I", osi)),
                            (arena + 0x3408, pack("<I", cur_lock)),
                            (w29.RET_MAP["osi_rmutex_create"], pack("<I", created)),
                            (w29.RET_MAP["current_task_is_wifi_task"], pack("<I", is_wifi))])
        return
    if name == "esp_wifi_get_mode":
        out = arena + 0x1000
        for init, ptr, mode in ((0, out, 1), (1, 0, 1), (1, out, 0), (1, out, 3)):
            yield case((ptr,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (nvs, bytes([mode]))])
        return
    if name == "wifi_station_ap_check":
        nv = arena + 0x1200
        for lim, v0, v1 in ((0, 0, 0), (1, 0, 0), (2, 0, 0), (2, 1, 0), (4, 0, 0xffffffff), (4, 0, 5)):
            yield case((lim,), [*base, (w29.RET_MAP["wifi_nvs_get"], pack("<I", nv)),
                                (nv + 160, pack("<I", v0)), (nv + 160 + 280, pack("<I", v1))])
        return
    if name == "esp_wifi_sta_get_rssi":
        out, vap, bss = arena + 0x1000, arena + 0x1200, arena + 0x1400
        for ptr, v, b, rssi in ((0, vap, bss, -40), (out, 0, bss, -40), (out, vap, 0, -40), (out, vap, bss, -65)):
            yield case((ptr,), [*base, (ic + 16, pack("<I", v)), (vap + 228, pack("<I", b)),
                                (bss + 166, pack("<b", rssi))])
        return
    if name == "wifi_get_user_ie":
        for typ in (0, 1, 2, 3, 4, 5, 0xffffffff):
            yield case((typ,), [*base, (ic + 136, pack("<IIIII", 0x101, 0x202, 0x303, 0x404, 0x505))])
        return
    if name == "wifi_check_chan_param":
        for reg_ok, sec, snd in (
            (0, 0, 0), (1, 3, 3), (1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 1, 2), (1, 2, 1), (1, 2, 2), (1, 2, 3),
        ):
            yield case((6, sec), [*base, (w29.RET_MAP["ieee80211_regdomain_check_channel"], pack("<I", reg_ok)),
                                  (w29.RET_MAP["chm_get_snd_chan_mode"], pack("<I", snd))])
        return
    if name == "wifi_deinit_in_caller_task":
        for mux, mlock in ((0, 0), (0x1111, 0), (0, 0x2222), (0x3333, 0x4444)):
            yield case((), [*base, (arena + 0x3424, pack("<I", mux)), (arena + 0x3678, pack("<I", mlock))])
        return
    if name in ("esp_wifi_internal_osi_funcs_md5_check", "esp_wifi_internal_crypto_funcs_md5_check",
                "esp_wifi_internal_wifi_type_md5_check", "esp_wifi_internal_esp_wifi_md5_check",
                "esp_wifi_internal_esp_wifi_he_md5_check", "esp_wifi_internal_wifi_he_type_md5_check"):
        slot_map = {
            "esp_wifi_internal_osi_funcs_md5_check": arena + 0x3464,
            "esp_wifi_internal_crypto_funcs_md5_check": arena + 0x3468,
            "esp_wifi_internal_wifi_type_md5_check": arena + 0x346c,
            "esp_wifi_internal_esp_wifi_md5_check": arena + 0x3470,
            "esp_wifi_internal_esp_wifi_he_md5_check": arena + 0x3474,
            "esp_wifi_internal_wifi_he_type_md5_check": arena + 0x3478,
        }
        exp_s, ok_s, bad_s = arena + 0x1100, arena + 0x1120, arena + 0x1140
        for arg in (0, ok_s, bad_s):
            yield case((arg,), [*base, (slot_map[name], pack("<I", exp_s)),
                                (exp_s, b"25e898e\x00"), (ok_s, b"25e898e\x00"), (bad_s, b"25e898x\x00")])
        return
    if name in ("esp_wifi_set_mode", "esp_wifi_connectionless_module_set_wake_interval",
                "esp_wifi_set_country", "esp_wifi_softap_set_obss_overlap",
                "esp_wifi_set_auto_connect", "esp_wifi_set_event_mask",
                "esp_wifi_coex_pwr_configure", "esp_wifi_update_listen_interval"):
        for init, zret, iret in ((0, arena + 0x1200, 0), (1, 0, 0), (1, arena + 0x1200, 0), (1, arena + 0x1200, 0x102)):
            yield case((1,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                              (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                              (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name in ("esp_wifi_start", "esp_wifi_restore", "esp_wifi_update_tsf_tick_interval"):
        for init, zret, iret in ((0, arena + 0x1200, 0), (1, 0, 0), (1, arena + 0x1200, 0), (1, arena + 0x1200, 0x102)):
            yield case((), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                            (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                            (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name in ("esp_wifi_connect_internal", "esp_wifi_disconnect_internal", "esp_wifi_scan_stop",
                "esp_wifi_clear_ap_list", "esp_wifi_beacon_offset_sample_beacon", "esp_mesh_sta_disassoc"):
        for init, st, zret, iret in (
            (0, 2, arena + 0x1200, 0), (1, 1, arena + 0x1200, 0),
            (1, 2, 0, 0), (1, 2, arena + 0x1200, 0), (1, 2, arena + 0x1200, 0x102),
        ):
            yield case((), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                            (ic + 489, bytes([st])),
                            (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                            (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name == "esp_wifi_set_ps":
        for init, ps, zret in ((0, 1, arena + 0x1200), (1, 3, arena + 0x1200), (1, 1, 0), (1, 2, arena + 0x1200)):
            yield case((ps,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                               (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_get_mac":
        buf = arena + 0x1000
        for init, ifx, ptr in ((0, 0, buf), (1, 3, buf), (1, 0, 0), (1, 1, buf), (1, 2, buf)):
            yield case((ifx, ptr), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init))])
        return
    if name in ("esp_wifi_set_promiscuous_filter", "esp_wifi_set_promiscuous_ctrl_filter"):
        buf = arena + 0x1000
        for init, ptr, zret in ((0, buf, arena + 0x1200), (1, 0, arena + 0x1200), (1, buf, 0), (1, buf, arena + 0x1200)):
            yield case((ptr,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_set_storage":
        for init, st in ((0, 0), (1, 2), (1, 0), (1, 1)):
            yield case((st,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                               (arena + 0x844, pack("<I", 0x9999))])
        return
    if name in ("wifi_event_post", "wifi_mesh_event_post"):
        for rv in (0, -1, 0x101):
            yield case((5, arena + 0x1000, 16), [*base, (arena + 0x3428, pack("<I", 0x42001111)),
                                                 (arena + 0x3460, pack("<I", 0x42002222)),
                                                 (w29.RET_MAP["osi_event_post"], pack("<i", rv))])
        return
    if name == "esp_wifi_get_max_tx_power":
        out = arena + 0x1000
        for init, st, ptr, tpw in ((0, 2, out, 78), (1, 1, out, 78), (1, 2, 0, 78), (1, 2, out, 80)):
            yield case((ptr,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (ic + 489, bytes([st])),
                                (w29.RET_MAP["phy_get_most_tpw"], pack("<I", tpw))])
        return
    if name in ("esp_wifi_ftm_end_session", "esp_wifi_internal_on_coex_start", "esp_wifi_internal_on_coex_schm_phase"):
        for init, st, rv in ((0, 2, 0), (1, 1, 0), (1, 2, 0), (1, 2, 0x102)):
            yield case((), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                            (ic + 489, bytes([st])),
                            (w29.RET_MAP["esp_wifi_ipc_internal"], pack("<I", rv))])
        return
    if name == "esp_wifi_ftm_get_report":
        buf = arena + 0x1000
        for init, st, ptr, rv in ((0, 2, buf, 0), (1, 1, buf, 0), (1, 2, 0, 0), (1, 2, buf, 0), (1, 2, buf, 0x102)):
            yield case((ptr, 5), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                  (ic + 489, bytes([st])),
                                  (w29.RET_MAP["esp_wifi_ipc_internal"], pack("<I", rv))])
        return
    if name == "esp_wifi_ftm_resp_set_offset":
        for init, st, off, rv in ((0, 2, 10, 0), (1, 1, 10, 0), (1, 2, -55, 0), (1, 2, 1234, 0x102)):
            yield case((off & 0xffff,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                         (ic + 489, bytes([st])),
                                         (w29.RET_MAP["esp_wifi_ipc_internal"], pack("<I", rv))])
        return
    if name == "esp_wifi_internal_get_log":
        lvl_p, mod_p = arena + 0x1000, arena + 0x1020
        for init, lvl in ((0, 3), (1, 5)):
            yield case((lvl_p, mod_p), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                        (arena + 0x3418, pack("<I", lvl)),
                                        (arena + 0x3440, bytes(range(1, 25)))])
        return
    if name == "esp_wifi_set_inactive_time":
        for init, st, sec, rv in ((0, 2, 6, 0), (1, 1, 6, 0), (1, 2, 300, 0), (1, 2, 10, 0x102)):
            yield case((0, sec), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                  (ic + 489, bytes([st])),
                                  (w29.RET_MAP["esp_wifi_ipc_internal"], pack("<I", rv))])
        return
    if name == "esp_wifi_get_inactive_time":
        out = arena + 0x1000
        for init, ptr, rv in ((0, out, 0), (1, 0, 0), (1, out, 0), (1, out, 0x102)):
            yield case((1, ptr), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                  (w29.RET_MAP["esp_wifi_ipc_internal"], pack("<I", rv))])
        return
    if name == "esp_wifi_mesh_reg_rxcb":
        for cb in (0, 0x42009999):
            yield case((cb,), [*base, (arena + 0x844, pack("<I", 0x7777))])
        return
    if name == "esp_wifi_get_beacon_interval":
        out, nv = arena + 0x1000, arena + 0x1200
        for init, st, ptr, nvp, bi in (
            (0, 2, out, nv, 100), (1, 1, out, nv, 100), (1, 2, 0, nv, 100),
            (1, 2, out, 0, 100), (1, 2, out, nv, 200),
            (1, 2, out, nv, 0x1234),
        ):
            yield case((ptr,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (ic + 489, bytes([st])), (w29.RET_MAP["wifi_nvs_get"], pack("<I", nvp)),
                                (nv + 1016, pack("<H", bi))])
        return
    if name in ("esp_mesh_is_roots_found", "esp_mesh_get_running_active_duty_cycle"):
        for zret, out_b in ((0, 0), (arena + 0x1200, 0), (arena + 0x1200, 42)):
            yield case((), [*base, (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                            (w29.RET_MAP["ieee80211_ioctl"], pack("<I", out_b))])
        return
    if name == "esp_mesh_ps_get_ext_duty":
        out = arena + 0x1000
        for ptr, zret, iret in ((0, arena + 0x1200, 0), (out, 0, 0), (out, arena + 0x1200, 0), (out, arena + 0x1200, 0x102)):
            yield case((ptr,), [*base, (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                                (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name == "esp_wifi_get_band":
        out = arena + 0x1000
        for init, ptr, band in ((0, out, 1), (1, 0, 1), (1, out, 1), (1, out, 2)):
            yield case((ptr,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (w29.RET_MAP["chm_get_current_band"], pack("<I", band))])
        return
    if name == "esp_wifi_get_band_mode":
        out = arena + 0x1000
        for init, ptr, bm in ((0, out, 1), (1, 0, 1), (1, out, 3)):
            yield case((ptr,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (nvs + 1480, pack("<I", bm))])
        return
    # Wave 29c1 (41 functions)
    if name == "esp_wifi_get_config_channel_local":
        arg, p1, p2 = arena + 0x1000, arena + 0x1040, arena + 0x1044
        for ifx, c1, c2, mode in (
            (3, p1, p2, 1), (0, 0, p2, 1), (0, p1, 0, 1),
            (0, p1, p2, 2), (0, p1, p2, 1), (0, p1, p2, 3),
            (1, p1, p2, 1), (1, p1, p2, 2), (1, p1, p2, 3),
            (2, p1, p2, 3),
        ):
            yield case((arg,), [*base, (arg, pack("<IIIII", ifx, 0, 0, c1, c2)),
                                (nvs, bytes([mode])), (nvs + 144, b"\x06"),
                                (nvs + 1011, b"\x0b"), (nvs + 1020, b"\x02")])
        return
    if name == "esp_wifi_get_inactive_time_local":
        arg, out = arena + 0x1000, arena + 0x1040
        for init, st, ifx, mode in (
            (0, 2, 0, 1), (1, 1, 0, 1), (1, 2, 3, 1),
            (1, 2, 0, 2), (1, 2, 0, 1), (1, 2, 0, 3),
            (1, 2, 1, 1), (1, 2, 1, 2), (1, 2, 1, 3), (1, 2, 2, 3),
        ):
            yield case((arg,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (ic + 489, bytes([st])), (arg, pack("<II", ifx, out)),
                                (nvs, bytes([mode])), (nvs + 1190, pack("<H", 120)),
                                (nvs + 1346, pack("<H", 300))])
        return
    if name == "wifi_softap_get_station_num":
        out, vap = arena + 0x1000, arena + 0x1400
        for mode, ptr, v, max_c, s1, s11 in (
            (1, out, vap, 4, 1, 0), (4, out, vap, 4, 1, 0), (2, 0, vap, 4, 1, 0), (2, out, 0, 4, 1, 0),
            (2, out, vap, 0, 0, 0), (2, out, vap, 1, 0x1111, 0),
            (3, out, vap, 12, 0x1111, 0x2222),
        ):
            yield case((ptr,), [*base, (nvs, bytes([mode])), (nvs + 1014, bytes([max_c])),
                                (ic + 20, pack("<I", v)), (out, pack("<H", 0)),
                                (vap, b"\x00" * 600),
                                (vap + (57 * 4) + 12, pack("<I", s1)),
                                (vap + (140 * 4), pack("<I", s11))])
        yield case((out,), [*base, (nvs, b"\x02"), (nvs + 1014, b"\x02"),
                            (ic + 20, pack("<I", vap)), (out, pack("<H", 0)),
                            (vap, b"\x00" * 600),
                            (vap + (57 * 4) + 16, pack("<I", 0x2222))])
        return
    if name == "wifi_osi_funcs_register":
        tbl = arena + 0x1200
        for cur, arg, ver, magic in (
            (osi_tbl, tbl, 9, 0xdeadbeaf), (0, 0, 9, 0xdeadbeaf),
            (0, tbl, 8, 0xdeadbeaf), (0, tbl, 9, 0x12345678), (0, tbl, 9, 0xdeadbeaf),
        ):
            yield case((arg,), [(arena + 0x840, pack("<I", cur)),
                                (tbl, pack("<I", ver)), (tbl + 476, pack("<I", magic))])
        return
    if name == "net80211_softap_funcs_init":
        yield case((), [*base, (arena + 0x848, pack("<I", arena + 0x1200))])
        return
    if name in ("esp_wifi_deauth_sta", "esp_wifi_tbtt_quick_wake_configure",
                "esp_mesh_set_ie_crypto_funcs_internal", "esp_wifi_set_dynamic_cs"):
        for init, st, zret, iret in (
            (0, 2, arena + 0x1200, 0), (1, 1, arena + 0x1200, 0),
            (1, 2, 0, 0), (1, 2, arena + 0x1200, 0), (1, 2, arena + 0x1200, 0x102),
        ):
            yield case((5,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                              (ic + 489, bytes([st])),
                              (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                              (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name in ("esp_wifi_get_scan_parameters", "esp_wifi_ap_get_sta_list", "esp_wifi_get_country",
                "esp_wifi_sta_get_ap_info", "esp_mesh_set_router_bssid", "esp_mesh_get_router_bssid",
                "esp_mesh_set_parent_monitor_config", "esp_mesh_get_parent_monitor_config"):
        buf = arena + 0x1000
        for init, ptr, zret, iret in (
            (0, buf, arena + 0x1200, 0), (1, 0, arena + 0x1200, 0),
            (1, buf, 0, 0), (1, buf, arena + 0x1200, 0), (1, buf, arena + 0x1200, 0x102),
        ):
            yield case((ptr,), [*base, (buf, b"\xaa\xbb\xcc\xdd"),
                                (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                                (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name == "esp_wifi_scan_get_ap_num":
        out = arena + 0x1000
        for init, st, ptr, cnt in ((0, 2, out, 5), (1, 1, out, 5), (1, 2, 0, 5), (1, 2, out, 12)):
            yield case((ptr,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (ic + 489, bytes([st])),
                                (w29.RET_MAP["scan_get_apnum"], pack("<I", cnt))])
        return
    if name == "esp_wifi_get_config":
        nf, buf = arena + 0x1200, arena + 0x1000
        for init, ifx, ptr, cb in (
            (0, 0, buf, 0), (1, 3, buf, 0), (1, 0, 0, 0),
            (1, 0, buf, 0), (1, 1, buf, 0), (1, 2, buf, w29.addr("n80211_cb_212")),
        ):
            yield case((ifx, ptr), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                    (arena + 0x848, pack("<I", nf)), (nf + 212, pack("<I", cb)),
                                    (w29.RET_MAP["wifi_station_get_config_local"], pack("<I", 0)),
                                    (w29.RET_MAP["n80211_cb_212"], pack("<I", 0x102))])
        return
    if name == "esp_wifi_get_channel":
        p1, p2 = arena + 0x1000, arena + 0x1004
        for init, a, b, zret, iret in (
            (0, p1, p2, arena + 0x1200, 0), (1, 0, p2, arena + 0x1200, 0),
            (1, p1, 0, arena + 0x1200, 0), (1, p1, p2, 0, 0), (1, p1, p2, arena + 0x1200, 0),
        ):
            yield case((a, b), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                                (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name == "esp_wifi_get_country_code":
        out = arena + 0x1000
        for init, ptr, zret, iret in (
            (0, out, arena + 0x1200, 0), (1, 0, arena + 0x1200, 0),
            (1, out, 0, 0), (1, out, arena + 0x1200, 0), (1, out, arena + 0x1200, 0x102),
        ):
            yield case((ptr,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                                (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name in ("esp_wifi_set_promiscuous", "esp_mesh_allow_root_conflicts"):
        for init, en, zret in (
            (0, 1, arena + 0x1200), (1, 0, 0), (1, 0, arena + 0x1200),
            (1, 1, 0), (1, 1, arena + 0x1200),
        ):
            yield case((en,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                               (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_internal_reg_rxcb":
        for init, ifx, zret, iret in (
            (0, 0, arena + 0x1200, 0), (1, 3, arena + 0x1200, 0),
            (1, 2, 0, 0), (1, 2, arena + 0x1200, 0),
        ):
            yield case((ifx, 0x42001234), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                           (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                                           (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name == "esp_wifi_set_vendor_ie":
        for init, zret, iret in ((0, arena + 0x1200, 0), (1, 0, 0), (1, arena + 0x1200, 0)):
            yield case((1, 2, 3, arena + 0x1000), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                                   (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                                                   (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name in ("esp_wifi_set_vendor_ie_cb", "esp_wifi_set_vendor_ie_with_ret_cb", "esp_mesh_switch_channel_internal"):
        for init, zret, iret in ((0, arena + 0x1200, 0), (1, 0, 0), (1, arena + 0x1200, 0)):
            yield case((0x11, 0x22), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                      (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                                      (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name == "esp_wifi_internal_set_log_mod":
        for init, zret, iret in ((0, arena + 0x1200, 0), (1, 0, 0), (1, arena + 0x1200, 0)):
            yield case((1, 2, 3), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                   (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                                   (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name in ("esp_wifi_internal_ioctl", "esp_wifi_internal_configure_wake_window"):
        buf = arena + 0x1000
        for init, ptr, zret, iret in (
            (0, buf, arena + 0x1200, 0), (1, 0, arena + 0x1200, 0),
            (1, buf, 0, 0), (1, buf, arena + 0x1200, 0),
        ):
            yield case((7, ptr), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                  (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                                  (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name == "esp_wifi_internal_offchan_cancel":
        for init, zret, iret in ((0, arena + 0x1200, 0), (1, 0, 0), (1, arena + 0x1200, 0)):
            yield case((4,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                              (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                              (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name in ("esp_wifi_force_wakeup_acquire", "esp_wifi_force_wakeup_release"):
        for init, st, zret in ((0, 2, arena + 0x1200), (1, 1, arena + 0x1200), (1, 2, 0), (1, 2, arena + 0x1200)):
            yield case((), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                            (ic + 489, bytes([st])), (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_internal_set_spp_amsdu":
        for init, st, ifx, cap, req in (
            (0, 0, 0, 1, 1), (1, 2, 0, 1, 1), (1, 1, 3, 1, 1),
            (1, 1, 2, 1, 1), (1, 1, 0, 1, 0), (1, 1, 1, 1, 1),
        ):
            yield case((ifx, cap, req), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                         (ic + 489, bytes([st]))])
        return
    if name == "esp_wifi_disable_pmf_config":
        for init, ifx, zret, iret in (
            (0, 0, arena + 0x1200, 0), (1, 3, arena + 0x1200, 0),
            (1, 2, 0, 0), (1, 2, arena + 0x1200, 0),
        ):
            yield case((ifx,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                                (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name in ("esp_mesh_get_parent_candidate", "esp_mesh_set_rssi_threshold_internal",
                "esp_mesh_get_rssi_threshold_internal"):
        buf = arena + 0x1000
        for init, st, ptr, zret in (
            (0, 2, buf, arena + 0x1200), (1, 1, buf, arena + 0x1200),
            (1, 2, 0, arena + 0x1200), (1, 2, buf, 0), (1, 2, buf, arena + 0x1200),
        ):
            yield case((ptr,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (ic + 489, bytes([st])), (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_mesh_set_network_duty_internal":
        buf = arena + 0x1000
        for init, ptr, zret, iret in (
            (0, buf, arena + 0x1200, 0), (1, 0, arena + 0x1200, 0),
            (1, buf, 0, 0), (1, buf, arena + 0x1200, 0),
        ):
            yield case((ptr, 10), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                   (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                                   (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name == "esp_mesh_ps_duty_signaling":
        for tok, zret, iret in ((0, 0, 0), (5, arena + 0x1200, 0), (10, arena + 0x1200, 0x102)):
            yield case((3,), [*base, (arena + 0x347c, pack("<I", tok)),
                              (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                              (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    # Wave 29c2 (41 functions)
    if name == "esp_wifi_band_get_config_channel_local":
        arg, p1, p2 = arena + 0x1000, arena + 0x1040, arena + 0x1044
        for ifx, band, c1, c2, mode in (
            (3, 1, p1, p2, 1), (0, 1, 0, p2, 1), (0, 1, p1, 0, 1),
            (0, 1, p1, p2, 2), (0, 1, p1, p2, 1), (0, 1, p1, p2, 3),
            (1, 1, p1, p2, 1), (1, 1, p1, p2, 2), (1, 1, p1, p2, 3),
            (1, 2, p1, p2, 2), (2, 1, p1, p2, 3),
        ):
            yield case((arg,), [*base, (arg, pack("<IIII", ifx, band, c1, c2)),
                                (nvs, bytes([mode])), (nvs + 144, b"\x06"),
                                (nvs + 1011, b"\x0b"), (nvs + 1020, b"\x02"),
                                (nvs + 1335, b"\x01"), (nvs + 1336, b"\x24")])
        return
    if name == "esp_wifi_get_negotiated_channel_local":
        arg, p1, p2, vap, bss, ni1, ni2 = (
            arena + 0x1000, arena + 0x1040, arena + 0x1044,
            arena + 0x1200, arena + 0x1600, arena + 0x1800, arena + 0x1a00,
        )
        for ifx, aid, mode, v_sta, v_ap, b_sta, n1, n1_aid, n2 in (
            (3, 1, 1, vap, vap, bss, ni1, 1, ni2),
            (0, 0, 1, vap, vap, bss, ni1, 1, ni2),
            (0, 13, 1, vap, vap, bss, ni1, 1, ni2),
            (0, 1, 2, vap, vap, bss, ni1, 1, ni2),
            (0, 1, 1, 0, vap, bss, ni1, 1, ni2),
            (0, 1, 1, vap, vap, 0, ni1, 1, ni2),
            (0, 1, 1, vap, vap, bss, ni1, 1, ni2),
            (1, 1, 1, vap, vap, bss, ni1, 1, ni2),
            (1, 1, 2, vap, 0, bss, ni1, 1, ni2),
            (1, 1, 2, vap, vap, bss, 0, 0, ni2),
            (1, 1, 2, vap, vap, bss, ni1, 0, ni2),
            (1, 1, 2, vap, vap, bss, ni1, 5, ni2),
            (1, 11, 2, vap, vap, bss, ni1, 5, ni2),
            (1, 1, 3, vap, vap, bss, ni1, 5, ni2),
            (2, 1, 3, vap, vap, bss, ni1, 5, ni2),
        ):
            yield case((arg,), [*base, (arg, pack("<IB3xIII", ifx, aid, 0, p1, p2)),
                                (nvs, bytes([mode])), (nvs + 1014, b"\x0c"),
                                (ic + 16, pack("<I", v_sta)), (ic + 20, pack("<I", v_ap)),
                                (vap, b"\x00" * 640), (vap + 228, pack("<I", b_sta)),
                                (vap + 240, pack("<I", n1)), (vap + 560, pack("<I", n2)),
                                (bss + 171, b"\x06\x01"), (ni1 + 38, pack("<H", n1_aid)), (ni1 + 171, b"\x0b\x02"),
                                (ni2 + 38, pack("<H", 11)), (ni2 + 171, b"\x01\x00")])
        # Equality at the configured AP-station maximum remains valid.
        yield case((arg,), [
            *base, (arg, pack("<IB3xIII", 1, 11, 0, p1, p2)),
            (nvs, bytes([2])), (nvs + 1014, bytes([11])),
            (ic + 16, pack("<I", vap)), (ic + 20, pack("<I", vap)),
            (vap, b"\x00" * 640), (vap + 560, pack("<I", ni2)),
            (ni2 + 38, pack("<H", 11)), (ni2 + 171, bytes([1, 0])),
        ])
        # Slot ten is the final primary-table entry; slot eleven remains in
        # the distinct extended table at +0x230.
        yield case((arg,), [
            *base, (arg, pack("<IB3xIII", 1, 10, 0, p1, p2)),
            (nvs, bytes([2])), (nvs + 1014, bytes([12])),
            (ic + 16, pack("<I", vap)), (ic + 20, pack("<I", vap)),
            (vap, b"\x00" * 640), (vap + 276, pack("<I", ni1)),
            (ni1 + 38, pack("<H", 10)), (ni1 + 171, bytes([11, 2])),
        ])
        return
    if name == "esp_wifi_ap_get_sta_aid_local":
        arg, mac, out, vap, ni1, ni2 = (
            arena + 0x1000, arena + 0x1020, arena + 0x1040,
            arena + 0x1200, arena + 0x1600, arena + 0x1800,
        )
        for mode, v_ap, max_conn, n1, n1_aid, n1_m, n2_m in (
            (1, vap, 12, ni1, 1, b"\x11\x22\x33\x44\x55\x66", b"\xaa\xbb\xcc\xdd\xee\xff"),
            (2, 0, 12, ni1, 1, b"\x11\x22\x33\x44\x55\x66", b"\xaa\xbb\xcc\xdd\xee\xff"),
            (2, vap, 0, ni1, 1, b"\x11\x22\x33\x44\x55\x66", b"\xaa\xbb\xcc\xdd\xee\xff"),
            (2, vap, 11, 0, 0, b"\x00\x00\x00\x00\x00\x00", b"\x11\x22\x33\x44\x55\x66"),
            (2, vap, 11, ni1, 0, b"\x11\x22\x33\x44\x55\x66", b"\x00\x00\x00\x00\x00\x00"),
            (2, vap, 2, ni1, 1, b"\xaa\xbb\xcc\xdd\xee\xff", b"\x11\x22\x33\x44\x55\x66"),
            (2, vap, 2, ni1, 1, b"\x11\x22\x33\x44\x55\x66", b"\x00\x00\x00\x00\x00\x00"),
            (3, vap, 1, ni1, 1, b"\x11\x22\x33\x44\x55\x66", b"\x00\x00\x00\x00\x00\x00"),
        ):
            yield case((arg,), [*base, (arg, pack("<II", mac, out)),
                                (mac, b"\x11\x22\x33\x44\x55\x66"), (out, pack("<H", 0x9999)),
                                (nvs, bytes([mode])), (nvs + 1014, bytes([max_conn])),
                                (ic + 20, pack("<I", v_ap)), (vap, b"\x00" * 640),
                                (vap + 240, pack("<I", n1)), (vap + 560, pack("<I", ni2)),
                                (ni1 + 38, pack("<H", n1_aid)), (ni1 + 4, n1_m),
                                (ni2 + 38, pack("<H", 11)), (ni2 + 4, n2_m)])
        yield case((arg,), [*base, (arg, pack("<II", mac, out)),
                            (mac, b"\x11\x22\x33\x44\x55\x66"),
                            (out, pack("<H", 0x9999)), (nvs, b"\x02"),
                            (nvs + 1014, b"\x0a"), (ic + 20, pack("<I", vap)),
                            (vap, b"\x00" * 640), (vap + 276, pack("<I", ni1)),
                            (ni1 + 38, pack("<H", 10)),
                            (ni1 + 4, b"\x11\x22\x33\x44\x55\x66")])
        return
    if name == "esp_wifi_set_inactive_time_local":
        arg, sec_p, vap = arena + 0x1000, arena + 0x1020, arena + 0x1200
        for ifx, sec, mode in (
            (3, 10, 1), (0, 2, 1), (0, 10, 2), (0, 10, 1), (0, 10, 3),
            (0, 3, 1), (1, 5, 2), (1, 9, 2), (1, 10, 1), (1, 10, 2),
            (1, 10, 3), (2, 10, 3),
        ):
            yield case((arg,), [*base, (arg, pack("<II", ifx, sec_p)), (sec_p, pack("<H", sec)),
                                (nvs, bytes([mode])), (ic + 16, pack("<I", vap)),
                                (ic + 20, pack("<I", vap)), (ic + 533, b"\x01"),
                                (w29.RET_MAP["wifi_nvs_set"], pack("<I", 0))])
        return
    if name == "wifi_init_in_caller_task":
        cfg = arena + 0x1000
        for intr, glock, mlock, sp_ret, rm_ret, m_ret, r1, r2, r3, r4 in (
            (0, 0, 0, 0, 1, 1, 0, 0, 0, 0),
            (0, 0, 0, 0x11, 0, 1, 0, 0, 0, 0),
            (0x11, 0, 0x33, 0x11, 0x22, 0x33, 0, 0, 0, 0),
            (0x11, 0x22, 0, 0x11, 0x22, 0, 0, 0, 0, 0),
            (0x11, 0x22, 0x33, 0x11, 0x22, 0x33, 0x101, 0, 0, 0),
            (0x11, 0x22, 0x33, 0x11, 0x22, 0x33, 0, 0x102, 0, 0),
            (0x11, 0x22, 0x33, 0x11, 0x22, 0x33, 0, 0, 0x103, 0),
            (0x11, 0x22, 0x33, 0x11, 0x22, 0x33, 0, 0, 0, 0x104),
            (0, 0, 0, 0x11, 0x22, 0x33, 0, 0, 0, 0),
        ):
            yield case((cfg,), [*base, (arena + 0x3424, pack("<I", intr)),
                                (arena + 0x844, pack("<I", glock)), (arena + 0x3678, pack("<I", mlock)),
                                (w29.RET_MAP["osi_spin_lock_create"], pack("<I", sp_ret)),
                                (w29.RET_MAP["osi_rmutex_create"], pack("<I", rm_ret)),
                                (w29.RET_MAP["osi_mutex_create"], pack("<I", m_ret)),
                                (w29.RET_MAP["wifi_menuconfig_init"], pack("<I", r1)),
                                (w29.RET_MAP["misc_nvs_init"], pack("<I", r2)),
                                (w29.RET_MAP["ic_create_wifi_task"], pack("<I", r3)),
                                (w29.RET_MAP["ieee80211_ioctl_init"], pack("<I", r4))])
        return
    if name == "esp_wifi_promiscuous_scan_start":
        cfg = arena + 0x1000
        # arity-crossarchive-01: a1 is the scan-done callback (IDF esp_scan.c, esp_wps.c:
        # scan_done_cb_t), stored whole at req+12 (`sw s1,12(a0)`); a code address or NULL.
        done_cb = w29.addr(w29.CALLBACKS[0])
        for init, ptr, blk, zret in (
            (0, cfg, done_cb, arena + 0x1200), (1, 0, done_cb, 0), (1, 0, done_cb, arena + 0x1200),
            (1, cfg, 0, 0), (1, cfg, done_cb, arena + 0x1200),
        ):
            yield case((ptr, blk), [*base, (cfg, bytes(range(1, 45))),
                                    (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                    (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_set_scan_parameters":
        cfg = arena + 0x1000
        for init, st, ptr, zret in (
            (0, 2, cfg, arena + 0x1200), (1, 1, cfg, arena + 0x1200),
            (1, 2, 0, 0), (1, 2, 0, arena + 0x1200),
            (1, 2, cfg, 0), (1, 2, cfg, arena + 0x1200),
        ):
            yield case((ptr,), [*base, (cfg, bytes(range(1, 17))),
                                (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (ic + 489, bytes([st])), (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name in ("esp_wifi_scan_get_ap_record", "esp_wifi_vnd_mesh_deinit",
                "esp_wifi_vnd_roots_set", "esp_wifi_vnd_roots_get"):
        buf = arena + 0x1000
        for init, st, ptr, zret in (
            (0, 2, buf, arena + 0x1200), (1, 1, buf, arena + 0x1200),
            (1, 2, 0, arena + 0x1200), (1, 2, buf, 0), (1, 2, buf, arena + 0x1200),
        ):
            yield case((ptr,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (ic + 489, bytes([st])), (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_set_config":
        cfg = arena + 0x1000
        for init, ifx, ptr, zret in (
            (0, 0, cfg, arena + 0x1200), (1, 3, cfg, arena + 0x1200),
            (1, 0, 0, arena + 0x1200), (1, 1, cfg, 0), (1, 1, cfg, arena + 0x1200),
        ):
            yield case((ifx, ptr), [*base, (cfg, bytes([i & 0xff for i in range(184)])),
                                    (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                    (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name in ("esp_wifi_get_protocols", "esp_wifi_get_bandwidths"):
        buf = arena + 0x1000
        for init, ifx, ptr, bm, zret in (
            (0, 0, buf, 1, arena + 0x1200), (1, 3, buf, 1, arena + 0x1200),
            (1, 0, 0, 1, arena + 0x1200), (1, 1, buf, 1, 0),
            (1, 1, buf, 1, arena + 0x1200), (1, 2, buf, 2, arena + 0x1200),
        ):
            yield case((ifx, ptr), [*base, (nvs + 1480, pack("<I", bm)),
                                    (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                    (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_config_80211_tx_rate":
        for init, ifx, rate, lr0, lr1 in (
            (0, 0, 0, 0, 0), (1, 2, 0, 0, 0), (1, 0, 43, 0, 0),
            (1, 0, 41, 0, 0), (1, 0, 41, 1, 0), (1, 1, 42, 0, 0),
            (1, 1, 42, 0, 1), (1, 0, 10, 0, 0),
        ):
            yield case((ifx, rate), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                     (nvs + 1185, bytes([lr0])), (nvs + 1341, bytes([lr1]))])
        return
    if name == "esp_wifi_set_bandwidth":
        for init, ifx, bw, bm, zret in (
            (0, 0, 1, 1, arena + 0x1200), (1, 3, 1, 1, arena + 0x1200),
            (1, 0, 1, 2, arena + 0x1200), (1, 0, 1, 1, 0),
            (1, 0, 1, 1, arena + 0x1200), (1, 1, 2, 3, arena + 0x1200),
            (1, 1, 1, 1, arena + 0x1200),
        ):
            yield case((ifx, bw), [*base, (nvs + 1480, pack("<I", bm)),
                                   (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                   (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_set_bandwidths":
        buf = arena + 0x1000
        for init, ifx, ptr, b0, b1, bm, zret in (
            (0, 0, buf, 1, 0, 1, arena + 0x1200), (1, 3, buf, 1, 0, 1, arena + 0x1200),
            (1, 0, 0, 1, 0, 1, arena + 0x1200), (1, 0, buf, 1, 1, 1, arena + 0x1200),
            (1, 0, buf, 1, 0, 0, arena + 0x1200), (1, 0, buf, 1, 0, 2, arena + 0x1200),
            (1, 0, buf, 1, 0, 1, 0), (1, 0, buf, 1, 0, 1, arena + 0x1200),
            (1, 1, buf, 2, 0, 3, arena + 0x1200),
        ):
            yield case((ifx, ptr), [*base, (buf, pack("<II", b0, b1)), (nvs + 1480, pack("<I", bm)),
                                    (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                    (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name in ("esp_wifi_set_channel", "esp_wifi_set_home_channel"):
        for init, st, st2, zret in (
            (0, 2, 0, arena + 0x1200), (1, 1, 0, arena + 0x1200),
            (1, 1, 1, 0), (1, 2, 0, arena + 0x1200),
        ):
            yield case((6, 1), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (ic + 489, bytes([st])), (ic + 491, bytes([st2])),
                                (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_get_home_channel":
        p1, p2 = arena + 0x1000, arena + 0x1004
        for init, st, a, b, zret in (
            (0, 2, p1, p2, arena + 0x1200), (1, 1, p1, p2, arena + 0x1200),
            (1, 2, 0, p2, arena + 0x1200), (1, 2, p1, 0, arena + 0x1200),
            (1, 2, p1, p2, 0), (1, 2, p1, p2, arena + 0x1200),
        ):
            yield case((a, b), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (ic + 489, bytes([st])), (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_set_country_code":
        cc = arena + 0x1000
        for init, rc, zret, iret in (
            (0, 0, arena + 0x1200, 0), (1, 0xffffffff, arena + 0x1200, 0),
            (1, 0, 0, 0), (1, 0, arena + 0x1200, 0), (1, 0, arena + 0x1200, 0x102),
        ):
            # Value audit (hook-audit2): the country-info hook is the retail table model, so the
            # lookup-failure case uses a code the table lacks.
            yield case((cc, 1), [*base, (cc, b"ZZ\x00" if rc == 0xffffffff else b"US\x00"),
                                 (w29.TRACE_CONTROL, bytes([0])),
                                 (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                 (w29.RET_MAP["ieee80211_regdomain_get_country_info"], pack("<I", rc)),
                                 (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                                 (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        yield case((cc, 1), [*base, (cc, b"US\x00"),
                             (w29.TRACE_CONTROL, bytes([0x53])),
                             (w29.RET_MAP["wifi_init_completed"], pack("<I", 1)),
                             (w29.RET_MAP["ieee80211_regdomain_get_country_info"], pack("<I", 0)),
                             (w29.RET_MAP["osi_zalloc"], pack("<I", arena + 0x1200)),
                             (w29.RET_MAP["ieee80211_ioctl"], pack("<I", 0))])
        return
    if name == "esp_wifi_set_mac":
        mac = arena + 0x1000
        for init, ifx, ptr, zret in (
            (0, 0, mac, arena + 0x1200), (1, 3, mac, arena + 0x1200),
            (1, 0, 0, arena + 0x1200), (1, 1, mac, 0), (1, 1, mac, arena + 0x1200),
        ):
            yield case((ifx, ptr), [*base, (mac, b"\x02\x11\x22\x33\x44\x55"),
                                    (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                    (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_vnd_lora_disable":
        for ifx, p0, p1 in (
            (0, 0, 0), (0, 0x1111, 0), (1, 0x1111, 0), (1, 0, 0x2222), (2, 0x1111, 0x2222),
        ):
            yield case((ifx,), [*base, (arena + 0x830, pack("<I", 0x9999)),
                                (ic + 680, pack("<II", p0, p1))])
        return
    if name == "esp_wifi_set_max_tx_power":
        for init, st, pwr, zret in (
            (0, 2, 40, arena + 0x1200), (1, 1, 40, arena + 0x1200),
            (1, 2, 7, arena + 0x1200), (1, 2, 85, arena + 0x1200),
            (1, 2, 8, arena + 0x1200), (1, 2, 84, arena + 0x1200),
            (1, 2, 40, 0), (1, 2, 40, arena + 0x1200),
        ):
            yield case((pwr,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (ic + 489, bytes([st])), (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_set_csi":
        for init, st, st2, mc_en, zret in (
            (0, 2, 0, 1, arena + 0x1200), (1, 1, 0, 1, arena + 0x1200),
            (1, 1, 1, 0, arena + 0x1200), (1, 2, 0, 1, 0), (1, 2, 0, 1, arena + 0x1200),
        ):
            yield case((1,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                              (ic + 489, bytes([st])), (ic + 491, bytes([st2])),
                              (arena + 0x3740 + 24, pack("<I", mc_en)),
                              (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_set_csi_config":
        cfg = arena + 0x1000
        for init, st, st2, ptr, mc_en, zret in (
            (0, 2, 0, cfg, 1, arena + 0x1200), (1, 1, 0, cfg, 1, arena + 0x1200),
            (1, 2, 0, 0, 1, arena + 0x1200), (1, 1, 1, cfg, 0, arena + 0x1200),
            (1, 2, 0, cfg, 1, 0), (1, 2, 0, cfg, 1, arena + 0x1200),
        ):
            yield case((ptr,), [*base, (cfg, b"\x01\x02\x03\x04\x05\x06\x07\x08"),
                                (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (ic + 489, bytes([st])), (ic + 491, bytes([st2])),
                                (arena + 0x3740 + 24, pack("<I", mc_en)),
                                (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_internal_set_fix_rate":
        for init, ifx, st, zret in (
            (0, 0, 2, arena + 0x1200), (1, 3, 2, arena + 0x1200),
            (1, 0, 1, arena + 0x1200), (1, 1, 2, 0), (1, 1, 2, arena + 0x1200),
        ):
            yield case((ifx, 1, 11), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                      (ic + 489, bytes([st])), (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_get_tsf_time":
        for st, isr, zret, ifx in (
            (1, 0, arena + 0x1200, 0), (2, 1, arena + 0x1200, 0),
            (2, 0, 0, 0), (2, 0, arena + 0x1200, 0),
            (2, 1, arena + 0x1200, 1), (2, 0, arena + 0x1200, 1),
        ):
            yield case((ifx,), [*base, (ic + 489, bytes([st])),
                              (w29.RET_MAP["osi_is_in_isr"], pack("<I", isr)),
                              (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_mesh_set_ap_assoc_expire":
        for init, st, sec, zret in (
            (0, 2, 30, arena + 0x1200), (1, 1, 30, arena + 0x1200),
            (1, 2, 9, arena + 0x1200), (1, 2, 30, 0), (1, 2, 30, arena + 0x1200),
        ):
            yield case((sec,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (ic + 489, bytes([st])), (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_set_beacon_interval":
        nv = arena + 0x1400
        for init, st, bi, nvp, cur_bi, zret in (
            (0, 2, 200, nv, 100, arena + 0x1200), (1, 1, 200, nv, 100, arena + 0x1200),
            (1, 2, 50, nv, 100, arena + 0x1200), (1, 2, 7000, nv, 100, arena + 0x1200),
            (1, 2, 100, nv, 100, arena + 0x1200),
            (1, 2, 60000, nv, 100, arena + 0x1200),
            (1, 2, 60001, nv, 100, arena + 0x1200),
            (1, 2, 200, 0, 100, arena + 0x1200), (1, 2, 200, nv, 200, arena + 0x1200),
            (1, 2, 200, nv, 100, 0), (1, 2, 200, nv, 100, arena + 0x1200),
        ):
            yield case((bi,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                               (ic + 489, bytes([st])), (w29.RET_MAP["wifi_nvs_get"], pack("<I", nvp)),
                               (nv + 1016, pack("<H", cur_bi)), (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_mesh_map_deauth":
        mac = arena + 0x1000
        for init, st, ptr, zret in (
            (0, 2, mac, arena + 0x1200), (1, 1, mac, arena + 0x1200),
            (1, 2, 0, 0), (1, 2, 0, arena + 0x1200), (1, 2, mac, arena + 0x1200),
        ):
            yield case((ptr, 3), [*base, (mac, b"\x11\x22\x33\x44\x55\x66"),
                                  (arena + 0x3d20, b"\xff\xff\xff\xff\xff\xff"),
                                  (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                  (ic + 489, bytes([st])), (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_vnd_mesh_init":
        p1, p2 = arena + 0x1000, arena + 0x1040
        for init, st, a, b, zret in (
            (0, 2, p1, p2, arena + 0x1200), (1, 1, p1, p2, arena + 0x1200),
            (1, 2, 0, p2, arena + 0x1200), (1, 2, p1, 0, arena + 0x1200),
            (1, 2, p1, p2, 0), (1, 2, p1, p2, arena + 0x1200),
        ):
            yield case((a, b, 5), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                   (ic + 489, bytes([st])), (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_vnd_mesh_set":
        buf = arena + 0x1000
        for init, st, ptr, men, zret in (
            (0, 2, buf, 1, arena + 0x1200), (1, 1, buf, 1, arena + 0x1200),
            (1, 2, 0, 1, arena + 0x1200), (1, 2, buf, 0, arena + 0x1200),
            (1, 2, buf, 1, 0), (1, 2, buf, 1, arena + 0x1200),
        ):
            yield case((ptr, 12), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                   (ic + 489, bytes([st])), (ic + 116, pack("<I", men)),
                                   (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_vnd_mesh_get":
        buf, lp = arena + 0x1000, arena + 0x1040
        for init, st, ptr, lptr, men, zret in (
            (0, 2, buf, lp, 1, arena + 0x1200), (1, 1, buf, lp, 1, arena + 0x1200),
            (1, 2, 0, lp, 1, arena + 0x1200), (1, 2, buf, lp, 0, arena + 0x1200),
            (1, 2, buf, 0, 1, arena + 0x1200), (1, 2, buf, lp, 1, 0),
            (1, 2, buf, lp, 1, arena + 0x1200),
        ):
            yield case((ptr, lptr), [*base, (buf, b"\xaa" * 64), (lp, pack("<I", 16)),
                                     (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                     (ic + 489, bytes([st])), (ic + 116, pack("<I", men)),
                                     (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_mesh_set_ie_crypto_key_internal":
        buf = arena + 0x1000
        for init, st, ptr, zret in (
            (0, 2, buf, arena + 0x1200), (1, 1, buf, arena + 0x1200),
            (1, 2, 0, arena + 0x1200), (1, 2, buf, 0), (1, 2, buf, arena + 0x1200),
        ):
            yield case((ptr, 16), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                   (ic + 489, bytes([st])), (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_mesh_set_parent_candidate":
        buf = arena + 0x1000
        for init, st, ptr, zret in (
            (0, 2, buf, arena + 0x1200), (1, 1, buf, arena + 0x1200),
            (1, 2, 0, arena + 0x1200), (1, 2, buf, 0), (1, 2, buf, arena + 0x1200),
        ):
            yield case((ptr, 0x1234, 0x5678), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                               (ic + 489, bytes([st])), (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_mesh_get_active_duty_cycle":
        p1, p2 = arena + 0x1000, arena + 0x1004
        for a, b, zret, iret in (
            (0, 0, arena + 0x1200, 0), (p1, 0, 0, 0), (0, p2, arena + 0x1200, 0x102),
            (p1, 0, arena + 0x1200, 0), (0, p2, arena + 0x1200, 0), (p1, p2, arena + 0x1200, 0),
        ):
            yield case((a, b), [*base, (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                                (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name == "esp_mesh_set_network_duty_cycle":
        for init, duty, dur, rule, zret in (
            (0, 50, 100, 0, arena + 0x1200), (1, 50, 100, 1, arena + 0x1200),
            (1, 0, 100, 0, arena + 0x1200), (1, 101, 100, 0, arena + 0x1200),
            (1, 50, 0, 0, arena + 0x1200), (1, 50, 0x12345678, 0, 0),
            (1, 50, 0x12345678, 2, arena + 0x1200),
        ):
            yield case((duty, dur, rule), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                           (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_mesh_get_network_duty_cycle":
        p1, p2, p3, p4 = arena + 0x1000, arena + 0x1004, arena + 0x1008, arena + 0x100c
        for a, b, c, d, zret, iret in (
            (0, 0, 0, 0, arena + 0x1200, 0), (p1, 0, 0, 0, 0, 0),
            (0, p2, 0, 0, arena + 0x1200, 0x102), (0, 0, p3, 0, arena + 0x1200, 0),
            (0, 0, 0, p4, arena + 0x1200, 0), (p1, p2, p3, p4, arena + 0x1200, 0),
        ):
            yield case((a, b, c, d), [*base, (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                                      (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name == "esp_wifi_set_band":
        for init, st, band, bm, zret in (
            (0, 2, 1, 1, arena + 0x1200), (1, 1, 1, 1, arena + 0x1200),
            (1, 2, 3, 1, arena + 0x1200), (1, 2, 2, 1, arena + 0x1200),
            (1, 2, 1, 2, arena + 0x1200), (1, 2, 2, 2, 0),
            (1, 2, 1, 3, arena + 0x1200),
        ):
            yield case((band,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                 (ic + 489, bytes([st])), (nvs + 1480, pack("<I", bm)),
                                 (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_set_band_mode":
        for init, st, bm, zret in (
            (0, 2, 1, arena + 0x1200), (1, 1, 1, arena + 0x1200),
            (1, 2, 0, arena + 0x1200), (1, 2, 2, arena + 0x1200),
            (1, 2, 1, 0), (1, 2, 1, arena + 0x1200),
        ):
            yield case((bm,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                               (ic + 489, bytes([st])), (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        yield case((3,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", 1)),
                          (ic + 489, bytes([2])),
                          (w29.RET_MAP["osi_zalloc"], pack("<I", arena + 0x1200))])
        return
    # Wave 29d1 (14 functions)
    if name == "esp_wifi_ftm_initiate_session":
        cfg = arena + 0x1000
        for init, st, ptr, mode, sup, val, zret in (
            (0, 2, cfg, 1, 1, 0, arena + 0x1200), (1, 1, cfg, 1, 1, 0, arena + 0x1200),
            (1, 2, 0, 1, 1, 0, arena + 0x1200), (1, 2, cfg, 2, 1, 0, arena + 0x1200),
            (1, 2, cfg, 1, 0, 0, arena + 0x1200), (1, 2, cfg, 1, 1, 0x102, arena + 0x1200),
            (1, 2, cfg, 1, 1, 0, 0), (1, 2, cfg, 1, 1, 0, arena + 0x1200),
        ):
            yield case((ptr,), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                (ic + 489, bytes([st])), (nvs, bytes([mode])),
                                (w29.RET_MAP["ftm_is_initiator_supported"], pack("<I", sup)),
                                (w29.RET_MAP["ftm_validate_initiator_config"], pack("<I", val)),
                                (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name in ("esp_wifi_get_bandwidth", "esp_wifi_get_protocol"):
        out = arena + 0x1000
        for init, ifx, ptr, bm, zret in (
            (0, 0, out, 1, arena + 0x1200), (1, 3, out, 1, arena + 0x1200),
            (1, 0, 0, 1, arena + 0x1200), (1, 0, out, 3, arena + 0x1200),
            (1, 0, out, 1, 0), (1, 0, out, 1, arena + 0x1200),
            (1, 1, out, 2, arena + 0x1200), (1, 2, out, 0, arena + 0x1200),
        ):
            yield case((ifx, ptr), [*base, (nvs + 1480, pack("<I", bm)),
                                    (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                    (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "net80211_data_ptr_init":
        for done in (0, 1):
            yield case((), [*base, (arena + 0x3480, bytes([done]))])
        return
    if name == "esp_mesh_set_active_duty_cycle":
        for init, duty, tp, root, cur_tp, cur_d, zret in (
            (0, 50, 1, 0, 0, 0, arena + 0x1200), (1, 0, 1, 0, 0, 0, arena + 0x1200),
            (1, 101, 1, 0, 0, 0, arena + 0x1200), (1, 255, 0x80, 0, 0, 0, arena + 0x1200),
            (1, 50, 1, 0, 1, 50, arena + 0x1200), (1, 50, 1, 0, 2, 50, arena + 0x1200),
            (1, 50, 1, 0, 1, 40, 0), (1, 50, 1, 1, 1, 50, arena + 0x1200),
        ):
            yield case((duty, tp), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                    (arena + 0x367c, bytes([root])),
                                    (arena + 0x3bc4, bytes([cur_tp, cur_d])),
                                    (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_scan_get_cur_ap_info":
        out, bss = arena + 0x1000, arena + 0x1200
        for init, st, tp, ptr, bp, p52, p56 in (
            (0, 2, 1, out, bss, 1, 1), (1, 1, 1, out, bss, 1, 1), (1, 2, 1, out, 0, 1, 1),
            (1, 2, 1, 0, bss, 1, 1), (1, 2, 1, out, bss, 0, 1), (1, 2, 1, out, bss, 1, 0),
            (1, 2, 8, 0, bss, 1, 1), (1, 2, 8, out, bss, 1, 0), (1, 2, 8, out, bss, 0, 1),
            (1, 2, 9, 0, bss, 1, 1), (1, 2, 9, out, bss, 0, 0), (1, 2, 9, out, bss, 1, 1),
            (1, 2, 16, 0, bss, 1, 1), (1, 2, 16, out, bss, 0, 1), (1, 2, 16, out, bss, 1, 0),
            (1, 2, 24, 0, bss, 1, 1), (1, 2, 24, out, bss, 0, 1), (1, 2, 24, out, bss, 1, 1),
            (1, 2, 2, out, bss, 1, 1), (1, 2, 99, out, bss, 1, 1),
        ):
            yield case((tp, ptr), [*base, (arena + 0x844, pack("<I", 0x7777)),
                                   (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                   (ic + 489, bytes([st])), (ic + 304, pack("<I", bp)),
                                   (bss + 52, pack("<II", p52, p56))])
        return
    if name == "esp_wifi_set_protocol":
        for init, ifx, prot, bm, zret in (
            (1, 0, 16, 1, arena + 0x1200), (0, 0, 1, 1, arena + 0x1200),
            (1, 3, 1, 1, arena + 0x1200), (1, 0, 0, 1, arena + 0x1200),
            (1, 0, 2, 1, arena + 0x1200), (1, 0, 1, 1, 0),
            (1, 0, 1, 1, arena + 0x1200), (1, 0, 3, 1, arena + 0x1200),
            (1, 0, 7, 1, arena + 0x1200), (1, 0, 8, 1, arena + 0x1200),
            (1, 1, 15, 1, arena + 0x1200), (1, 2, 7, 2, arena + 0x1200),
        ):
            yield case((ifx, prot), [*base, (nvs + 1480, pack("<I", bm)),
                                     (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                     (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    if name == "esp_wifi_vnd_lora_enable":
        buf = arena + 0x1200
        for ifx, p0, p1, mret, phy0, phy1 in (
            (0, buf, 0, 0, 4, 4), (1, 0, buf, 0, 4, 3), (1, buf, 0, 0, 4, 4),
            (0, 0, buf, buf, 4, 4), (0, 0, 0, buf, 4, 4), (1, 0, 0, buf, 3, 4), (2, 0, 0, buf, 4, 4),
        ):
            yield case((ifx,), [*base, (arena + 0x844, pack("<I", 0x7777)),
                                (ic + 680, pack("<II", p0, p1)),
                                (nvs + 156, bytes([phy0])), (nvs + 1018, bytes([phy1])),
                                (w29.RET_MAP["osi_malloc"], pack("<I", mret)),
                                (w29.RET_MAP["osi_malloc2"], pack("<I", 0))])
        return
    if name == "esp_wifi_get_negotiated_bw_local":
        arg, out, vap, bss, ni1, ni2 = (
            arena + 0x1000, arena + 0x1040, arena + 0x1200,
            arena + 0x1600, arena + 0x1800, arena + 0x1a00,
        )
        for ifx, aid, optr, mode, v_sta, v_ap, b_sta, ch, sec, n1, n1_aid in (
            (0, 1, 0, 1, vap, vap, bss, 6, 0, ni1, 1),
            (3, 1, out, 1, vap, vap, bss, 6, 0, ni1, 1),
            (0, 0, out, 1, vap, vap, bss, 6, 0, ni1, 1),
            (0, 13, out, 1, vap, vap, bss, 6, 0, ni1, 1),
            (0, 1, out, 2, vap, vap, bss, 6, 0, ni1, 1),
            (0, 1, out, 1, 0, vap, bss, 6, 0, ni1, 1),
            (0, 1, out, 1, vap, vap, 0, 6, 0, ni1, 1),
            (0, 1, out, 1, vap, vap, bss, 6, 0, ni1, 1),
            (0, 1, out, 1, vap, vap, bss, 6, 1, ni1, 1),
            (0, 1, out, 1, vap, vap, bss, 12, 1, ni1, 1),
            (0, 1, out, 1, vap, vap, bss, 6, 2, ni1, 1),
            (0, 1, out, 1, vap, vap, bss, 2, 2, ni1, 1),
            (0, 1, out, 1, vap, vap, bss, 6, 3, ni1, 1),
            (0, 1, out, 1, vap, vap, bss, 9, 1, ni1, 1),
            (0, 1, out, 1, vap, vap, bss, 1, 1, ni1, 1),
            (0, 1, out, 1, vap, vap, bss, 13, 2, ni1, 1),
            (0, 1, out, 1, vap, vap, bss, 5, 2, ni1, 1),
            (1, 1, out, 1, vap, vap, bss, 6, 0, ni1, 1),
            (1, 1, out, 2, vap, 0, bss, 6, 0, ni1, 1),
            (1, 1, out, 2, vap, vap, bss, 6, 0, 0, 0),
            (1, 1, out, 2, vap, vap, bss, 6, 0, ni1, 0),
            (1, 1, out, 2, vap, vap, bss, 6, 0, ni1, 5),
            (1, 1, out, 2, vap, vap, bss, 6, 1, ni1, 5),
            (1, 1, out, 2, vap, vap, bss, 6, 2, ni1, 5),
            (1, 11, out, 2, vap, vap, bss, 6, 0, ni1, 5),
            (1, 1, out, 3, vap, vap, bss, 6, 0, ni1, 5),
            (2, 1, out, 3, vap, vap, bss, 6, 0, ni1, 5),
        ):
            yield case((arg,), [*base, (arg, pack("<IB3xI", ifx, aid, optr)),
                                (nvs, bytes([mode])), (nvs + 1014, b"\x0c"),
                                (ic + 16, pack("<I", v_sta)), (ic + 20, pack("<I", v_ap)),
                                (vap, b"\x00" * 640), (vap + 228, pack("<I", b_sta)),
                                (vap + 240, pack("<I", n1)), (vap + 560, pack("<I", ni2)),
                                (bss + 171, bytes([ch, sec])),
                                (ni1 + 38, pack("<H", n1_aid)), (ni1 + 171, bytes([ch, sec])),
                                (ni2 + 38, pack("<H", 11)), (ni2 + 171, bytes([ch, sec]))])
        yield case((arg,), [
            *base, (arg, pack("<IB3xI", 1, 11, out)),
            (nvs, bytes([2])), (nvs + 1014, bytes([11])),
            (ic + 16, pack("<I", vap)), (ic + 20, pack("<I", vap)),
            (vap, b"\x00" * 640), (vap + 560, pack("<I", ni2)),
            (ni2 + 38, pack("<H", 11)), (ni2 + 171, bytes([1, 0])),
        ])
        yield case((arg,), [
            *base, (arg, pack("<IB3xI", 1, 10, out)),
            (nvs, bytes([2])), (nvs + 1014, bytes([12])),
            (ic + 16, pack("<I", vap)), (ic + 20, pack("<I", vap)),
            (vap, b"\x00" * 640), (vap + 276, pack("<I", ni1)),
            (ni1 + 38, pack("<H", 10)), (ni1 + 171, bytes([11, 2])),
        ])
        return
    if name == "esp_wifi_scan_sort_get_cur_ap_info":
        out, arr, bss = arena + 0x1000, arena + 0x1100, arena + 0x1200
        for init, st, tp, ptr, arrp, bp, p52, p56 in (
            (0, 2, 1, out, arr, bss, 1, 1), (1, 1, 1, out, arr, bss, 1, 1),
            (1, 2, 1, 0, arr, bss, 1, 1), (1, 2, 1, out, 0, bss, 1, 1),
            (1, 2, 1, out, arr, 0, 1, 1), (1, 2, 1, out, arr, bss, 0, 1),
            (1, 2, 1, out, arr, bss, 1, 0), (1, 2, 8, out, arr, bss, 1, 0),
            (1, 2, 8, out, arr, bss, 0, 1), (1, 2, 9, out, arr, bss, 0, 0),
            (1, 2, 8, out, arr, bss, 0, 0x01000000),
            (1, 2, 9, out, arr, bss, 0, 0x01000000),
            (1, 2, 9, out, arr, bss, 1, 1), (1, 2, 16, out, arr, bss, 0, 1),
            (1, 2, 16, out, arr, bss, 1, 0), (1, 2, 24, out, arr, bss, 0, 1),
            (1, 2, 24, out, arr, bss, 1, 1), (1, 2, 2, out, arr, bss, 1, 1), (1, 2, 99, out, arr, bss, 1, 1),
        ):
            yield case((tp, ptr), [*base, (arena + 0x844, pack("<I", 0x7777)),
                                   (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                   (ic + 489, bytes([st])),
                                   (arena + 0x3488, pack("<I", arrp)),
                                   (arena + 0x3484, pack("<H", 1)),
                                   (arr + 4, pack("<I", bp)),
                                   (bss + 52, pack("<II", p52, p56))])
        return
    if name == "get_total_scan_time":
        cfg, sta, ap, bss, ic4 = arena + 0x1000, arena + 0x1200, arena + 0x1400, arena + 0x1600, arena + 0x1800
        for band, pol, ptr, stype, tmax, tpas, has_ap, has_sta, has_bss, dwell in (
            (1, 0, 0, 0, 0, 0, 0, 0, 0, 50),
            (2, 1, 0, 0, 0, 0, 1, 0, 0, 50),
            (3, 0, cfg, 0, 0, 0, 0, 1, 0, 50),
            (1, 1, cfg, 0, 100, 200, 0, 1, 1, 50),
            (1, 1, cfg, 0, 20, 2000, 0, 1, 1, 50),
            (1, 1, cfg, 0, 2000, 2000, 0, 1, 1, 250),
            (1, 1, cfg, 1, 100, 200, 1, 0, 0, 50),
            (1, 1, cfg, 1, 100, 200, 1, 0, 0, 250),
            (1, 1, cfg, 2, 100, 200, 1, 0, 0, 50),
            (2, 0, cfg, 0, 100, 200, 0, 0, 0, 50),
            (1, 0, 0, 0, 0, 0, 1, 0, 0, 9),
            (1, 0, cfg, 0, 0, 0, 1, 0, 0, 9),
            (1, 0, cfg, 0, 100, 200, 1, 0, 0, 100),
            (1, 0, cfg, 1, 100, 200, 1, 0, 0, 200),
        ):
            yield case((ptr,), [*base, (ic + 673, bytes([band])),
                                (ic + 4, pack("<I", ic4)), (ic4 + 280, bytes([dwell])),
                                (ic + 16, pack("<I", sta if has_sta else 0)),
                                (ic + 20, pack("<I", ap if has_ap else 0)),
                                (sta + 228, pack("<I", bss if has_bss else 0)),
                                (cfg + 12, pack("<I", stype)),
                                (cfg + 20, pack("<II", tmax, tpas)),
                                (w29.RET_MAP["ieee80211_regdomain_policy"], pack("<I", pol)),
                                (w29.RET_MAP["ieee80211_regdomain_chan_num"], pack("<I", 11))])
        return
    if name == "esp_wifi_config_11b_rate":
        for init, st, ifx, dis in (
            (0, 0, 0, 1), (1, 2, 0, 1), (1, 1, 2, 1),
            (1, 1, 0, 1), (1, 1, 1, 1), (1, 1, 0, 0), (1, 1, 1, 0),
        ):
            yield case((ifx, dis), [*base, (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                    (ic + 489, bytes([st])), (ic + 468, b"\x33")])
        return
    if name == "wifi_set_user_ie":
        oui, buf, e1, b1 = arena + 0x1000, arena + 0x1020, arena + 0x1200, arena + 0x1300
        for en, op, tp, bp, ln, cur, cur_b, m1, m2, st in (
            (1, 0, 0, buf, 10, 0, 0, e1, b1, 2),
            (1, oui, 5, buf, 10, 0, 0, e1, b1, 2),
            (1, oui, 0, 0, 10, 0, 0, e1, b1, 2),
            (1, oui, 0, buf, 0, 0, 0, e1, b1, 2),
            (1, oui, 0, buf, 248, 0, 0, e1, b1, 2),
            (1, oui, 0, buf, 10, e1, 0, e1, b1, 2),
            (1, oui, 0, buf, 10, 0, 0, 0, b1, 2),
            (1, oui, 0, buf, 10, 0, 0, e1, 0, 2),
            (1, oui, 0, buf, 10, 0, 0, e1, b1, 1),
            (1, oui, 0, buf, 10, 0, 0, e1, b1, 2),
            (1, oui, 2, buf, 10, 0, 0, e1, b1, 2),
            (1, oui, 4, buf, 247, 0, 0, e1, b1, 2),
            (0, 0, 5, 0, 0, 0, 0, 0, 0, 2),
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 2),
            (0, 0, 0, 0, 0, e1, 0, 0, 0, 2),
            (0, 0, 1, 0, 0, e1, b1, 0, 0, 2),
        ):
            yield case((en, op, tp, bp, ln), [
                *base, (oui, b"\x18\xfe\x34"), (buf, b"0123456789"),
                (ic + 136, pack("<IIIII", cur, cur, cur, cur, cur)),
                (ic + 489, bytes([st])), (e1 + 4, pack("<I", cur_b)),
                (w29.RET_MAP["osi_malloc"], pack("<I", m1)),
                (w29.RET_MAP["osi_malloc2"], pack("<I", m2)),
            ])
        return
    if name == "esp_wifi_set_protocols":
        cfg = arena + 0x1000
        for init, ifx, ptr, p2g, p5g, bm, zret in (
            (0, 0, cfg, 1, 0, 1, arena + 0x1200), (1, 3, cfg, 1, 0, 1, arena + 0x1200),
            (1, 0, 0, 1, 0, 1, arena + 0x1200), (1, 0, cfg, 1, 1, 1, arena + 0x1200),
            (1, 0, cfg, 0, 0, 1, arena + 0x1200), (1, 0, cfg, 1, 0, 2, arena + 0x1200),
            (1, 0, cfg, 16, 0, 1, arena + 0x1200), (1, 0, cfg, 128, 0, 1, arena + 0x1200),
            (1, 0, cfg, 64, 0, 1, arena + 0x1200), (1, 0, cfg, 4, 0, 1, 0),
            (1, 0, cfg, 4, 0, 1, arena + 0x1200), (1, 0, cfg, 2, 0, 1, arena + 0x1200),
            (1, 0, cfg, 1, 0, 1, arena + 0x1200), (1, 0, cfg, 8, 0, 1, arena + 0x1200),
            (1, 1, cfg, 1, 0, 1, arena + 0x1200),
        ):
            yield case((ifx, ptr), [*base, (cfg, pack("<HH", p2g, p5g)),
                                    (nvs + 1480, pack("<I", bm)),
                                    (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                    (w29.RET_MAP["osi_zalloc"], pack("<I", zret))])
        return
    # Wave 29d2 (final 12 functions of ieee80211_api.o)
    if name == "esp_wifi_deinit_internal":
        for lret, st, ist, zret, iret in (
            (0x101, 1, 3, arena + 0x1200, 0), (0, 2, 3, arena + 0x1200, 0),
            (0, 1, 1, arena + 0x1200, 0), (0, 1, 2, arena + 0x1200, 0),
            (0, 1, 4, arena + 0x1200, 0), (0, 1, 5, arena + 0x1200, 0),
            (0, 1, 3, 0, 0), (0, 1, 3, arena + 0x1200, 0x102),
            (0, 1, 3, arena + 0x1200, 0),
        ):
            yield case((), [*base, (w29.RET_MAP["wifi_api_lock"], pack("<I", lret)),
                            (ic + 489, bytes([st])), (arena + 0x3400, pack("<I", ist)),
                            (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                            (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name == "esp_wifi_ipc_internal":
        cfg, payload = arena + 0x1000, arena + 0x1040
        for ptr, fn, argp, argsz, init, sync, z1, z2, z3, iret in (
            (0, 0x11, payload, 8, 1, 1, arena + 0x1200, 0, 0, 0),
            (cfg, 0, payload, 8, 1, 1, arena + 0x1200, 0, 0, 0),
            (cfg, 0x11, payload, 8, 0, 1, arena + 0x1200, 0, 0, 0),
            (cfg, 0x11, payload, 8, 1, 1, 0, 0, 0, 0),
            (cfg, 0x11, payload, 8, 1, 1, arena + 0x1200, 0, 0, 0),
            (cfg, 0x11, payload, 8, 1, 0, 0, 0, 0, 0),
            (cfg, 0x11, payload, 0, 1, 0, arena + 0x1200, arena + 0x1300, 0, 0x102),
            (cfg, 0x11, 0, 8, 1, 0, arena + 0x1200, 0, 0, 0),
            (cfg, 0x11, payload, 8, 1, 0, arena + 0x1200, 0, 0, 0),
            (cfg, 0x11, payload, 8, 1, 0, arena + 0x1200, arena + 0x1240, 0, 0),
            (cfg, 0x11, payload, 8, 1, 0, arena + 0x1200, arena + 0x1240, arena + 0x1280, 0),
            (cfg, 0x11, payload, 8, 1, 0, arena + 0x1200, arena + 0x1240, arena + 0x1280, 0x102),
        ):
            yield case((ptr, sync), [*base, (cfg, pack("<III", fn, argp, argsz)),
                                     (payload, b"\x11\x22\x33\x44\x55\x66\x77\x88"),
                                     (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                                     (w29.RET_MAP["osi_zalloc"], pack("<I", z1)),
                                     (w29.RET_MAP["osi_zalloc2"], pack("<I", z2)),
                                     (w29.RET_MAP["osi_zalloc3"], pack("<I", z3)),
                                     (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name == "esp_wifi_init_internal":
        cfg = arena + 0x1000
        for ptr, oreg, lret, ist, r1, r2, r3, r4, zret, iret in (
            (0, 0, 0, 1, 0, 0, 0, 0, arena + 0x1200, 0),
            (cfg, 0x102, 0, 1, 0, 0, 0, 0, arena + 0x1200, 0),
            (cfg, 0, 0x101, 1, 0, 0, 0, 0, arena + 0x1200, 0),
            (cfg, 0, 0, 3, 0, 0, 0, 0, arena + 0x1200, 0),
            (cfg, 0, 0, 2, 0, 0, 0, 0, arena + 0x1200, 0),
            (cfg, 0, 0, 4, 0, 0, 0, 0, arena + 0x1200, 0),
            (cfg, 0, 0, 5, 0, 0, 0, 0, arena + 0x1200, 0),
            (cfg, 0, 0, 1, 0x101, 0, 0, 0, arena + 0x1200, 0),
            (cfg, 0, 0, 1, 0, 0x101, 0, 0, arena + 0x1200, 0),
            (cfg, 0, 0, 1, 0, 0, 0x101, 0, arena + 0x1200, 0),
            (cfg, 0, 0, 1, 0, 0, 0, 0x101, arena + 0x1200, 0),
            (cfg, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (cfg, 0, 0, 1, 0, 0, 0, 0, arena + 0x1200, 0x102),
            (cfg, 0, 0, 1, 0, 0, 0, 0, arena + 0x1200, 0),
        ):
            yield case((ptr,), [*base, (cfg, pack("<I", 0xdeadbeef)),
                                (cfg + 128, pack("<II", 10, 20)),
                                (arena + 0x3400, pack("<I", ist)),
                                (w29.RET_MAP["wifi_osi_funcs_register"], pack("<I", oreg)),
                                (w29.RET_MAP["wifi_api_lock"], pack("<I", lret)),
                                (w29.RET_MAP["pm_funcs_init"], pack("<I", r1)),
                                (w29.RET_MAP["wdev_funcs_init"], pack("<I", r2)),
                                (w29.RET_MAP["net80211_funcs_init"], pack("<I", r3)),
                                (w29.RET_MAP["wifi_init_in_caller_task"], pack("<I", r4)),
                                (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                                (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret))])
        return
    if name == "esp_wifi_scan_get_cur_ap_record":
        rec, ie, bss, bss2, p52b, p56b = (
            arena + 0x1000, arena + 0x1100, arena + 0x1200,
            arena + 0x1300, arena + 0x1400, arena + 0x1480,
        )
        for init, st, tp, rptr, iptr, bp, nxt, p52, p56 in (
            (0, 2, 1, rec, ie, bss, 0, p52b, p56b),
            (1, 1, 1, rec, ie, bss, 0, p52b, p56b),
            (1, 2, 1, rec, ie, 0, 0, p52b, p56b),
            (1, 2, 1, 0, 0, bss, bss2, p52b, p56b),
            (1, 2, 1, rec, ie, bss, 0, 0, p56b),
            (1, 2, 1, rec, ie, bss, 0, p52b, p56b),
            (1, 2, 8, rec, 0, bss, 0, p52b, p56b),
            (1, 2, 8, rec, ie, bss, 0, p52b, 0),
            (1, 2, 8, rec, ie, bss, 0, p52b, p56b),
            (1, 2, 9, rec, 0, bss, 0, p52b, p56b),
            (1, 2, 9, rec, ie, bss, 0, 0, p56b),
            (1, 2, 9, rec, ie, bss, 0, p52b, 0),
            (1, 2, 9, rec, ie, bss, 0, p52b, p56b),
            (1, 2, 16, rec, 0, bss, 0, p52b, p56b),
            (1, 2, 16, rec, ie, bss, 0, 0, p56b),
            (1, 2, 16, rec, ie, bss, 0, p52b, p56b),
            (1, 2, 24, rec, 0, bss, 0, p52b, p56b),
            (1, 2, 24, rec, ie, bss, 0, 0, p56b),
            (1, 2, 24, rec, ie, bss, 0, p52b, 0),
            (1, 2, 24, rec, ie, bss, 0, p52b, p56b),
            (1, 2, 2, rec, ie, bss, 0, p52b, p56b),
            (1, 2, 99, rec, ie, bss, 0, p52b, p56b),
        ):
            yield case((tp, rptr, iptr), [
                *base, (arena + 0x844, pack("<I", 0x7777)),
                (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                (ic + 489, bytes([st])), (ic + 304, pack("<I", bp)),
                (bss, pack("<I", nxt)), (bss + 4, b"\x01\x02\x03\x04\x05\x06"),
                (bss + 10, b"TESTSSID"), (bss + 42, bytes([8, 6, 1, 200, 3])),
                (bss + 52, pack("<II", p52, p56)),
                (p52b, bytes(range(62))), (p56b, bytes(range(100, 113))),
            ])
        return
    if name == "esp_wifi_scan_sort_ap_records":
        arr = arena + 0x1100
        b1, b2, b3, b4, b5 = arena + 0x1200, arena + 0x1300, arena + 0x1400, arena + 0x1500, arena + 0x1580
        m1, m2, m3 = arena + 0x1600, arena + 0x1680, arena + 0x1700
        for apnum, mret, topo, head in (
            (0, arr, 0, 0), (3, 0, 0, b1),
            (5, arr, 0, b1), (5, arr, 1, b1),
        ):
            yield case((), [
                *base, (arena + 0x844, pack("<I", 0x7777)),
                (w29.RET_MAP["scan_get_apnum"], pack("<I", apnum)),
                (w29.RET_MAP["osi_malloc"], pack("<I", mret)),
                (w29.RET_MAP["osi_malloc2"], pack("<I", 0)),
                (arena + 0x3be0, pack("<I", topo)),
                (ic + 304, pack("<I", head)),
                (b1, pack("<I", b2)), (b1 + 52, pack("<I", 0)),
                (b2, pack("<I", b3)), (b2 + 52, pack("<I", m1)),
                (b3, pack("<I", b4)), (b3 + 52, pack("<I", m2)),
                (b4, pack("<I", b5)), (b4 + 52, pack("<I", m3)),
                (b5, pack("<I", 0)), (b5 + 52, pack("<I", 0)),
                (m1 + 15, b"\x05"), (m1 + 60, pack("<H", 10)),
                (m2 + 15, b"\x02"), (m2 + 60, pack("<H", 30)),
                (m3 + 15, b"\x09"), (m3 + 60, pack("<H", 20)),
            ])
        yield case((), [
            *base, (arena + 0x844, pack("<I", 0x7777)),
            (w29.RET_MAP["scan_get_apnum"], pack("<I", 1)),
            (w29.RET_MAP["osi_malloc"], pack("<I", arr)),
            (w29.RET_MAP["osi_malloc2"], pack("<I", 0)),
            (arena + 0x3be0, pack("<I", 0)),
            (ic + 304, pack("<II", b5, b5)),
            (b5, pack("<I", 0)), (b5 + 52, pack("<I", 0)),
        ])
        return
    if name == "wifi_softap_get_config":
        out, nv = arena + 0x1000, arena + 0x1200
        for ptr, nvp, slen, ch_ok, hid, mconn, maxs, bi, pmf in (
            (0, nv, 5, 1, 0, 4, 10, 100, 0),
            (out, 0, 5, 1, 0, 4, 10, 100, 0),
            (out, nv, 0, 0, 2, 12, 10, 50, 1),
            (out, nv, 0xffffffff, 1, 1, 4, 10, 200, 2),
            (out, nv, 10, 1, 0, 4, 10, 100, 0),
        ):
            yield case((ptr,), [
                *base, (w29.RET_MAP["wifi_nvs_get"], pack("<I", nvp)),
                (w29.RET_MAP["ieee80211_regdomain_check_ap_channel"], pack("<I", ch_ok)),
                (w29.RET_MAP["ieee80211_regdomain_ap_min_chan"], pack("<I", 1)),
                (w29.RET_MAP["wifi_softap_max_support_num"], pack("<I", maxs)),
                (nv + 872, pack("<I", slen)), (nv + 876, b"APSSID" + b"\x00" * 26),
                (nv + 914, b"PASS" + b"\x00" * 60),
                (nv + 1011, bytes([6, 3, hid, mconn])),
                (nv + 1016, pack("<H", bi)),
                (nv + 1021, bytes([1, 0, 2, 1, 1])),
                (nv + 1026, pack("<H", 30)),
                (nv + 1196, bytes([pmf])),
                (nv + 1338, bytes([1, 2, 1])),
                (nv + 1342, pack("<H", 60)),
                (nv + 1344, b"\x01"), (nv + 1348, b"\x01"),
            ])
        yield case((out,), [
            *base, (w29.RET_MAP["wifi_nvs_get"], pack("<I", nv)),
            (w29.RET_MAP["ieee80211_regdomain_check_ap_channel"], pack("<I", 1)),
            (w29.RET_MAP["ieee80211_regdomain_ap_min_chan"], pack("<I", 1)),
            (w29.RET_MAP["wifi_softap_max_support_num"], pack("<I", 10)),
            (out + 124, b"\x03"),
            (nv + 872, pack("<I", 1)), (nv + 876, b"A" + b"\x00" * 31),
            (nv + 914, b"PASS" + b"\x00" * 60),
            (nv + 1011, bytes([6, 3, 0, 10])),
            (nv + 1016, pack("<H", 60000)),
            (nv + 1021, bytes([1, 0, 2, 1, 0])),
            (nv + 1026, pack("<H", 30)), (nv + 1196, b"\x00"),
            (nv + 1338, bytes([1, 2, 0])), (nv + 1342, pack("<H", 60)),
            (nv + 1344, b"\x01"), (nv + 1348, b"\x00"),
        ])
        yield case((out,), [
            *base, (w29.RET_MAP["wifi_nvs_get"], pack("<I", nv)),
            (w29.RET_MAP["ieee80211_regdomain_check_ap_channel"], pack("<I", 1)),
            (w29.RET_MAP["ieee80211_regdomain_ap_min_chan"], pack("<I", 1)),
            (w29.RET_MAP["wifi_softap_max_support_num"], pack("<I", 10)),
            (nv + 872, pack("<I", 32)), (nv + 876, bytes(range(1, 33))),
            (nv + 914, b"PASS" + b"\x00" * 60),
            (nv + 1011, bytes([6, 3, 0, 4])),
            (nv + 1016, pack("<H", 100)),
            (nv + 1021, bytes([1, 0, 2, 1, 1])),
            (nv + 1026, pack("<H", 30)), (nv + 1196, b"\x00"),
            (nv + 1338, bytes([1, 2, 1])), (nv + 1342, pack("<H", 60)),
            (nv + 1344, b"\x01"), (nv + 1348, b"\x01"),
        ])
        # Stored lengths just past the accepted ranges: a 33-byte SSID length
        # reads back as 0, and beacon interval 60001 (one past 100 + 0xe9fc)
        # reads back as the default 100.
        for slen, bi in ((33, 100), (32, 60001), (31, 60000)):
            yield case((out,), [
                *base, (w29.RET_MAP["wifi_nvs_get"], pack("<I", nv)),
                (w29.RET_MAP["ieee80211_regdomain_check_ap_channel"], pack("<I", 1)),
                (w29.RET_MAP["ieee80211_regdomain_ap_min_chan"], pack("<I", 1)),
                (w29.RET_MAP["wifi_softap_max_support_num"], pack("<I", 10)),
                (nv + 872, pack("<I", slen)), (nv + 876, bytes(range(0x41, 0x61))),
                (nv + 914, b"PASS" + b"\x00" * 60),
                (nv + 1011, bytes([6, 3, 0, 4])),
                (nv + 1016, pack("<H", bi)),
                (nv + 1021, bytes([1, 0, 2, 1, 1])),
                (nv + 1026, pack("<H", 30)), (nv + 1196, b"\x00"),
                (nv + 1338, bytes([1, 2, 1])), (nv + 1342, pack("<H", 60)),
                (nv + 1344, b"\x01"), (nv + 1348, b"\x01"),
            ])
        return
    if name == "wifi_station_get_config_local":
        out, nv = arena + 0x1000, arena + 0x1200
        for ptr, nvp, slen, sae, men in (
            (0, nv, 5, 0, 0), (out, 0, 5, 0, 0),
            (out, nv, 0xffffffff, 0, 0), (out, nv, 6, 1, 1), (out, nv, 6, 2, 0),
        ):
            yield case((ptr,), [
                *base, (w29.RET_MAP["wifi_nvs_get"], pack("<I", nvp)),
                (ic + 116, pack("<I", men)),
                (nv + 4, pack("<I", slen)), (nv + 8, b"STASSID" + b"\x00" * 25),
                (nv + 47, b"STAPASS" + b"\x00" * 57),
                (nv + 144, bytes([6, 0, 1])), (nv + 147, b"\xaa\xbb\xcc\xdd\xee\xff"),
                (nv + 154, pack("<H", 3)),
                (nv + 860, bytes([1, 2, 200, 3, 1, 0, 1, 1, 1])),
                (nv + 1044, bytes([1, 0, 1, sae, 2])),
                (nv + 1140, b"\x05"), (nv + 1149, b"H2EID" + b"\x00" * 27),
                (nv + 1192, b"\x01"), (nvs + 1193, bytes([1, 1])),
            ])
        # Distinct neighbouring values and non-canonical boolean bytes expose
        # offset, mask and shift errors in the packed public configuration.
        yield case((out,), [
            *base, (w29.RET_MAP["wifi_nvs_get"], pack("<I", nv)),
            (ic + 115, b"\x11\x00\x00\x00\x22"),
            (out + 126, b"\x00"), (out + 130, b"\x80\x55"),
            (out + 146, b"\xff"),
            (nv + 4, pack("<I", 32)), (nv + 8, bytes(range(1, 33))),
            (nv + 47, bytes(range(65, 129))),
            (nv + 143, b"\x23\x7a\x34"),
            (nv + 147, b"\x10\x20\x30\x40\x50\x60\x70"),
            (nv + 153, b"\xa3\x34\x12\x5a"),
            (nv + 859, bytes([0x19, 0x12, 0x23, 0x34, 0x45,
                              0x00, 0x7f, 0x81, 0x82, 0x85, 0x93])),
            (nv + 1043, bytes([0x13, 0x80, 0x81, 0x82, 2, 0x87, 0x19])),
            (nv + 1139, b"\x39\x5a\x41"),
            (nv + 1148, b"\x48" + bytes(range(32)) + b"\x68"),
            (nv + 1191, b"\x31\x82\x43"),
            (nvs + 1192, b"\x81\x80\x83\x41"),
        ])
        # The all-ones length means retail clears both saved strings before
        # copying them. Nonzero tails distinguish an off-by-one clear.
        yield case((out,), [
            *base, (w29.RET_MAP["wifi_nvs_get"], pack("<I", nv)),
            (nv + 4, pack("<I", 0xffffffff)),
            (nv + 8, bytes(range(1, 33))),
            (nv + 47, bytes(range(65, 129))),
        ])
        return
    if name == "esp_wifi_scan_start":
        cfg = arena + 0x1000
        for init, st, old_id, ptr, ch, ch_ok, zret, iret, blk, sid in (
            (0, 2, 0, cfg, 6, 1, arena + 0x1200, 0, 0, 0),
            (1, 1, 0, cfg, 6, 1, arena + 0x1200, 0, 0, 0),
            (1, 2, 127, cfg, 6, 0, arena + 0x1200, 0, 0, 0),
            (1, 2, 5, cfg, 0, 1, 0, 0, 0, 0),
            (1, 2, 5, cfg, 6, 1, arena + 0x1200, 0x102, 1, 0),
            (1, 2, 5, 0, 0, 1, 0, 0, 0, 0),
            (1, 2, 5, 0, 0, 1, arena + 0x1200, 0, 0, 0),
            (1, 2, 5, 0, 0, 1, arena + 0x1200, 0, 1, 0),
            (1, 2, 5, 0, 0, 1, arena + 0x1200, 0, 1, 0xff),
            (1, 2, 5, 0, 0, 1, arena + 0x1200, 0, 1, 9),
            (1, 2, 5, 0, 0, 1, arena + 0x1200, 0, 1, 5),
        ):
            yield case((ptr, blk), [
                *base, (arena + 0x844, pack("<I", 0x7777)),
                (cfg, bytes([0] * 8 + [ch] + [0] * 35)),
                (arena + 0x3494, bytes([old_id])),
                (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                (ic + 489, bytes([st])),
                (w29.RET_MAP["ieee80211_regdomain_check_channel"], pack("<I", ch_ok)),
                (w29.RET_MAP["osi_zalloc"], pack("<I", zret)),
                (w29.RET_MAP["ieee80211_ioctl"], pack("<I", iret)),
                (w29.RET_MAP["get_total_scan_time"], pack("<I", 2)),
                (w29.RET_MAP["scan_get_scan_id"], pack("<I", sid)),
                (w29.RET_MAP["osi_ms_to_ticks"], pack("<I", 10)),
            ])
        return
    if name == "esp_wifi_stop":
        for lret, stop_p, fidx, ir1, ir2 in (
            (0x101, 0, 0xffffffff, 0, 0),
            (0, 0, 0, 0, 0),
            (0, 1, 0xffffffff, 0, 0),
            (0, 0, 0xffffffff, 0x3001, 0),
            (0, 0, 0xffffffff, 0x3002, 0),
            (0, 0, 1, 0, 0),
            (0, 0, 2, 0, 0),
            (0, 0, 0xffffffff, 0, 0),
            (0, 0, 0xffffffff, 0, 1),
        ):
            yield case((), [
                *base, (arena + 0x3404, bytes([stop_p])),
                (arena + 0x3f80, bytes([0])),
                (w29.RET_MAP["wifi_api_lock"], pack("<I", lret)),
                (w29.RET_MAP["osi_malloc"], pack("<I", arena + 0x1200)),
                (w29.RET_MAP["osi_malloc_fail_idx"], pack("<I", fidx)),
                (w29.RET_MAP["ieee80211_ioctl"], pack("<I", ir1)),
                (w29.RET_MAP["ieee80211_ioctl2"], pack("<I", ir2)),
                (w29.RET_MAP["osi_ms_to_ticks"], pack("<I", 1)),
            ])
        # Opt in to observing the synchronous stop-in-progress state at the
        # first ioctl without changing any existing case's callback trace.
        yield case((), [
            *base, (arena + 0x3404, bytes([0])),
            (arena + 0x3f80, bytes([1])),
            (w29.RET_MAP["wifi_api_lock"], pack("<I", 0)),
            (w29.RET_MAP["osi_malloc"], pack("<I", arena + 0x1200)),
            (w29.RET_MAP["osi_malloc_fail_idx"], pack("<I", 0xffffffff)),
            (w29.RET_MAP["ieee80211_ioctl"], pack("<I", 0x3001)),
            (w29.RET_MAP["ieee80211_ioctl2"], pack("<I", 0)),
            (w29.RET_MAP["osi_ms_to_ticks"], pack("<I", 1)),
        ])
        return
    if name == "esp_wifi_scan_sort_get_cur_ap_record":
        rec, ie, arr, bss, p52b, p56b = (
            arena + 0x1000, arena + 0x1100, arena + 0x1180,
            arena + 0x1200, arena + 0x1400, arena + 0x1480,
        )
        for init, st, tp, rptr, iptr, arrp, bp, fnum, snum, p52, p56 in (
            (0, 2, 1, rec, ie, arr, bss, 0, 2, p52b, p56b),
            (1, 1, 1, rec, ie, arr, bss, 0, 2, p52b, p56b),
            (1, 2, 1, 0, ie, arr, bss, 0, 2, p52b, p56b),
            (1, 2, 1, rec, ie, 0, bss, 0, 2, p52b, p56b),
            (1, 2, 1, rec, ie, arr, 0, 0, 2, p52b, p56b),
            (1, 2, 1, rec, 0, arr, bss, 0, 2, p52b, p56b),
            (1, 2, 1, rec, ie, arr, bss, 0, 2, 0, p56b),
            (1, 2, 1, rec, ie, arr, bss, 0, 2, p52b, p56b),
            (1, 2, 8, rec, 0, arr, bss, 0, 1, p52b, p56b),
            (1, 2, 8, rec, ie, arr, bss, 0, 1, p52b, 0),
            (1, 2, 8, rec, ie, arr, bss, 0, 1, p52b, p56b),
            (1, 2, 9, rec, 0, arr, bss, 0, 2, p52b, p56b),
            (1, 2, 9, rec, ie, arr, bss, 0, 2, 0, p56b),
            (1, 2, 9, rec, ie, arr, bss, 0, 2, p52b, 0),
            (1, 2, 9, rec, ie, arr, bss, 0, 2, p52b, p56b),
            (1, 2, 16, rec, 0, arr, bss, 0, 2, p52b, p56b),
            (1, 2, 16, rec, ie, arr, bss, 0, 2, 0, p56b),
            (1, 2, 16, rec, ie, arr, bss, 0, 2, p52b, p56b),
            (1, 2, 24, rec, 0, arr, bss, 0, 2, p52b, p56b),
            (1, 2, 24, rec, ie, arr, bss, 0, 2, 0, p56b),
            (1, 2, 24, rec, ie, arr, bss, 0, 2, p52b, 0),
            (1, 2, 24, rec, ie, arr, bss, 0, 2, p52b, p56b),
            (1, 2, 2, rec, ie, arr, bss, 0, 2, p52b, p56b),
            (1, 2, 99, rec, ie, arr, bss, 0, 2, p52b, p56b),
        ):
            yield case((tp, rptr, iptr), [
                *base, (arena + 0x844, pack("<I", 0x7777)),
                (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                (ic + 489, bytes([st])),
                (arena + 0x3488, pack("<I", arrp)),
                (arena + 0x3484, pack("<H", fnum)),
                (arena + 0x348c, pack("<H", snum)),
                (arr, pack("<I", bp)),
                (bss + 4, b"\x01\x02\x03\x04\x05\x06"),
                (bss + 10, b"SORTSSID"), (bss + 42, bytes([8, 6, 1, 200, 3])),
                (bss + 52, pack("<II", p52, p56)),
                (p52b, bytes(range(62))), (p56b, bytes(range(100, 113))),
            ])
        return
    if name == "net80211_funcs_init":
        for cret in (0, arena + 0x1200):
            yield case((), [*base, (w29.RET_MAP["esp_net80211_rom_version_get"], pack("<I", arena + 0x1000)),
                            (w29.RET_MAP["osi_calloc"], pack("<I", cret))])
        return
    if name == "esp_wifi_config_80211_tx":
        cfg, vap, chm = arena + 0x1000, arena + 0x1200, arena + 0x1400
        for init, ptr, ifx, mode, rate, b8, b9, has_v, band, v340, lr, bw0, bw1, bw50, bw51, chm81 in (
            (0, cfg, 0, 0, 0, 0, 0, 1, 1, 3, 1, 2, 2, 2, 2, 1),
            (1, 0, 0, 0, 0, 0, 0, 1, 1, 3, 1, 2, 2, 2, 2, 1),
            (1, cfg, 2, 0, 0, 0, 0, 1, 1, 3, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 0, 43, 0, 0, 1, 1, 3, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 8, 10, 0, 0, 1, 1, 3, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 0, 10, 0, 0, 0, 1, 3, 1, 2, 2, 2, 2, 1),
            (1, cfg, 1, 0, 10, 0, 0, 0, 1, 3, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 1, 10, 0, 0, 1, 1, 4, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 0, 41, 0, 0, 1, 1, 4, 0, 2, 2, 2, 2, 1),
            (1, cfg, 0, 0, 41, 0, 0, 1, 1, 3, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 0, 10, 0, 0, 1, 1, 3, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 1, 10, 0, 0, 1, 1, 2, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 3, 10, 0, 0, 1, 1, 2, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 3, 10, 0, 0, 1, 1, 3, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 1, 20, 0, 0, 1, 1, 2, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 4, 10, 0, 0, 1, 1, 3, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 4, 20, 0, 0, 1, 1, 3, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 6, 20, 0, 0, 1, 1, 3, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 1, 10, 0, 0, 1, 2, 5, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 4, 20, 0, 0, 1, 2, 5, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 3, 5, 0, 0, 1, 2, 4, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 3, 10, 0, 0, 1, 2, 4, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 4, 10, 0, 0, 1, 2, 4, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 4, 20, 0, 0, 1, 2, 4, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 2, 10, 0, 0, 1, 2, 4, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 2, 10, 0, 0, 1, 3, 4, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 5, 20, 0, 0, 1, 1, 3, 1, 1, 2, 2, 2, 1),
            (1, cfg, 0, 5, 20, 0, 0, 1, 1, 3, 1, 2, 2, 2, 2, 0),
            (1, cfg, 1, 5, 20, 0, 0, 1, 1, 3, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 5, 20, 0, 0, 1, 2, 4, 1, 2, 2, 1, 2, 1),
            (1, cfg, 1, 5, 20, 0, 0, 1, 2, 4, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 6, 20, 0, 0, 1, 2, 4, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 6, 20, 1, 0, 1, 2, 4, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 6, 28, 1, 0, 1, 2, 4, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 6, 25, 1, 1, 1, 2, 4, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 6, 30, 0, 1, 1, 2, 4, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 6, 18, 0, 1, 1, 2, 4, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 6, 22, 0, 1, 1, 2, 4, 1, 2, 2, 2, 2, 1),
            (1, cfg, 0, 6, 16, 0, 1, 1, 2, 4, 1, 2, 2, 2, 2, 1),
        ):
            yield case((ifx, ptr), [
                *base, (cfg, pack("<IIBB", mode, rate, b8, b9)),
                (w29.RET_MAP["wifi_init_completed"], pack("<I", init)),
                (ic + 16, pack("<I", vap if has_v else 0)),
                (ic + 20, pack("<I", vap if has_v else 0)),
                (vap + 340, bytes([v340])),
                (w29.RET_MAP["chm_get_current_band"], pack("<I", band)),
                (nvs + 1, bytes([lr])), (nvs + 157, bytes([bw0])),
                (nvs + 1019, bytes([bw1])), (nvs + 1183, bytes([bw50])),
                (nvs + 1334, bytes([bw51])),
                (arena + 0x828, pack("<I", chm)), (chm + 81, bytes([chm81])),
            ])
        # tx-path-fix: boundary cases for every range check (rate 40/42 against the LR window,
        # type 7, phy 1/2/5 against the band-1 phymode rule, rate 15/16 around the HT split,
        # band-2 type-3 rates 7/8/15/16, ERSU and DCM rate edges), cfg[10] set while the DCM
        # flag cfg[9] is clear, distinct g_ic+16/+20 interface pointers, and per-interface
        # bandwidth bytes that differ (nvs+1182/+1184 set unlike nvs+1183).
        V = 1
        for ifx, mode, rate, b8, b9, b10, v16, v20, band, v340, lr, bw0, bw1, bw50, bw51 in (
            (0, 0, 42, 0, 0, 0, V, V, 1, 3, 1, 2, 2, 2, 2),
            (0, 0, 42, 0, 0, 0, V, V, 1, 3, 0, 2, 2, 2, 2),
            (0, 0, 40, 0, 0, 0, V, V, 1, 3, 0, 2, 2, 2, 2),
            (0, 7, 20, 0, 0, 0, V, V, 1, 5, 1, 2, 2, 2, 2),
            (0, 6, 20, 0, 0, 0, V, V, 1, 5, 1, 2, 2, 2, 2),
            (0, 4, 20, 0, 0, 0, V, V, 1, 2, 1, 2, 2, 2, 2),
            (0, 2, 10, 0, 0, 0, V, V, 1, 1, 1, 2, 2, 2, 2),
            (0, 2, 20, 0, 0, 0, V, V, 1, 1, 1, 2, 2, 2, 2),
            (0, 1, 15, 0, 0, 0, V, V, 1, 1, 1, 2, 2, 2, 2),
            (0, 1, 16, 0, 0, 0, V, V, 1, 1, 1, 2, 2, 2, 2),
            (0, 4, 15, 0, 0, 0, V, V, 1, 5, 1, 2, 2, 2, 2),
            (0, 4, 16, 0, 0, 0, V, V, 1, 5, 1, 2, 2, 2, 2),
            (0, 2, 10, 0, 0, 0, V, V, 2, 5, 1, 2, 2, 2, 2),
            (0, 3, 10, 0, 0, 0, V, V, 2, 5, 1, 2, 2, 2, 2),
            (0, 3, 7, 0, 0, 0, V, V, 2, 5, 1, 2, 2, 2, 2),
            (0, 3, 8, 0, 0, 0, V, V, 2, 5, 1, 2, 2, 2, 2),
            (0, 3, 15, 0, 0, 0, V, V, 2, 5, 1, 2, 2, 2, 2),
            (0, 3, 16, 0, 0, 0, V, V, 2, 5, 1, 2, 2, 2, 2),
            (0, 4, 15, 0, 0, 0, V, V, 2, 4, 1, 2, 2, 2, 2),
            (0, 4, 16, 0, 0, 0, V, V, 2, 4, 1, 2, 2, 2, 2),
            (0, 0, 10, 0, 0, 0, V, 0, 1, 3, 1, 2, 2, 2, 2),
            (1, 0, 10, 0, 0, 0, 0, V, 1, 3, 1, 2, 2, 2, 2),
            (1, 5, 20, 0, 0, 0, V, V, 1, 5, 1, 1, 2, 1, 1),
            (1, 5, 20, 0, 0, 0, V, V, 2, 4, 1, 1, 1, 1, 2),
            (0, 5, 20, 0, 0, 0, V, V, 2, 4, 1, 1, 1, 2, 1),
            (0, 5, 20, 0, 0, 0, V, V, 2, 4, 1, 2, 2, 1, 2),
            *((0, 6, r, 1, 0, 0, V, V, 2, 4, 1, 2, 2, 2, 2) for r in (18, 19, 23, 24, 26, 27)),
            *((0, 6, r, 0, 1, 0, V, V, 2, 4, 1, 2, 2, 2, 2) for r in (16, 19, 20, 21, 23, 24, 26, 28, 29)),
            (0, 6, 18, 0, 0, 1, V, V, 2, 4, 1, 2, 2, 2, 2),
        ):
            yield case((ifx, cfg), [
                *base, (cfg, pack("<IIBBB", mode, rate, b8, b9, b10)),
                (w29.RET_MAP["wifi_init_completed"], pack("<I", 1)),
                (ic + 16, pack("<I", vap if v16 else 0)),
                (ic + 20, pack("<I", vap if v20 else 0)),
                (vap + 340, bytes([v340])),
                (w29.RET_MAP["chm_get_current_band"], pack("<I", band)),
                (nvs + 1, bytes([lr])), (nvs + 157, bytes([bw0])),
                (nvs + 1019, bytes([bw1])), (nvs + 1182, bytes([bw50 ^ 3, bw50, bw50 ^ 3])),
                (nvs + 1334, bytes([bw51])),
                (arena + 0x828, pack("<I", chm)), (chm + 81, bytes([1])),
            ])
        return
    return FALLTHROUGH
