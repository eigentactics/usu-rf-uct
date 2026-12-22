# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave30', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave30_callbacks as w30
    from cases import NVS_PTR as nvs_ptr
    misc = arena + 0x2e00
    osi = arena + 0x3900
    cmd = arena + 0x1000
    buf = arena + 0x1200
    buf2 = arena + 0x1400
    def _cb(cb_name):
        return w30.CALLBACK_BASE + w30.STUB_STRIDE * w30.CALLBACKS.index(cb_name)
    base = [
        (arena + 0x840, pack("<I", osi)),
        (arena + 0x84c, pack("<I", misc)),
        (osi + 4, pack("<I", _cb("osi_cb_4"))),
        (osi + 60, pack("<I", _cb("osi_sem_take"))),
        (osi + 64, pack("<I", _cb("osi_sem_give"))),
        (osi + 68, pack("<I", _cb("osi_sem_create"))),
        (osi + 84, pack("<I", _cb("osi_lock"))),
        (osi + 88, pack("<I", _cb("osi_unlock"))),
        (osi + 164, pack("<I", _cb("osi_cb_164"))),
        (osi + 176, pack("<I", _cb("osi_free"))),
        (osi + 188, pack("<I", _cb("osi_rand"))),
        (osi + 200, pack("<I", _cb("osi_cb_200"))),
        (osi + 204, pack("<I", _cb("osi_cb_204"))),
        (osi + 208, pack("<I", _cb("osi_cb_208"))),
        (osi + 212, pack("<I", _cb("osi_cb_212"))),
        (osi + 220, pack("<I", _cb("osi_cb_220"))),
        (osi + 224, pack("<I", _cb("osi_timer_arm"))),
        (osi + 228, pack("<I", _cb("osi_timer_disarm"))),
        (osi + 232, pack("<I", _cb("osi_timer_done"))),
        (osi + 236, pack("<I", _cb("osi_timer_setfn"))),
        (osi + 244, pack("<I", _cb("osi_cb_244"))),
        (osi + 248, pack("<I", _cb("osi_cb_248"))),
        (osi + 252, pack("<I", _cb("osi_cb_252"))),
        (osi + 256, pack("<I", _cb("osi_cb_256"))),
        (osi + 260, pack("<I", _cb("osi_cb_260"))),
        (osi + 316, pack("<I", _cb("osi_cb_316"))),
        (osi + 360, pack("<I", _cb("osi_malloc"))),
        (osi + 392, pack("<I", _cb("osi_cb_392"))),
        (osi + 396, pack("<I", _cb("osi_cb_396"))),
        (arena + 0x3604, pack("<I", buf2)),
        (arena + 0x844, pack("<I", 0x7777)),
    ]
    # 1. Pure void-arg functions (trivial or global read/write)
    if name in ("wifi_crypto_deinit", "wifi_sta_disconnect", "adc2_wifi_acquire",
                "adc2_wifi_release", "sta_set_rmac_restart", "wifi_hmac_deinit",
                "wifi_lmac_deinit", "chip_post_deinit", "chip_enable", "chip_disable",
                "wifi_reset_mac", "ieee80211_ioctl_init", "ieee80211_ioctl_deinit"):
        for v in (0, 1, 0x12345678):
            yield case((), [
                *base,
                (arena + 0x3494, pack("<I", v)),
                (w30.RET_MAP["ic_get_pp_hdl"], pack("<I", v)),
            ])
        return
    if name in ("wifi_wpa2_is_started", "wifi_wps_is_started"):
        slot = arena + (0x3498 if name == "wifi_wpa2_is_started" else 0x349c)
        for v in (0, 1, 0x42):
            yield case((), [*base, (slot, bytes([v]))])
        return
    if name == "config_get_wifi_task_stack_size":
        for v in (0, 4096, 6656):
            yield case((), [*base, (arena + 0x3740 + 100, pack("<I", v))])
        return
    if name == "config_is_cache_tx_buf_enabled":
        for v in (0, 1, 2, 3, 6):
            yield case((), [*base, (arena + 0x3740 + 64, pack("<I", v))])
        return
    if name == "wifi_softap_max_support_num":
        for v in (0, 1, 2, 5, 16, 17, 20):
            yield case((), [*base, (arena + 0x3740 + 80, pack("<I", v))])
        return
    if name == "current_task_is_wifi_task":
        for h1, h2 in ((0x1111, 0x1111), (0x1111, 0x2222), (0, 0)):
            yield case((), [*base, (arena + 0x3494, pack("<I", h1)), (w30.RET_MAP["osi_cb_164"], pack("<I", h2))])
        return
    if name == "wifi_ant_to_ant_type":
        for v in (0, 1, 2, 3, 0xffffffff):
            yield case((v,), base)
        return
    if name == "cipher_map_net80211_to_public_cipher":
        for v in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 99):
            yield case((v,), base)
        return
    if name == "map_wifi_config_sae_pwe_to_supp":
        for v in (0, 1, 2, 3, 4, 99):
            yield case((v,), base)
        return
    if name == "wifi_ioctl_ht2040_get":
        for w in (0, 1, 2, 3, 0xff):
            yield case((buf,), [*base, (ic + 0x23c, pack("<I", w)), (buf, b"\xaa")])
        return
    if name == "wifi_get_rand_macaddr":
        for init_b in (0x00, 0x01, 0xff):
            yield case((buf,), [*base, (buf, bytes([init_b] * 6))])
        return
    if name == "wifi_set_wps_start_flag":
        for flg, ret in ((0, 0), (1, 0), (1, 0x102)):
            yield case((flg,), [*base, (w30.RET_MAP["esp_wifi_ipc_internal"], pack("<I", ret))])
        return
    if name == "scan_done_restore_mac_wrapper":
        for cb in (0, _cb("rmac_orig_scan_cb")):
            yield case((0x1122, 0x3344), [*base, (arena + 0x3404, pack("<I", cb))])
        return
    if name == "esp_wifi_internal_set_baw":
        for a0, a1 in ((0, 0), (6, 16), (32, 8)):
            yield case((a0, a1), base)
        return
    if name == "ieee80211_set_phy_2nd_chan":
        vap = arena + 0x1600
        for ch in (0, 1, 2, 3):
            yield case((ch,), [*base, (ic + 20, pack("<I", vap))])
        return
    if name == "wifi_pmk_is_valid":
        for pmk in (b"\xff" * 32, b"\x00" * 32, b"\xff" * 31 + b"\xfe"):
            yield case((buf,), [*base, (buf, pmk)])
        return
    if name == "is_valid_sta_mac":
        for mac in (
            b"\x00\x00\x00\x00\x00\x00",
            b"\xff\xff\xff\xff\xff\xff",
            b"\x01\x02\x03\x04\x05\x06",
            b"\x02\x02\x03\x04\x05\x06",
            b"\xff\x00\x00\x00\x00\x00",
            b"\x00\x00\x00\x00\x00\x01",
        ):
            yield case((buf,), [*base, (buf, mac)])
        return
    # 2. Simple void *cmd ioctl / progress / process wrappers
    if name in ("wifi_set_partial_ru_max_txpwr_process", "wifi_mesh_map_deauth_progress",
                "wifi_wps_start", "wifi_wps_stop",
                "wifi_deinit_process", "wifi_mesh_sta_disassoc_progress",
                "wifi_crypto_init", "wifi_csi_set_config",
                "wifi_ftm_start_initiator_process", "wifi_update_listen_interval_process",
                "wifi_action_tx_process", "wifi_roc_process",
                "wifi_set_event_mask", "wifi_set_rssi_threshold",
                "wifi_coex_pwr_process", "wifi_set_csi",
                "wifi_mesh_parent_candidate_clear_progress",
                "wifi_on_coex_schm_phase_process", "wifi_sample_beacon_process",
                "wifi_update_tsf_tick_interval_process",
                "wifi_set_promis_ctrl_filter_process", "wifi_set_promis_filter_process",
                "wifi_configure_wake_interval_process", "wifi_register_mgmt_frame",
                "wifi_set_max_tpw", "wifi_set_ps_process",
                "wifi_set_vnd_ie_cb_process", "wifi_set_vnd_ie_cb_with_ret_process",
                "wifi_restore_process", "wifi_tbtt_quick_wake_configure_process",
                "wifi_set_appie_process"):
        for b8, b9, w12, w20, ret in (
            (0, 0, 0, 0, 0),
            (1, 2, 0x1234, 0x5678, 0x102),
            (0x80, 3, buf, buf2, 0),
        ):
            writes = [*base, (cmd, pack("<IIBBHII", 0, 0, b8, b9, 0, w12, 0) + pack("<I", w20))]
            for slot in w30.RET_MAP.values():
                writes.append((slot, pack("<I", ret)))
            yield case((cmd,), writes)
        return
    if name == "wifi_force_wakeup_process":
        for b8, r1, r2 in ((0, 0, 0), (0, 0, 0x101), (1, 0, 0), (1, 0x102, 0)):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([b8])),
                (w30.RET_MAP["pm_wake_up"], pack("<I", r1)),
                (w30.RET_MAP["pm_wake_done"], pack("<I", r2)),
            ])
        return
    if name == "wifi_offchan_cancel_process":
        for b8, trig in ((0, 0), (1, 0), (1, 1)):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([b8])),
                (w30.RET_MAP["offchan_trigger_in_progress"], pack("<I", trig)),
            ])
        return
    if name == "wifi_configure_wake_window_process":
        for b8, w20 in ((0, buf), (1, buf2)):
            yield case((cmd,), [*base, (cmd + 8, bytes([b8])), (cmd + 20, pack("<I", w20))])
        return
    if name == "wifi_get_bw_process":
        for b8, outp in ((0, 0), (0, buf), (1, 0), (1, buf)):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([b8])), (cmd + 12, pack("<I", outp)),
                (nvs + 157, b"\x01"), (nvs + 1019, b"\x02"),
            ])
        return
    if name == "wifi_on_coex_start_process":
        for mode in (0, 1, 2, 3):
            yield case((cmd,), [*base, (nvs, bytes([mode]))])
        return
    if name == "wifi_set_rxcb_process":
        for b8 in (0, 1, 2):
            yield case((cmd,), [*base, (cmd + 8, bytes([b8])), (cmd + 12, pack("<I", 0x1234))])
        return
    if name == "wifi_set_wps_cb_process":
        for old_cb, new_cb in ((0, 0x1234), (0x5678, 0), (0x5678, 0x9abc)):
            yield case((cmd,), [*base, (ic + 444, pack("<I", old_cb)), (cmd + 12, pack("<I", new_cb))])
        return
    if name == "wifi_set_wps_type_process":
        for b8 in (0, 8, 9, 255):
            yield case((cmd,), [*base, (cmd + 8, bytes([b8]))])
        return
    if name == "wifi_set_wps_status_process":
        for b8 in (0, 3, 4, 255):
            yield case((cmd,), [*base, (cmd + 8, bytes([b8]))])
        return
    if name in ("wifi_wpa2_ent_enable_process", "wifi_wpa2_ent_disable_process"):
        for w12, fn_p, arg_v, ret in (
            (0, 0, 0, 0),
            (buf, 0, 0x11, 0),
            (buf, _cb("wpa2_cb"), 0x22, 0),
            (buf, _cb("wpa2_cb"), 0x33, 0x101),
        ):
            yield case((cmd,), [
                *base, (cmd + 12, pack("<I", w12)),
                (buf, pack("<II", fn_p, arg_v)),
                (w30.RET_MAP["wpa2_cb"], pack("<I", ret)),
            ])
        return
    if name == "wifi_get_partial_ru_max_txpwr_process":
        for ptr, b8, w12 in ((0, 0, 0), (cmd, 0, 0), (cmd, 1, 0), (cmd, 1, buf)):
            yield case((ptr,), [*base, (cmd + 8, bytes([b8])), (cmd + 12, pack("<I", w12))])
        return
    if name in ("wifi_mesh_ie_deinit_progress", "wifi_mesh_parent_monitor_set_progress",
                "wifi_mesh_parent_monitor_get_progress", "wifi_mesh_parent_candidate_get_progress",
                "wifi_mesh_rssi_threshold_set_progress", "wifi_mesh_rssi_threshold_get_progress",
                "wifi_mesh_ie_crypto_funcs_set_progress", "wifi_mesh_switch_channel_progress"):
        for ptr, b8, b9, w12, ret in (
            (0, 0, 0, 0, 0),
            (cmd, 6, 1, buf, 0),
            (cmd, 11, 2, buf2, 0x101),
        ):
            writes = [*base, (cmd + 8, bytes([b8, b9])), (cmd + 12, pack("<I", w12))]
            for slot in w30.RET_MAP.values():
                writes.append((slot, pack("<I", ret)))
            yield case((ptr,), writes)
        return
    if name in ("wifi_mesh_ie_get_progress", "wifi_mesh_ie_set_progress",
                "wifi_mesh_assoc_expire_set_progress", "wifi_mesh_router_bssid_set_progress",
                "wifi_mesh_router_bssid_get_progress"):
        for ptr, w12, w20, ret in (
            (0, 0, 0, 0),
            (cmd, 0, buf2, 0),
            (cmd, buf, buf2, 0),
            (cmd, buf, buf2, 0x101),
        ):
            writes = [
                *base, (cmd + 12, pack("<I", w12)), (cmd + 20, pack("<I", w20)),
                (buf, b"\x11\x22\x33\x44\x55\x66"),
                (arena + 0x3484, b"\xaa\xbb\xcc\xdd\xee\xff"),
            ]
            for slot in w30.RET_MAP.values():
                writes.append((slot, pack("<I", ret)))
            yield case((ptr,), writes)
        return
    if name == "wifi_mesh_root_conflicts_set_progress":
        for ptr, b8 in ((0, 0), (cmd, 0), (cmd, 1), (cmd, 5)):
            yield case((ptr,), [*base, (cmd + 8, bytes([b8]))])
        return
    if name == "wifi_mesh_ie_init_progress":
        for ptr, b8, r1, r2 in ((0, 0, 0, 0), (cmd, 0, 0, 0), (cmd, 1, 0, 0x101), (cmd, 1, 0x102, 0)):
            yield case((ptr,), [
                *base, (cmd + 8, bytes([b8])), (cmd + 12, pack("<I", buf)), (cmd + 20, pack("<I", buf2)),
                (w30.RET_MAP["ieee80211_mesh_quick_init"], pack("<I", r1)),
                (w30.RET_MAP["esf_buf_setup_for_mesh"], pack("<I", r2)),
            ])
        return
    if name == "wifi_mesh_parent_candidate_set_progress":
        for ptr, w12, w20 in ((0, 0, 0), (cmd, 0, 0), (cmd, buf, 0), (cmd, buf, buf2)):
            yield case((ptr,), [
                *base, (cmd + 12, pack("<I", w12)), (cmd + 20, pack("<I", w20)),
                (buf2, pack("<II", 0x11223344, 0x55667788)),
            ])
        return
    if name in ("wifi_mesh_roots_ie_get_progress", "wifi_mesh_roots_ie_set_progress"):
        for ptr, w12, b0, b1, p4, ret in (
            (0, 0, 0, 0, 0, 0),
            (cmd, 0, 0, 0, 0, 0),
            (cmd, buf, 10 << 1, 1, buf2, 0),
            (cmd, buf, 2 << 1, 1, 0, 0),
            (cmd, buf, 2 << 1, 0, buf2, 0),
            (cmd, buf, 2 << 1, 1, buf2, 0),
            (cmd, buf, 3 << 1, 5, buf2, 0x101),
        ):
            writes = [*base, (cmd + 12, pack("<I", w12)), (buf, pack("<BBHI", b0, b1, 0, p4))]
            for slot in w30.RET_MAP.values():
                writes.append((slot, pack("<I", ret)))
            yield case((ptr,), writes)
        return
    if name == "wifi_mesh_is_roots_found_progress":
        for ptr, fn_p, ret in (
            (0, 0, 0),
            (cmd, 0, 0),
            (cmd, _cb("mesh_cb_48"), 0),
            (cmd, _cb("mesh_cb_48"), 3),
        ):
            yield case((ptr,), [
                *base, (cmd + 12, pack("<I", buf)),
                (arena + 0x3b00 + 48, pack("<I", fn_p)),
                (w30.RET_MAP["mesh_cb_48"], pack("<I", ret)),
            ])
        return
    if name == "wifi_mesh_ps_duty_cycle_get_process":
        for ic116, fn_p, ptr, ret in (
            (0, 0, cmd, 0),
            (1, 0, cmd, 0),
            (1, _cb("mesh_cb_152"), 0, 0),
            (1, _cb("mesh_cb_152"), cmd, 0),
            (1, _cb("mesh_cb_152"), cmd, 0x101),
        ):
            yield case((ptr,), [
                *base, (ic + 116, pack("<I", ic116)),
                (arena + 0x3b00 + 152, pack("<I", fn_p)),
                (cmd + 12, pack("<I", buf)), (cmd + 20, pack("<I", buf2)),
                (w30.RET_MAP["mesh_cb_152"], pack("<I", ret)),
            ])
        return
    if name == "wifi_mesh_ps_duty_ext_get_process":
        for ic116, fn_p, ptr, w12, ret in (
            (0, 0, cmd, buf, 0),
            (1, 0, cmd, buf, 0),
            (1, _cb("mesh_cb_164"), 0, buf, 0),
            (1, _cb("mesh_cb_164"), cmd, 0, 0),
            (1, _cb("mesh_cb_164"), cmd, buf, 0),
            (1, _cb("mesh_cb_164"), cmd, buf, 0x101),
        ):
            yield case((ptr,), [
                *base, (ic + 116, pack("<I", ic116)),
                (arena + 0x3b00 + 164, pack("<I", fn_p)),
                (cmd + 12, pack("<I", w12)),
                (w30.RET_MAP["mesh_cb_164"], pack("<I", ret)),
            ])
        return
    if name == "wifi_mesh_act_duty_signaling_process":
        for ic116, ic16, ptr in (
            (0, 0, cmd),
            (1, 0, cmd),
            (1, 1, 0),
            (1, 1, cmd),
        ):
            yield case((ptr,), [
                *base, (ic + 116, pack("<I", ic116)), (ic + 16, pack("<I", ic16)),
                (cmd + 10, b"\x05"), (cmd + 12, pack("<I", buf)),
            ])
        return
    # --- Wave 30b (49 functions 61..200 B) ---
    vap, bss, n80211_tbl = arena + 0x1600, arena + 0x1a00, arena + 0x3000
    if name in ("wifi_get_channel_process", "wifi_get_home_channel_process"):
        cb_k = "chm_get_current_channel" if name == "wifi_get_channel_process" else "chm_get_home_channel"
        for w12, w20 in ((0, buf2), (buf, 0), (buf, buf2)):
            yield case((cmd,), [
                *base, (cmd + 12, pack("<I", w12)), (cmd + 20, pack("<I", w20)),
                (vap, bytes([6, 1])), (w30.RET_MAP[cb_k], pack("<I", vap)),
            ])
        return
    if name == "wifi_get_macaddr":
        for ifx, outp in ((0, 0), (0, buf), (1, 0), (1, buf), (2, buf)):
            yield case((ifx, outp), [
                *base, (ic + 0x208, b"\x11\x22\x33\x44\x55\x66"),
                (ic + 0x20e, b"\xaa\xbb\xcc\xdd\xee\xff"),
            ])
        return
    if name == "wifi_mesh_ps_duty_cycle_set_process":
        for ic116, fn_p, ptr, ret in (
            (0, 0, cmd, 0), (1, 0, cmd, 0), (1, _cb("mesh_cb_156"), 0, 0),
            (1, _cb("mesh_cb_156"), cmd, 0), (1, _cb("mesh_cb_156"), cmd, 0x101),
        ):
            yield case((ptr,), [
                *base, (ic + 116, pack("<I", ic116)),
                (arena + 0x3b00 + 156, pack("<I", fn_p)),
                (cmd + 8, bytes([1, 0, 2, 0])), (cmd + 12, pack("<I", 0x123)), (cmd + 20, pack("<I", 0x456)),
                (w30.RET_MAP["mesh_cb_156"], pack("<I", ret)),
            ])
        return
    if name == "wifi_softap_set_obss_overlap_process":
        for has_v, b672, hret in ((0, 0, 0), (1, 0, 0), (1, 1, 0), (1, 1, 1)):
            yield case((3,), [
                *base, (ic + 20, pack("<I", vap if has_v else 0)), (ic + 672, bytes([b672])),
                (w30.RET_MAP["hostap_ht_operation_update"], pack("<I", hret)),
            ])
        return
    if name == "wifi_set_home_channel_process":
        for ok in (0, 1):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([6, 1])),
                (w30.RET_MAP["wifi_check_chan_param"], pack("<I", ok)),
            ])
        return
    if name == "wifi_txq_empty":
        for r in (0, 1):
            yield case((), [*base, (w30.RET_MAP["ic_txq_empty"], pack("<I", r))])
        return
    if name == "ieee80211_sta_scan":
        for has_v, ret in ((0, 0), (1, 0), (1, 0x102)):
            yield case((buf, 1), [
                *base, (ic + 16, pack("<I", vap if has_v else 0)),
                (arena + 0x3648, pack("<H", 7)),
                (w30.RET_MAP["cnx_sta_scan_cmd"], pack("<I", ret)),
            ])
        return
    if name == "wifi_restart_process":
        for mode, cb_p in ((0, 0), (1, 0), (2, 0), (2, _cb("n80211_cb_204")), (3, _cb("n80211_cb_204"))):
            yield case((cmd,), [
                *base, (nvs, bytes([mode])),
                (arena + 0x848, pack("<I", n80211_tbl)),
                (n80211_tbl + 204, pack("<I", cb_p)),
            ])
        return
    if name in ("wifi_stop_sw_txq", "wifi_sta_set_random_macaddr"):
        yield case((), base)
        return
    if name == "wpa_crypto_funcs_init":
        for ptr in (0, buf):
            yield case((ptr,), [*base, (buf, bytes(range(52)))])
        return
    if name == "wifi_hmac_init":
        for r in (0, 0x101):
            yield case((), [*base, (w30.RET_MAP["ieee80211_ifattach"], pack("<I", r))])
        return
    if name == "wifi_mesh_ie_crypto_key_set_progress":
        for ptr, w12, ln in ((0, 0, 0), (cmd, 0, 0), (cmd, buf, 16)):
            yield case((ptr,), [
                *base, (cmd + 10, bytes([ln])), (cmd + 12, pack("<I", w12)),
                (buf, bytes(range(16))),
            ])
        return
    if name == "wifi_check_and_handle_rmac_timer_pending":
        for pend in (0, 1):
            yield case((), [
                *base, (ic + 755, bytes([pend])), (ic + 750, b"\x11\x22\x33\x44\x55"),
                (arena + 0x3740 + 98, b"\x04"),
            ])
        return
    if name == "wifi_set_phy_2nd_chan_process":
        for valid, cur, ch, sret in ((0, 1, 2, 0), (1, 2, 2, 0), (1, 1, 2, 1)):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([ch])), (nvs + 1020, bytes([cur])),
                (w30.RET_MAP["ieee80211_phy_2nd_chan_is_valid"], pack("<I", valid)),
                (w30.RET_MAP["ieee80211_set_phy_2nd_chan"], pack("<I", sret)),
            ])
        return
    if name == "wifi_ant_config_check":
        for w0, w4, w8 in ((3, 0, 0), (0, 0, 3), (0, 2, 0), (2, 0, 2), (1, 1, 1), (1, 0, 2)):
            yield case((buf,), [*base, (buf, pack("<III", w0, w4, w8))])
        return
    if name == "wifi_get_country":
        for outp, cc in ((0, b"US \x00"), (buf, b"US \x00"), (buf, b"USI\x00"), (buf, b"USJ\x00"), (buf, b"USO\x00"), (buf, b"USX\x00"), (buf, b"US!\x00")):
            yield case((cmd,), [
                *base, (cmd + 12, pack("<I", outp)),
                (vap, cc + b"\x01\x0b\x14\x00\x00\x00\x00\x00"),
                (w30.RET_MAP["ieee80211_regdomain_get_country"], pack("<I", vap)),
            ])
        return
    if name == "wifi_get_scan_params_process":
        for has_v in (0, 1):
            yield case((cmd,), [
                *base, (ic + 16, pack("<I", vap if has_v else 0)), (cmd + 20, pack("<I", buf)),
                (arena + 0x3680, pack("<IIIBBH", 1, 2, 3, 4, 0, 5)),
            ])
        return
    if name == "wifi_mesh_sta_disassoc":
        for has_v, b228, b232 in ((0, 0, 0), (1, bss, 0), (1, 0, bss)):
            yield case((cmd,), [
                *base, (ic + 16, pack("<I", vap if has_v else 0)),
                (vap + 228, pack("<I", b228)), (vap + 232, pack("<I", b232)),
            ])
        return
    if name == "ieee80211_protocol_attach":
        for ptr, ic16, bw, mode in ((0, 0, 1, 3), (vap, vap, 1, 3), (vap, vap, 1, 2), (vap, buf, 2, 1)):
            yield case((ptr, bw, mode), [*base, (ic + 16, pack("<I", ic16))])
        return
    if name == "wifi_deinit":
        for rmac in (0, 1):
            yield case((), [*base, (arena + 0x3490, bytes([rmac])), (ic + 489, b"\x02"), (ic + 755, b"\x01")])
        return
    if name == "wifi_set_auto_connect_process":
        for mode, cur, req, ic533, sret, cret in (
            (2, 0, 1, 0, 0, 0), (1, 1, 1, 0, 0, 0), (1, 0, 1, 0, 0x101, 0),
            (1, 0, 1, 1, 0, 0), (3, 1, 0, 0, 0, 0x102),
        ):
            yield case((cmd,), [
                *base, (nvs, bytes([mode])), (nvs + 145, bytes([cur])),
                (cmd + 8, bytes([req])), (ic + 533, bytes([ic533])),
                (w30.RET_MAP["wifi_nvs_get"], pack("<I", nvs)),
                (w30.RET_MAP["wifi_nvs_set"], pack("<I", sret)),
                (w30.RET_MAP["wifi_nvs_commit"], pack("<I", cret)),
            ])
        return
    if name == "wifi_ioctl_ht2040_set":
        for v in (0, 1):
            yield case((buf,), [*base, (buf, bytes([v])), (ic + 572, pack("<I", 0x10 | (1 - v)))])
        return
    if name == "wifi_internal_ioctl_process":
        for w20, w12, f1, f2 in (
            (0, 1, _cb("ioctl_cb_1"), _cb("ioctl_cb_2")),
            (buf, 5, _cb("ioctl_cb_1"), _cb("ioctl_cb_2")),
            (buf, 0, _cb("ioctl_cb_1"), _cb("ioctl_cb_2")),
            (buf, 1, 0, _cb("ioctl_cb_2")),
            (buf, 1, _cb("ioctl_cb_1"), _cb("ioctl_cb_2")),
            (buf, 2, _cb("ioctl_cb_1"), _cb("ioctl_cb_2")),
        ):
            yield case((cmd,), [
                *base, (cmd + 12, pack("<I", w12)), (cmd + 20, pack("<I", w20)),
                (arena + 0x34a8, pack("<IIIIII", 1, f1, 2, f2, 3, 0)),
                (w30.RET_MAP["ioctl_cb_1"], pack("<I", 0)),
                (w30.RET_MAP["ioctl_cb_2"], pack("<I", 0x101)),
            ])
        return
    if name == "wifi_disconnect_process":
        for mode, ic116, dret in ((2, 0, 0), (1, 0, 0), (1, 1, 0x101), (3, 1, 0)):
            yield case((cmd,), [
                *base, (nvs, bytes([mode])), (ic + 116, pack("<I", ic116)),
                (w30.RET_MAP["_do_wifi_disconnect"], pack("<I", dret)),
            ])
        return
    if name == "wifi_ipc_process":
        for w12, fn_p, arg_p, arg_sz, b8, ret in (
            (0, 0, 0, 0, 0, 0),
            (buf, 0, 0, 0, 0, 0),
            (buf, _cb("ipc_cb"), 0, 0, 1, 0),
            (buf, _cb("ipc_cb"), 0, 0, 2, 0),
            (buf, _cb("ipc_cb"), buf2, 0, 2, 0),
            (buf, _cb("ipc_cb"), buf2, 16, 2, 0x101),
        ):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([b8])), (cmd + 12, pack("<I", w12)),
                (buf, pack("<III", fn_p, arg_p, arg_sz)),
                (w30.RET_MAP["ipc_cb"], pack("<I", ret)),
            ])
        return
    if name == "wifi_get_tsf_time_process":
        for w20, ifx, mret, mode, ic16, ic20, b228, b758 in (
            (0, 0, 0, 1, 0, 0, 0, 0),
            (buf, 0, 0x3001, 1, 0, 0, 0, 0),  # esp_wifi_get_mode's not-initialised error (value audit)
            (buf, 0, 0, 0, 0, 0, 0, 0),
            (buf, 0, 0, 1, 0, 0, 0, 0),
            (buf, 0, 0, 1, vap, 0, 0, 0),
            (buf, 0, 0, 1, vap, 0, bss, 0),
            (buf, 0, 0, 1, vap, 0, bss, 1),
            (buf, 1, 0, 2, 0, 0, 0, 0),
            (buf, 1, 0, 2, 0, vap, 0, 0),
            (buf, 2, 0, 3, 0, vap, 0, 0),
        ):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([ifx])), (cmd + 20, pack("<I", w20)),
                (w30.RET_MAP["esp_wifi_get_mode"], pack("<I", mret)),
                (w30.RET_MAP["esp_wifi_get_mode_out"], pack("<I", mode)),
                (ic + 16, pack("<I", ic16)), (ic + 20, pack("<I", ic20)),
                (vap + 228, pack("<I", b228)), (bss + 758, bytes([b758])),
            ])
        return
    if name == "wifi_set_log_mod_process":
        for b8, b9, b10 in ((7, 0, 0), (0, 0, 0), (0, 0, 1), (1, 0, 0), (1, 0, 1), (2, 0x05, 0), (2, 0x05, 1)):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([b8, b9, b10])),
                (arena + 0x3620, pack("<6I", 0xff, 0xff, 0xff, 0xff, 0xff, 0xff)),
            ])
        return
    if name == "wifi_stop_old_mode":
        for offc, oldm, newm in ((0, 0, 1), (1, 1, 2), (0, 1, 3), (0, 2, 1), (0, 2, 3), (0, 3, 0)):
            yield case((oldm, newm), [*base, (w30.RET_MAP["offchan_in_progress"], pack("<I", offc))])
        return
    if name in ("wifi_get_protocol_process", "wifi_get_protocols_process"):
        for ifx, outp, mode, lr in (
            (2, buf, 1, 0), (0, 0, 1, 0), (0, buf, 1, 0), (0, buf, 1, 1),
            (0, buf, 2, 0), (0, buf, 2, 1), (0, buf, 3, 0), (0, buf, 3, 1),
            (0, buf, 4, 0), (0, buf, 4, 1), (0, buf, 5, 0), (1, buf, 3, 1),
        ):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([ifx])), (cmd + 12, pack("<I", outp)),
                (nvs + 156, bytes([mode])), (nvs + 1185, bytes([lr])),
                (nvs + 1018, bytes([mode])), (nvs + 1341, bytes([lr])),
            ])
        return
    if name == "wifi_set_promis_process":
        for req, cur in ((0, 0), (0, 1), (1, 0), (1, 1)):
            yield case((cmd,), [*base, (cmd + 8, bytes([req])), (ic + 491, bytes([cur])), (ic + 464, b"\x02")])
        return
    if name == "wifi_mesh_set_beacon_interval_progress":
        for ptr, nret, bi in ((0, nvs, 100), (cmd, 0, 100), (cmd, nvs, 50), (cmd, nvs, 200)):
            yield case((ptr,), [
                *base, (cmd + 12, pack("<I", bi)), (w30.RET_MAP["wifi_nvs_get"], pack("<I", nret)),
            ])
        return
    if name == "wifi_station_save_ap_channel":
        for r1, r2, cret in ((0x101, 0, 0), (0, 0x102, 0), (0, 0, 0)):
            yield case((6,), [
                *base, (nvs + 159, b"\x02"),
                (w30.RET_MAP["wifi_nvs_get"], pack("<I", nvs)),
                (w30.RET_MAP["wifi_nvs_set"], pack("<I", r1)),
                (w30.RET_MAP["wifi_nvs_set2"], pack("<I", r2)),
                (w30.RET_MAP["wifi_nvs_commit"], pack("<I", cret)),
            ])
        return
    if name == "ieee80211_phy_2nd_chan_is_valid":
        for ch, mode, b674, b666, ic16, b228, b172, b171 in (
            (0, 2, 3, 0, 0, 0, 0, 0),
            (1, 1, 3, 0, 0, 0, 0, 0),
            (1, 2, 2, 0, 0, 0, 0, 0),
            (1, 2, 3, 1, 0, 0, 0, 0),
            (1, 2, 3, 0, 0, 0, 0, 0),
            (1, 3, 3, 0, 0, 0, 0, 0),
            (1, 3, 3, 0, vap, 0, 0, 0),
            (2, 3, 3, 0, vap, bss, 1, 6),
            (1, 3, 3, 0, vap, bss, 1, 6),
            (1, 3, 3, 0, vap, bss, 1, 11),
            (1, 3, 3, 0, vap, bss, 2, 6),
            (2, 3, 3, 0, vap, bss, 2, 6),
            (1, 3, 3, 0, vap, bss, 2, 1),
            (1, 3, 3, 0, vap, bss, 0, 6),
            # HT40-above STA BSS: channels 1..9 reject a below request; 10 does not.
            (2, 3, 3, 0, vap, bss, 1, 1),
            (2, 3, 3, 0, vap, bss, 1, 9),
            (2, 3, 3, 0, vap, bss, 1, 10),
            # HT40-below STA BSS: channels 5..13 reject an above request; 4 and 14 do not.
            (1, 3, 3, 0, vap, bss, 2, 4),
            (1, 3, 3, 0, vap, bss, 2, 5),
            (1, 3, 3, 0, vap, bss, 2, 13),
            (1, 3, 3, 0, vap, bss, 2, 14),
        ):
            yield case((ch,), [
                *base, (nvs, bytes([mode])), (nvs + 1011, b"\x06"),
                (ic + 674, bytes([b674])), (ic + 666, bytes([b666])),
                (ic + 16, pack("<I", ic16)), (vap + 228, pack("<I", b228)),
                (bss + 171, bytes([b171, b172])),
                (w30.RET_MAP["wifi_check_chan_param"], pack("<I", 1)),
            ])
        return
    if name == "wifi_set_rmac_timer":
        for hrs in (0, 2):
            yield case((hrs,), base)
        return
    if name == "wifi_set_dynamic_cs_process":
        for ic20, v321, ic491, req in ((0, 0, 1, 1), (vap, 1, 0, 1), (vap, 0, 0, 1), (vap, 0, 0, 0)):
            yield case((cmd,), [
                *base, (ic + 20, pack("<I", ic20)), (vap + 321, bytes([v321])),
                (ic + 491, bytes([ic491])), (cmd + 8, bytes([req])),
            ])
        return
    if name == "wifi_phy_bw_is_valid":
        for ifx, bw, band, mode, pm, ok40 in (
            (2, 1, 1, 1, 3, 1), (0, 0, 1, 1, 3, 1), (0, 1, 1, 2, 3, 1),
            (0, 1, 1, 1, 1, 0), (0, 2, 1, 1, 1, 0), (0, 2, 1, 1, 3, 0),
            (0, 2, 1, 1, 3, 1), (0, 1, 2, 1, 3, 0),
            (1, 1, 1, 1, 3, 1), (1, 1, 1, 2, 3, 1), (1, 1, 2, 2, 3, 1),
        ):
            yield case((ifx, bw, band), [
                *base, (nvs, bytes([mode])),
                (nvs + 156, bytes([pm])), (nvs + 1018, bytes([pm])),
                (nvs + 1182, bytes([pm])), (nvs + 1333, bytes([pm])),
                (w30.RET_MAP["ieee80211_is_40mhz_valid_bw"], pack("<I", ok40)),
            ])
        # Distinct 2.4/5 GHz phymodes per interface (band selection visible), the
        # iface/bw/opmode range edges, and a non-boolean 40 MHz validity result.
        for ifx, bw, band, mode, sta, sta5, ap, ap5, ok40 in (
            (0, 2, 1, 1, 3, 1, 1, 1, 1), (0, 2, 2, 1, 1, 3, 3, 3, 1),
            (1, 2, 1, 2, 1, 1, 3, 1, 1), (1, 2, 2, 2, 3, 3, 1, 3, 1),
            (0, 2, 0, 1, 1, 3, 3, 3, 1), (1, 2, 0, 2, 3, 3, 1, 3, 1),
            (1, 1, 1, 3, 3, 3, 3, 3, 1), (1, 1, 1, 4, 3, 3, 3, 3, 1),
            (2, 1, 1, 2, 3, 3, 3, 3, 1), (0, 3, 1, 1, 3, 3, 3, 3, 1),
            (0, 1, 1, 3, 3, 3, 3, 3, 1), (0, 2, 1, 1, 3, 3, 3, 3, 5),
        ):
            yield case((ifx, bw, band), [
                *base, (nvs, bytes([mode])),
                (nvs + 156, bytes([sta])), (nvs + 1018, bytes([ap])),
                (nvs + 1182, bytes([sta5])), (nvs + 1333, bytes([ap5])),
                (w30.RET_MAP["ieee80211_is_40mhz_valid_bw"], pack("<I", ok40)),
            ])
        return
    if name == "wifi_set_scan_params_process":
        for mode, ic16, b8 in ((2, 0, 0), (1, 0, 0), (1, vap, 1), (1, vap, 0)):
            yield case((cmd,), [
                *base, (nvs, bytes([mode])), (ic + 16, pack("<I", ic16)), (cmd + 8, bytes([b8])),
            ])
        return
    if name == "wifi_rf_phy_disable":
        for b582, bit, cb4, mslp in ((3, 0, 0, 0), (1, 0, 0, 0), (1, 0, 1, 1)):
            yield case((bit,), [
                *base, (ic + 582, bytes([b582])), (arena + 0x3400, bytes([mslp])),
                (w30.RET_MAP["osi_cb_4"], pack("<I", cb4)),
            ])
        return
    if name == "wifi_rf_phy_enable":
        for b582, bit, cb4, mslp in ((2, 0, 0, 0), (0, 0, 0, 0), (0, 0, 1, 1)):
            yield case((bit,), [
                *base, (ic + 582, bytes([b582])), (arena + 0x3400, bytes([mslp])),
                (w30.RET_MAP["osi_cb_4"], pack("<I", cb4)),
            ])
        return
    if name == "wifi_sta_restore_default_mac":
        for mode in (2, 1):
            yield case((), [*base, (nvs, bytes([mode])), (ic + 750, b"\x11\x22\x33\x44\x55")])
        return
    if name == "wifi_start_process":
        for st, acq, mode, mret, sret in (
            (2, 0, 1, 0, 0), (0, 0x101, 1, 0, 0), (0, 0, 0, 0, 0),
            (0, 0, 1, 0x102, 0), (0, 0, 2, 0, 0x103), (0, 0, 3, 0, 0), (0, 0, 4, 0, 0),
        ):
            yield case((cmd,), [
                *base, (ic + 489, bytes([st])), (nvs, bytes([mode])),
                (w30.RET_MAP["adc2_wifi_acquire"], pack("<I", acq)),
                (w30.RET_MAP["wifi_mode_set"], pack("<I", mret)),
                (w30.RET_MAP["_do_wifi_start"], pack("<I", sret)),
            ])
        return
    if name == "wifi_scan_stop_process":
        for ic16, v320, saved, ic116 in ((vap, 1, 0, 0), (vap, 0, 0, 0), (0, 0, 1, 1)):
            yield case((cmd,), [
                *base, (ic + 16, pack("<I", ic16)), (vap + 320, bytes([v320])),
                (arena + 0x3408, bytes([saved])), (arena + 0x340c, b"\x11\x22\x33\x44\x55\x66"),
                (ic + 116, pack("<I", ic116)), (w30.RET_MAP["scan_cancel"], pack("<I", 0x101)),
            ])
        return
    if name == "wifi_check_home_channel":
        for mode, ap_ok, ch_ok, commit_rc in (
            (2, 1, 1, 0), (2, 0, 1, 0x102), (1, 1, 1, 0),
            (1, 1, 0, 0xffffffff), (0, 1, 0, 0),
        ):
            yield case((), [
                *base, (nvs, bytes([mode])), (vap, bytes([6, 0])),
                (w30.RET_MAP["chm_get_home_channel"], pack("<I", vap)),
                (w30.RET_MAP["ieee80211_regdomain_check_ap_channel"], pack("<I", ap_ok)),
                (w30.RET_MAP["ieee80211_regdomain_check_channel"], pack("<I", ch_ok)),
                (w30.RET_MAP["ieee80211_regdomain_ap_min_chan"], pack("<I", 1)),
                (w30.RET_MAP["wifi_nvs_commit"], pack("<I", commit_rc)),
            ])
        return
    if name == "wifi_ant_update":
        for chk, w552, w556, w560 in (
            (1, 0, 0, 0), (0, 0, 0, 0), (0, 1, 1, 1), (0, 2, 0, 2),
        ):
            yield case((), [
                *base, (ic + 552, pack("<IIII", w552, w556, w560, 0x21)),
                (w30.RET_MAP["wifi_ant_config_check"], pack("<I", chk)),
            ])
        return
    if name == "wifi_set_bw_nvs":
        for ifx, bw, cur, diff, sret in (
            (2, 1, 1, 0, 0), (0, 2, 1, 0, 0), (0, 2, 1, 0, 0x101),
            (0, 1, 1, 0, 0), (0, 1, 1, 1, 0),
            (1, 2, 1, 0, 0), (1, 1, 1, 0, 0), (1, 1, 1, 1, 0),
        ):
            yield case((ifx, bw), [
                *base, (nvs + 157, bytes([cur])), (nvs + 1019, bytes([cur])),
                (w30.RET_MAP["wifi_nvs_compare_cfg_diff"], pack("<I", diff)),
                (w30.RET_MAP["wifi_nvs_set"], pack("<I", sret)),
            ])
        return
    if name == "wifi_hw_mode_switch":
        for oldm in (0, 1, 2, 3):
            for newm in (0, 1, 2, 3, 4):
                yield case((oldm, newm), base)
        return
    # --- Wave 30c1 (20 functions 210..346 B) ---
    if name == "wifi_scan_restore_random_mac":
        for saved, ic16, conn, v320, v152, m97, ic116 in (
            (0, 0, 0, 0, 0, 0, 0),
            (1, vap, 1, 0, 0, 0, 0),
            (1, vap, 0, 1, 0, 0, 0),
            (1, vap, 0, 0, 1, 0, 0),
            (1, vap, 0, 0, 0, 0, 0),
            (1, 0, 0, 0, 0, 1, 1),
            (1, 0, 0, 0, 0, 1, 0),
        ):
            yield case((), [
                *base, (arena + 0x3408, bytes([saved])),
                (arena + 0x340c, b"\x11\x22\x33\x44\x55\x66"),
                (ic + 16, pack("<I", ic16)), (vap + 320, bytes([v320])), (vap + 152, pack("<I", v152)),
                (arena + 0x3740 + 97, bytes([m97])), (ic + 116, pack("<I", ic116)),
                (w30.RET_MAP["ieee80211_sta_is_connected"], pack("<I", conn)),
            ])
        return
    if name == "wifi_set_fix_rate_process":
        for ifx, en, rate, m32, ic16, v320, ic20, v321 in (
            (3, 1, 0, 1, 0, 0, 0, 0),
            (0, 0, 5, 1, 0, 0, 0, 0),
            (0, 1, 43, 1, 0, 0, 0, 0),
            (0, 1, 5, 0, 0, 0, 0, 0),
            (0, 1, 5, 1, 0, 0, 0, 0),
            (0, 1, 5, 1, vap, 0, 0, 0),
            (0, 1, 5, 1, vap, 5, 0, 0),
            (1, 1, 5, 1, 0, 0, 0, 0),
            (1, 1, 5, 1, 0, 0, vap, 0),
            (1, 1, 5, 1, 0, 0, vap, 1),
            (2, 1, 5, 1, 0, 0, 0, 0),
        ):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([ifx, en])), (cmd + 12, pack("<I", rate)),
                (arena + 0x3740 + 32, pack("<I", m32)),
                (ic + 16, pack("<I", ic16)), (vap + 320, bytes([v320])),
                (ic + 20, pack("<I", ic20)), (vap + 321, bytes([v321])),
            ])
        return
    if name == "_do_wifi_start":
        for ic490, mode, nvs4, pmk_ok, sret, cb200, aret in (
            (0, 1, 0, 0, 0, 0, 0),
            (1, 0, 0, 0, 0, 0, 0),
            (1, 1, 0, 0, 0, 0, 0),
            (1, 1, 1, 0, 0x101, 0, 0),
            (1, 1, 1, 1, 0, 0, 0),
            (1, 2, 0, 0, 0, 0, 0),
            (1, 2, 0, 0, 0, _cb("n80211_cb_200"), 0),
            (1, 3, 0, 0, 0, _cb("n80211_cb_200"), 0x102),
        ):
            yield case((mode,), [
                *base, (ic + 490, bytes([ic490])),
                (nvs + 4, pack("<I", nvs4)), (nvs + 159, b"\x01"),
                (w30.RET_MAP["wifi_nvs_get"], pack("<I", nvs)),
                (w30.RET_MAP["wifi_pmk_is_valid"], pack("<I", pmk_ok)),
                (w30.RET_MAP["wifi_station_start"], pack("<I", sret)),
                (arena + 0x848, pack("<I", n80211_tbl)),
                (n80211_tbl + 200, pack("<I", cb200)),
                (w30.RET_MAP["n80211_cb_200"], pack("<I", aret)),
            ])
        return
    if name == "wifi_set_mac_process":
        m1, m2, m3 = b"\x02\x11\x22\x33\x44\x55", b"\x02\xaa\xbb\xcc\xdd\xee", b"\x02\x77\x88\x99\x00\x11"
        for ifx, mode, mac in (
            (2, 1, m3), (0, 1, b"\x01\x11\x22\x33\x44\x55"),
            (0, 2, m3), (0, 1, m1), (0, 1, m2), (0, 1, m3),
            (1, 1, m3), (1, 2, m2), (1, 2, m1), (1, 2, m3),
        ):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([ifx])), (cmd + 20, mac), (nvs, bytes([mode])),
                (ic + 0x20e, m1), (ic + 0x208, m2),
            ])
        return
    if name == "wifi_ap_sta_sae_auth_done_process":
        for ptr, w12, node, flags in (
            (0, 0, 0, 0), (cmd, 0, 0, 0), (cmd, buf, 0, 0),
            (cmd, buf, bss, 0), (cmd, buf, bss, 0x800000), (cmd, buf, bss, 0x800001),
        ):
            yield case((ptr,), [
                *base, (cmd + 12, pack("<I", w12)),
                (buf, b"\x11\x22\x33\x44\x55\x66"),
                (w30.RET_MAP["cnx_node_search"], pack("<I", node)),
                (bss + 4, b"\xaa\xbb\xcc\xdd\xee\xff"), (bss + 12, pack("<I", flags)), (bss + 38, pack("<H", 5)),
            ])
        return
    if name == "wifi_set_protocol_process":
        for ifx, pm, lr, mode, cur_pm, cur_lr, d1, d2, mret in (
            (0, 0, 0, 1, 1, 0, 0, 0, 0),
            (0, 5, 0, 1, 1, 0, 0, 0, 0),
            (2, 1, 0, 1, 1, 0, 0, 0, 0),
            (0, 1, 0, 2, 1, 0, 0, 0, 0),
            (1, 1, 0, 1, 1, 0, 0, 0, 0),
            (0, 1, 0, 1, 2, 0, 0, 0, 0),
            (0, 1, 1, 1, 1, 0, 0, 0, 0),
            (0, 1, 0, 1, 1, 0, 1, 0, 0),
            (0, 1, 0, 1, 1, 0, 0, 1, 1),
            (0, 1, 0, 1, 1, 0, 0, 0, 0),
            (1, 1, 0, 2, 2, 0, 0, 0, 0),
            (1, 1, 1, 2, 1, 0, 0, 0, 0),
            (1, 1, 0, 2, 1, 0, 1, 0, 0),
            (1, 1, 0, 2, 1, 0, 0, 1, 0),
            (1, 1, 0, 2, 1, 0, 0, 0, 0),
        ):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([ifx, pm, lr])), (nvs, bytes([mode])),
                (nvs + 156, bytes([cur_pm])), (nvs + 1185, bytes([cur_lr])),
                (nvs + 1018, bytes([cur_pm])), (nvs + 1341, bytes([cur_lr])),
                (w30.RET_MAP["wifi_nvs_compare_cfg_diff"], pack("<I", d1)),
                (w30.RET_MAP["wifi_nvs_compare_cfg_diff2"], pack("<I", d2)),
                (w30.RET_MAP["ieee80211_set_phy_mode"], pack("<I", mret)),
            ])
        return
    if name == "ieee80211_sta_connect":
        for ic16, v320, nvs4, ic116, mroot, ch, cret in (
            (0, 0, 0, 0, 0, 0, 0),
            (vap, 1, 0, 0, 0, 0, 0),
            (vap, 5, 0, 0, 0, 0, 0),
            (vap, 0, 0, 0, 0, 0, 0),
            (vap, 0, 1, 0, 0, 0, 0),
            (vap, 0, 1, 0, 0, 0, 0x101),
            (vap, 0, 1, 1, 1, 6, 0),
            (vap, 0, 1, 1, 0, 6, 0),
            (vap, 0, 1, 1, 0, 20, 0),
        ):
            yield case((), [
                *base, (ic + 16, pack("<I", ic16)), (vap + 320, bytes([v320])),
                (nvs + 4, pack("<I", nvs4)), (ic + 116, pack("<I", ic116)),
                (arena + 0x367c, bytes([mroot])), (nvs + 144, bytes([ch])),
                (w30.RET_MAP["cnx_sta_connect_cmd"], pack("<I", cret)),
            ])
        return
    if name == "esp_sta_reset_rmac_process":
        for ic489, stp, m97, ic116, espn, saved, ic16, conn, v320, v152 in (
            (0, 0, 1, 0, 0, 0, 0, 0, 0, 0),
            (2, 1, 1, 0, 0, 0, 0, 0, 0, 0),
            (2, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (2, 0, 1, 1, 0, 0, 0, 0, 0, 0),
            (2, 0, 1, 0, 1, 0, 0, 0, 0, 0),
            (2, 0, 1, 0, 0, 1, 0, 0, 0, 0),
            (2, 0, 1, 0, 0, 0, vap, 1, 0, 0),
            (2, 0, 1, 0, 0, 0, vap, 0, 1, 0),
            (2, 0, 1, 0, 0, 0, vap, 0, 0, 1),
            (2, 0, 1, 0, 0, 0, vap, 0, 0, 0),
            (2, 0, 1, 0, 0, 0, 0, 0, 0, 0),
        ):
            yield case((cmd,), [
                *base, (ic + 489, bytes([ic489])), (arena + 0x3640, bytes([stp])),
                (arena + 0x3740 + 97, bytes([m97, 4])), (ic + 116, pack("<I", ic116)),
                (ic + 16, pack("<I", ic16)), (vap + 320, bytes([v320])), (vap + 152, pack("<I", v152)),
                (arena + 0x3408, bytes([saved])),
                (w30.RET_MAP["ieee80211_espnow_get_init_flag"], pack("<I", espn)),
                (w30.RET_MAP["ieee80211_sta_is_connected"], pack("<I", conn)),
            ])
        return
    if name == "wifi_sta_change_mac_internal":
        for ptr, a1, cnx_p, ic489 in (
            (0, 0, 0, 0), (buf, 0, 0, 1), (buf, 0, 0, 2),
            (buf, 1, 0, 2), (buf, 1, bss, 2),
        ):
            yield case((ptr, a1), [
                *base, (buf, b"\x02\x11\x22\x33\x44\x55"),
                (arena + 0x2000 + 0xfe0, pack("<I", cnx_p)),
                (ic + 489, bytes([ic489])),
                (w30.RET_MAP["osi_rand"], pack("<I", 0x1234)),
            ])
        return
    if name == "ieee80211_set_phy_bw":
        vap2 = arena + 0x1800
        for ifx, bw, band, cur_b, ic670, ic666, ic20, ic16, v323, v322, sret, cret in (
            (2, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 1, 1, 1, 1, 0, 0, vap, 0, 0, 0, 0),
            (0, 2, 1, 2, 1, 0, 0, vap, 0, 0, 0, 0),
            (0, 2, 1, 1, 1, 0, 0, vap, 0, 0, 0, 0),
            (1, 1, 1, 1, 0, 1, vap2, vap, 0, 0, 0, 0),
            (1, 2, 1, 1, 0, 1, 0, vap, 0, 0, 0, 0),
            (1, 2, 1, 2, 0, 1, vap2, vap, 0, 0, 0, 0),
            (1, 1, 1, 1, 0, 2, vap2, vap, 0, 0, 0, 0),
            (1, 3, 1, 1, 0, 1, vap2, vap, 0, 0, 0, 0),
            (1, 2, 1, 1, 0, 1, vap2, 0, 0, 0, 0, 0),
            (1, 2, 1, 1, 0, 1, vap2, vap, 1, 6, 0, 0),
            (1, 2, 1, 1, 0, 1, vap2, vap, 1, 11, 0, 0),
            (1, 2, 1, 1, 0, 1, vap2, vap, 2, 6, 0x101, 0),
            (1, 2, 1, 1, 0, 1, vap2, vap, 2, 1, 0, 0x102),
            (1, 2, 1, 1, 0, 1, vap2, vap, 0, 6, 0, 0),
        ):
            yield case((ifx, bw, band), [
                *base, (ic + 16, pack("<I", ic16)), (ic + 20, pack("<I", ic20)),
                (ic + 670, bytes([ic670])), (ic + 666, bytes([ic666])),
                (vap + 322, bytes([v322, v323])),
                (w30.RET_MAP["chm_get_current_band"], pack("<I", cur_b)),
                (w30.RET_MAP["wifi_nvs_set"], pack("<I", sret)),
                (w30.RET_MAP["wifi_nvs_commit"], pack("<I", cret)),
            ])
        # AP HT40 following the STA secondary at the primary-channel limits
        # (above: 1..9, below: 5..13), and the persist flag from g_ic.storage.
        for v323, v322, storage in (
            (1, 1, 0), (1, 9, 0), (1, 10, 0),
            (2, 4, 0), (2, 5, 0), (2, 13, 0), (2, 14, 0),
            (1, 6, 1),
        ):
            yield case((1, 2, 1), [
                *base, (ic + 16, pack("<I", vap)), (ic + 20, pack("<I", vap2)),
                (ic + 670, b"\x00"), (ic + 666, b"\x01"), (ic + 533, bytes([storage])),
                (vap + 322, bytes([v322, v323])), (vap2 + 323, b"\x07"),
                (w30.RET_MAP["chm_get_current_band"], pack("<I", 1)),
                (w30.RET_MAP["wifi_nvs_set"], pack("<I", 0)),
                (w30.RET_MAP["wifi_nvs_commit"], pack("<I", 0)),
            ])
        return
    if name == "_do_wifi_disconnect":
        for mode, ic116, v152, v320, dret in (
            (2, 0, 0, 0, 0), (2, 1, 0, 0, 0),
            (1, 0, 1, 1, 0), (1, 0, 0, 0, 0),
            (1, 0, 0, 1, 0), (1, 1, 0, 1, 0), (1, 1, 0, 1, 1),
        ):
            yield case((), [
                *base, (nvs, bytes([mode])), (nvs + 4, pack("<I", 4)), (nvs + 8, b"TEST" + b"\x00" * 28),
                (ic + 16, pack("<I", vap)), (ic + 116, pack("<I", ic116)),
                (vap + 152, pack("<I", v152)), (vap + 320, bytes([v320])),
                (w30.RET_MAP["ieee80211_sta_disconnect"], pack("<I", dret)),
            ])
        return
    if name == "ieee80211_ioctl_process":
        for ptr, op, flags, fn_p, sem, ic116, mroot in (
            (cmd, 117, 0, _cb("ioctl_fn_cb"), 0, 0, 0),
            (cmd, 5, 0, 0, 0, 0, 0),
            (cmd, 5, 0, _cb("ioctl_fn_cb"), 0, 0, 0),
            (cmd, 5, 2, _cb("ioctl_fn_cb"), 0, 0, 0),
            (cmd, 5, 3, _cb("ioctl_fn_cb"), 0, 0, 0),
            (cmd, 5, 3, _cb("ioctl_fn_cb"), 0x9999, 0, 0),
            (cmd, 5, 0, _cb("ioctl_fn_cb"), 0, 1, 1),
            (cmd, 53, 0, _cb("ioctl_fn_cb"), 0, 1, 0),
            (cmd, 60, 0, _cb("ioctl_fn_cb"), 0, 1, 0),
            (cmd, 5, 0, _cb("ioctl_fn_cb"), 0, 1, 0),
        ):
            yield case((ptr,), [
                *base, (cmd, pack("<BBHIIII", op, flags, 0, fn_p, 0, 0, sem)),
                (ic + 116, pack("<I", ic116)), (arena + 0x367c, bytes([mroot])),
            ])
        return
    if name == "ieee80211_sta_disconnect":
        for ic16, m97, ic116, offc, v152 in (
            (0, 0, 0, 0, 0),
            (vap, 1, 0, 1, 1),
            (vap, 1, 1, 0, 0),
            (vap, 0, 0, 0, 0),
        ):
            yield case((), [
                *base, (ic + 16, pack("<I", ic16)), (arena + 0x3740 + 97, bytes([m97])),
                (ic + 116, pack("<I", ic116)), (vap + 152, pack("<I", v152)),
                (w30.RET_MAP["offchan_in_progress"], pack("<I", offc)),
            ])
        return
    if name == "wifi_set_bw_process":
        for ifx, b2, b5, v1, v2, cur2, cur5, d1, d2, nret in (
            (0, 0, 0, 1, 1, 1, 1, 0, 0, 0),
            (0, 1, 0, 0, 1, 1, 1, 0, 0, 0),
            (0, 2, 0, 1, 1, 1, 1, 0, 0, 0),
            (0, 2, 0, 1, 1, 1, 1, 0, 0, 0x101),
            (0, 1, 0, 1, 1, 1, 1, 0, 0, 0),
            (0, 1, 0, 1, 1, 1, 1, 1, 0, 0),
            (1, 2, 0, 1, 1, 1, 1, 0, 0, 0),
            (1, 1, 0, 1, 1, 1, 1, 0, 0, 0),
            (1, 1, 0, 1, 1, 1, 1, 1, 0, 0),
            (0, 0, 1, 0, 0, 1, 1, 0, 0, 0),
            (0, 0, 2, 1, 1, 1, 1, 0, 0, 0),
            (0, 0, 1, 1, 1, 1, 1, 0, 0, 0),
            (0, 0, 1, 1, 1, 1, 1, 1, 0, 0),
            (1, 0, 2, 1, 1, 1, 1, 0, 0, 0),
            (1, 0, 1, 1, 1, 1, 1, 0, 0, 0),
            (1, 0, 1, 1, 1, 1, 1, 1, 0, 0),
            (2, 1, 1, 1, 1, 1, 1, 0, 0, 0),
            (0, 1, 1, 1, 1, 1, 1, 0, 1, 0),
        ):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([ifx, b2, b5])),
                (nvs + 157, bytes([cur2])), (nvs + 1019, bytes([cur2])),
                (nvs + 1183, bytes([cur5])), (nvs + 1334, bytes([cur5])),
                (w30.RET_MAP["wifi_phy_bw_is_valid"], pack("<I", v1)),
                (w30.RET_MAP["wifi_phy_bw_is_valid2"], pack("<I", v2)),
                (w30.RET_MAP["wifi_nvs_compare_cfg_diff"], pack("<I", d1)),
                (w30.RET_MAP["wifi_nvs_compare_cfg_diff2"], pack("<I", d2)),
                (w30.RET_MAP["wifi_set_bw_nvs"], pack("<I", nret)),
            ])
        return
    if name == "wifi_lmac_init":
        for m0, m8, c104, c108, iret in (
            (1, 0, 0, 0, 0), (10, 1, 1, 1, 0x101), (25, 0, 0, 1, 0),
        ):
            yield case((buf,), [
                *base, (arena + 0x3740, pack("<IIII", m0, 0, m8, 16)),
                (buf + 104, pack("<II", c104, c108)), (nvs + 1016, pack("<H", 200)),
                (w30.RET_MAP["ic_init"], pack("<I", iret)),
            ])
        return
    if name == "wifi_deauth_sta_process":
        for ic20, mode, v321, aid, max_c, n1, n11, r1, r2 in (
            (0, 2, 1, 0, 2, 0, 0, 0, 0),
            (vap, 1, 1, 0, 2, 0, 0, 0, 0),
            (vap, 2, 0, 0, 2, 0, 0, 0, 0),
            (vap, 2, 1, 5, 2, 0, 0, 0, 0),
            (vap, 2, 1, 1, 2, 0, 0, 0, 0),
            (vap, 2, 1, 1, 2, bss, 0, 0, 1),
            (vap, 2, 1, 1, 2, bss, 0, 1, 0),
            (vap, 2, 1, 1, 2, bss, 0, 1, 1),
            (vap, 2, 1, 11, 12, 0, bss, 1, 1),
            (vap, 2, 1, 0, 11, bss, bss, 1, 1),
            (vap, 2, 1, 0, 2, bss, 0, 0, 1),
            (vap, 2, 1, 0, 2, bss, 0, 1, 0),
        ):
            yield case((cmd,), [
                *base, (ic + 20, pack("<I", ic20)), (nvs, bytes([mode])), (nvs + 1014, bytes([max_c])),
                (vap + 224, b"\x00" * 64), (vap + 556, b"\x00" * 16),
                (vap + 321, bytes([v321])), (cmd + 12, pack("<I", aid)),
                (vap + (56 + 1) * 4 + 12, pack("<I", n1)),
                (vap + (129 + 11) * 4, pack("<I", n11)),
                (w30.RET_MAP["ieee80211_send_mgmt"], pack("<I", r1)),
                (w30.RET_MAP["ieee80211_send_mgmt2"], pack("<I", r2)),
            ])
        return
    if name == "print_sta_pmk":
        ssid = b"MYSSID" + b"\x00" * 26
        yield case((buf,), [
            *base, (buf, ssid), (w30.RET_MAP["wifi_nvs_get"], pack("<I", nvs)),
            (nvs + 164 + 280, ssid),
        ])
        return
    if name == "wifi_set_vnd_ie_process":
        for b8, b9, b10, w12, b0, b1, existing, m1, m2 in (
            (1, 5, 0, buf, 221, 5, 0, buf2, vap),
            (1, 0, 2, buf, 221, 5, 0, buf2, vap),
            (1, 0, 0, 0, 221, 5, 0, buf2, vap),
            (1, 0, 0, buf, 220, 5, 0, buf2, vap),
            (1, 0, 0, buf, 221, 3, 0, buf2, vap),
            (1, 0, 0, buf, 221, 5, buf2, buf2, vap),
            (1, 0, 0, buf, 221, 5, 0, 0, vap),
            (1, 0, 0, buf, 221, 5, 0, buf2, 0),
            (1, 0, 0, buf, 221, 5, 0, buf2, vap),
            (1, 1, 0, buf, 221, 5, 0, buf2, vap),
            (0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, buf2, 0, 0),
            (0, 1, 0, 0, 0, 0, buf2, 0, 0),
        ):
            slot_addr = ic + (40 + b9 * 2 + b10) * 4 if (b9 <= 4 and b10 <= 1) else ic + 160
            writes = [
                *base, (cmd + 8, bytes([b8, b9, b10])), (cmd + 12, pack("<I", w12)),
                (buf, bytes([b0, b1, 1, 2, 3, 4, 5])),
                (slot_addr, pack("<I", existing)),
                (buf2 + 4, pack("<I", vap if (b8 == 0 and b9 == 0) else 0)),
                (w30.RET_MAP["osi_malloc"], pack("<I", m1)),
                (w30.RET_MAP["osi_malloc2"], pack("<I", m2)),
            ]
            yield case((cmd,), writes)
        return
    if name == "wifi_stop_process":
        for b8, ic489, offc, cb196, ic491, txq, mode in (
            (0, 1, 0, 0, 0, 0, 0),
            (0, 2, 1, _cb("n80211_cb_196"), 1, 0, 0),
            (0, 2, 0, 0, 0, 0, 0),
            (1, 2, 0, 0, 0, 0, 0),
            (1, 2, 0, 0, 0, 1, 0),
            (2, 2, 0, 0, 1, 0, 0),
            (2, 2, 0, 0, 0, 0, 1),
            (2, 2, 0, 0, 0, 0, 2),
            (2, 2, 0, 0, 0, 0, 3),
            (2, 2, 0, 0, 0, 0, 4),
            (3, 2, 0, 0, 0, 0, 0),
        ):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([b8])), (ic + 489, bytes([ic489])),
                (ic + 491, bytes([ic491])), (ic + 581, b"\x0f\x0f"), (nvs, bytes([mode])),
                (arena + 0x848, pack("<I", n80211_tbl)),
                (n80211_tbl + 196, pack("<I", cb196)),
                (w30.RET_MAP["offchan_in_progress"], pack("<I", offc)),
                (w30.RET_MAP["wifi_txq_empty"], pack("<I", txq)),
            ])
        return
    if name == "_do_wifi_stop":
        for ic490, mode, m97, ic116, saved, orig_cb, sret, cb204, aret in (
            (0, 1, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 1, 1, 0, 0, 0x101, 0, 0),
            (1, 1, 1, 0, 0, 0, 0, 0, 0),
            (1, 1, 1, 0, 1, 0, 0, 0, 0),
            (1, 1, 1, 0, 1, _cb("rmac_orig_scan_cb"), 0, 0, 0),
            (1, 2, 0, 0, 0, 0, 0, 0, 0),
            (1, 2, 0, 0, 0, 0, 0, _cb("n80211_cb_204"), 0),
            (1, 3, 0, 0, 0, 0, 0, _cb("n80211_cb_204"), 0x102),
        ):
            yield case((mode,), [
                *base, (ic + 490, bytes([ic490])), (arena + 0x3740 + 97, bytes([m97])),
                (ic + 116, pack("<I", ic116)), (arena + 0x3408, bytes([saved])),
                (arena + 0x3404, pack("<I", orig_cb)), (arena + 0x340c, b"\x11\x22\x33\x44\x55\x66"),
                (w30.RET_MAP["wifi_station_stop"], pack("<I", sret)),
                (arena + 0x848, pack("<I", n80211_tbl)),
                (n80211_tbl + 204, pack("<I", cb204)),
                (w30.RET_MAP["n80211_cb_204"], pack("<I", aret)),
            ])
        return
    # --- Wave 30c2 (16 functions 358..516 B) ---
    if name == "wifi_hw_stop":
        for bit, b581, b582, cb4, mslp in (
            (0, 1, 1, 0, 0), (1, 2, 2, 0, 1),
            (0, 3, 3, 0, 0), (0, 3, 1, 0, 0), (0, 3, 1, 1, 1),
            # vif 1 of a fully started APSTA pair: one interface stays started and active
            (1, 3, 3, 0, 0), (1, 3, 3, 1, 1),
        ):
            yield case((bit,), [
                *base, (ic + 581, bytes([b581, b582])), (arena + 0x3400, bytes([mslp])),
                (w30.RET_MAP["osi_cb_4"], pack("<I", cb4)),
            ])
        return
    if name == "wifi_get_sta_list_process":
        for w20, mode, ic20, max_c, aid, pm, lr, n11 in (
            (0, 2, vap, 1, 1, 1, 0, 0),
            (buf, 1, vap, 1, 1, 1, 0, 0),
            (buf, 2, 0, 1, 1, 1, 0, 0),
            (buf, 2, vap, 1, 0, 1, 0, 0),
            (buf, 2, vap, 1, 1, 0, 0, 0),
            (buf, 2, vap, 1, 1, 1, 0, 0),
            (buf, 2, vap, 1, 1, 1, 1, 0),
            (buf, 2, vap, 1, 1, 2, 0, 0),
            (buf, 2, vap, 1, 1, 3, 0, 0),
            (buf, 2, vap, 1, 1, 4, 0, 0),
            (buf, 2, vap, 1, 1, 5, 0, 0),
            (buf, 2, vap, 11, 1, 1, 0, bss),
        ):
            yield case((cmd,), [
                *base, (cmd + 20, pack("<I", w20)), (nvs, bytes([mode])), (nvs + 1014, bytes([max_c])),
                (ic + 20, pack("<I", ic20)),
                (vap + 224, b"\x00" * 64), (vap + 556, b"\x00" * 16),
                (vap + (56 + 1) * 4 + 12, pack("<I", bss)),
                (vap + (129 + 11) * 4, pack("<I", n11)),
                (bss + 4, b"\x11\x22\x33\x44\x55\x66"), (bss + 38, pack("<H", aid)),
                (bss + 50, bytes([pm])), (bss + 164, b"\xd0"), (bss + 650, bytes([lr])), (bss + 761, b"\x01"),
            ])
        # 11BGN station with the LR flag (the 11B..11BGN range includes 11BGN).
        yield case((cmd,), [
            *base, (cmd + 20, pack("<I", buf)), (nvs, bytes([2])), (nvs + 1014, bytes([1])),
            (ic + 20, pack("<I", vap)), (vap + 224, b"\x00" * 64), (vap + 556, b"\x00" * 16),
            (vap + (56 + 1) * 4 + 12, pack("<I", bss)),
            (bss + 4, b"\x11\x22\x33\x44\x55\x66"), (bss + 38, pack("<H", 1)),
            (bss + 50, bytes([3])), (bss + 164, b"\xd0"), (bss + 650, bytes([1])), (bss + 761, b"\x00"),
        ])
        # Two associated stations in consecutive slots 1 and 2 (an empty slot 3 and
        # limit 4), with distinct addresses, RSSI, mesh flags and PHY modes. The word
        # 180 bytes before the list is a large count, so only the list's own count
        # decides the early return.
        bss2 = arena + 0x2000
        for max_c, mesh1 in ((4, 0), (2, 1)):
            yield case((cmd,), [
                *base, (cmd + 20, pack("<I", buf)), (nvs, bytes([3])), (nvs + 1014, bytes([max_c])),
                (ic + 20, pack("<I", vap)), (vap + 224, b"\x00" * 64), (vap + 556, b"\x00" * 16),
                (buf - 180, pack("<I", 0x7fff0000)),
                (vap + (56 + 1) * 4 + 12, pack("<I", bss)), (vap + (56 + 2) * 4 + 12, pack("<I", bss2)),
                (bss + 4, b"\x11\x22\x33\x44\x55\x66"), (bss + 38, pack("<H", 0xc001)),
                (bss + 50, bytes([2])), (bss + 164, b"\xc4"), (bss + 650, bytes([0])), (bss + 761, bytes([mesh1])),
                (bss2 + 4, b"\x02\x9a\x8b\x7c\x6d\x5e"), (bss2 + 38, pack("<H", 0xc002)),
                (bss2 + 50, bytes([4])), (bss2 + 164, b"\xb5"), (bss2 + 650, bytes([1])), (bss2 + 761, bytes([1 - mesh1])),
            ])
        return
    if name == "wifi_get_ap_info_process":
        for ic16, b228, pm, lr, b687 in (
            (0, 0, 0, 0, 0), (vap, 0, 0, 0, 0),
            (vap, bss, 0, 0, 0),
            (vap, bss, 1, 0, 0), (vap, bss, 1, 1, 1),
            (vap, bss, 2, 0, 0), (vap, bss, 2, 1, 0),
            (vap, bss, 3, 0, 0), (vap, bss, 4, 0, 0), (vap, bss, 5, 0, 0),
        ):
            yield case((cmd,), [
                *base, (cmd + 20, pack("<I", buf)), (ic + 16, pack("<I", ic16)),
                (vap + 228, pack("<I", b228)),
                (bss + 4, b"\xaa\xbb\xcc\xdd\xee\xff"), (bss + 50, bytes([pm])),
                (bss + 166, b"\xc8"), (bss + 171, bytes([6, 1])), (bss + 650, bytes([lr, 3])),
                (bss + 684, b"US \x01" if b687 else b"\x00\x00\x00\x00"),
                (bss + 696, b"\x01"), (bss + 760, b"\x01"), (bss + 896, b"MYAP" + b"\x00" * 28), (bss + 949, b"\x01"),
            ])
        return
    if name == "ieee80211_set_appie":
        for idx, ptr, ln, a3, flag, old_p, mret in (
            (15, buf, 4, 0, 0, 0, buf2),
            (11, 0, 0, 0, 0, buf2, 0),
            (11, 0, 0, 0, 1, buf2, 0),
            (12, 0, 0, 0, 0, 0, 0),
            (11, buf, 4, 1, 0, 0, 0),
            (11, buf, 4, 0, 0, 0, 0),
            (11, buf, 4, 0, 0, 0, buf2),
            (11, 0, 4, 0, 0, 0, 0),
            (1, 0, 0, 0, 0, buf2, 0),
            (1, 0, 0, 0, 1, buf2, 0),
            (1, 0, 0, 0, 0, 0, 0),
            (1, buf, 4, 1, 0, 0, 0),
            (1, buf, 4, 0, 0, 0, 0),
            (1, buf, 4, 0, 0, 0, buf2),
            (1, 0, 4, 0, 0, 0, 0),
        ):
            writes = [
                *base, (buf, b"\x11\x22\x33\x44\x55\x66"),
                (w30.RET_MAP["osi_malloc"], pack("<I", mret)),
            ]
            if idx <= 10:
                writes.append((ic + 84 + idx, bytes([flag])))
                writes.append((ic + (8 + idx) * 4 + 8, pack("<I", old_p)))
            elif idx <= 14:
                writes.append((ic + 652 + (idx - 11), bytes([flag])))
                writes.append((ic + (156 + idx - 11) * 4 + 12, pack("<I", old_p)))
            yield case((idx, ptr, ln, a3), writes)
        return
    if name == "wifi_init_process":
        for w12, nret, lret, hret, cret, rmac, hrs, was_en in (
            (0, 0, 0, 0, 0, 0, 0, 0),
            (buf, 1, 0, 0, 0, 0, 0, 0),
            (buf, 0, 1, 0, 0, 0, 0, 0),
            (buf, 0, 0, 1, 0, 0, 0, 0),
            (buf, 0, 0, 0, 1, 0, 0, 0),
            (buf, 0, 0, 0, 0, 1, 0, 0),
            (buf, 0, 0, 0, 0, 1, 6, 0),
            (buf, 0, 0, 0, 0, 0, 0, 0),
            (buf, 0, 0, 0, 0, 0, 0, 1),
        ):
            yield case((cmd,), [
                *base, (cmd + 12, pack("<I", w12)),
                (buf + 104, pack("<I", 1)), (buf + 149, bytes([rmac, hrs])),
                (arena + 0x3490, bytes([was_en])),
                (w30.RET_MAP["wifi_nvs_init"], pack("<I", nret)),
                (w30.RET_MAP["wifi_lmac_init"], pack("<I", lret)),
                (w30.RET_MAP["wifi_hmac_init"], pack("<I", hret)),
                (w30.RET_MAP["wifi_crypto_init"], pack("<I", cret)),
            ])
        return
    if name == "wifi_set_mode_process":
        for req, cur, ic489, mret, sret, diff, nret in (
            (5, 1, 2, 0, 0, 0, 0),
            (1, 1, 2, 0, 0, 0, 0),
            (1, 1, 2, 0, 0, 1, 0),
            (2, 1, 1, 0, 0, 0, 0),
            (2, 1, 3, 0, 0, 0, 0),
            (2, 1, 2, 0x101, 0, 0, 0),
            (2, 1, 2, 0, 0, 0, 0),
            (2, 1, 2, 0, 0x102, 0, 0),
            (3, 2, 2, 0, 0, 0, 0),
            (3, 2, 2, 0, 0x102, 0, 0),
            (1, 3, 2, 0, 0, 0, 0x103),
            (0, 1, 2, 0, 0, 0, 0),
        ):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([req])), (nvs, bytes([cur])), (ic + 489, bytes([ic489])),
                (w30.RET_MAP["wifi_mode_set"], pack("<I", mret)),
                (w30.RET_MAP["_do_wifi_start"], pack("<I", sret)),
                (w30.RET_MAP["wifi_nvs_compare_cfg_diff"], pack("<I", diff)),
                (w30.RET_MAP["wifi_nvs_set"], pack("<I", nret)),
            ])
        return
    if name == "wifi_set_channel_process":
        vap2 = arena + 0x1800
        for chk, mode, ap_ok, ic16, v152, sc70, ic20, n1, n11, max_c, b1, b2 in (
            (0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1),
            (1, 2, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1),
            (1, 2, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1),
            (1, 2, 1, 0, 0, 0, vap2, 0, 0, 1, 1, 1),
            (1, 2, 1, 0, 0, 0, vap2, bss, 0, 1, 1, 1),
            (1, 2, 1, 0, 0, 0, vap2, bss, 0, 1, 1, 2),
            (1, 2, 1, 0, 0, 0, vap2, 0, bss, 11, 1, 1),
            (1, 3, 1, 0, 0, 0, vap2, 0, 0, 1, 1, 1),
            (1, 3, 1, vap, 1, 0, vap2, 0, 0, 1, 1, 1),
            (1, 3, 1, vap, 0, 0, vap2, 0, 0, 1, 1, 1),
            (1, 3, 1, vap, 0, 1, vap2, bss, 0, 1, 1, 1),
            (1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1),
            (1, 1, 1, vap, 0, 0, 0, 0, 0, 1, 1, 1),
            (1, 1, 1, vap, 1, 0, 0, 0, 0, 1, 1, 1),
            (1, 0, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1),
            (1, 4, 1, 0, 0, 0, 0, 0, 0, 1, 1, 1),
        ):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([6, 1])), (nvs, bytes([mode])), (nvs + 1014, bytes([max_c])),
                (ic + 16, pack("<I", ic16)), (ic + 20, pack("<I", ic20)),
                (vap + 152, pack("<I", v152)), (arena + 0x3660 + 70, bytes([sc70])),
                (vap2 + 240, b"\x00" * 44), (vap2 + 560, b"\x00" * 16),
                (vap2 + 240, pack("<I", n1)), (vap2 + 240 + 40 + 280, pack("<I", n11)),
                (w30.RET_MAP["wifi_check_chan_param"], pack("<I", chk)),
                (w30.RET_MAP["ieee80211_regdomain_check_ap_channel"], pack("<I", ap_ok)),
                (w30.RET_MAP["chm_get_current_band"], pack("<I", b1)),
                (w30.RET_MAP["chm_get_band_from_chan"], pack("<I", b2)),
            ])
        # SoftAP association-slot scan (loop index i reads vap+240+4i, nodes_ext
        # from i == 10): one occupied slot at a chosen index, with the words below
        # slot 1 and the nodes_ext alias of i == 9 explicitly zero. lo is a node
        # pointer with a nonzero low byte; hi16 has a zero low half-word.
        lo, hi16 = arena + 0x1b24, arena
        for max_c, i, value in (
            (1, 1, lo),    # only i == 0 is in range: retail ignores i == 1
            (2, 2, lo),    # occupied slot just past max_conn
            (3, 2, arena + 0x1b00),
            (3, 2, hi16),
            (10, 9, lo),   # i == 9 is still in nodes[]
            (11, 10, lo),  # i == 10 is the first nodes_ext[] entry
        ):
            off = 240 + 4 * i + (280 if i >= 10 else 0)
            yield case((cmd,), [
                *base, (cmd + 8, bytes([6, 1])), (nvs, bytes([2])), (nvs + 1014, bytes([max_c])),
                (ic + 16, pack("<I", 0)), (ic + 20, pack("<I", vap2)),
                (vap + 152, pack("<I", 0)), (arena + 0x3660 + 70, bytes([0])),
                (vap2 + 200, b"\x00" * 84), (vap2 + 520, b"\x00" * 60),
                (vap2 + off, pack("<I", value)),
                (w30.RET_MAP["wifi_check_chan_param"], pack("<I", 1)),
                (w30.RET_MAP["ieee80211_regdomain_check_ap_channel"], pack("<I", 1)),
                (w30.RET_MAP["chm_get_current_band"], pack("<I", 1)),
                (w30.RET_MAP["chm_get_band_from_chan"], pack("<I", 1)),
            ])
        return
    if name == "wifi_hw_start":
        for bit, b581, b582, cb4, mslp in (
            (0, 0, 0, 0, 0), (1, 0, 0, 0, 1),
            (0, 2, 2, 0, 0), (0, 2, 0, 0, 0), (0, 2, 0, 1, 1),
        ):
            yield case((bit,), [
                *base, (ic + 581, bytes([b581, b582])), (arena + 0x3400, bytes([mslp])),
                (w30.RET_MAP["osi_cb_4"], pack("<I", cb4)),
            ])
        return
    if name == "wifi_set_country":
        for w12, rret, cc, schan, nchan, pol, cur_same, nret, cret, ic489 in (
            (0, 0, b"US ", 1, 11, 0, 0, 0, 0, 1),
            (buf, 0xffffffff, b"ZZ ", 1, 11, 0, 0, 0, 0, 1),  # not in the table: retail returns -1 (value audit)
            (buf, 0, b"US ", 0, 11, 0, 0, 0, 0, 1),
            (buf, 0, b"US ", 14, 1, 0, 0, 0, 0, 1),
            (buf, 0, b"US ", 1, 0, 0, 0, 0, 0, 1),
            (buf, 0, b"US ", 6, 11, 0, 0, 0, 0, 1),
            (buf, 0, b"US ", 1, 11, 0, 1, 0, 0, 1),
            (buf, 0, b"US ", 1, 11, 0, 2, 0, 0, 1),
            (buf, 0, b"US ", 1, 11, 0, 3, 0, 0, 1),
            (buf, 0, b"USI", 1, 11, 0, 0, 0x101, 0, 1),
            (buf, 0, b"USJ", 1, 11, 0, 0, 0, 0x102, 1),
            (buf, 0, b"US!", 1, 11, 0, 0, 0, 0, 1),
            (buf, 0, b"US ", 1, 11, 0, 0, 0, 0, 2),
        ):
            c_bytes = cc + bytes([schan, nchan, 20, 0, 0]) + pack("<I", pol)
            nvs_bytes = c_bytes if cur_same == 1 else (
                c_bytes[:4] + b"\x09" + c_bytes[5:] if cur_same == 2 else (
                c_bytes[:8] + pack("<I", pol + 1) if cur_same == 3 else b"\x00" * 12))
            yield case((cmd,), [
                *base, (cmd + 12, pack("<I", w12)), (buf, c_bytes),
                (nvs + 1028, nvs_bytes), (ic + 489, bytes([ic489])),
                (w30.RET_MAP["ieee80211_regdomain_get_country_info"], pack("<I", rret)),
                (w30.RET_MAP["reg_country_ch_min"], pack("<I", 1)),
                (w30.RET_MAP["reg_country_ch_max"], pack("<I", 11)),
                (w30.RET_MAP["reg_country_pwr"], pack("<I", 20)),
                (w30.RET_MAP["wifi_nvs_set"], pack("<I", nret)),
                (w30.RET_MAP["wifi_nvs_commit"], pack("<I", cret)),
            ])
        # Range edges (schan == max_start, schan + nchan == 15 and 16), RAM
        # storage (to_flash 0) and a started interface whose home-channel
        # check returns 0, 1 or 2.
        for schan, nchan, storage, ic489, home in (
            (11, 4, 0, 1, 0), (4, 11, 0, 1, 0), (6, 10, 0, 1, 0),
            (1, 11, 1, 1, 0), (1, 11, 0, 2, 0), (1, 11, 0, 2, 1), (1, 11, 0, 3, 2),
        ):
            c_bytes = b"US " + bytes([schan, nchan, 20, 0, 0]) + pack("<I", 0)
            yield case((cmd,), [
                *base, (cmd + 12, pack("<I", buf)), (buf, c_bytes),
                (nvs + 1028, b"\x00" * 12), (ic + 489, bytes([ic489])),
                (ic + 0x215, bytes([storage])),
                (w30.RET_MAP["ieee80211_regdomain_get_country_info"], pack("<I", 0)),
                (w30.RET_MAP["reg_country_ch_min"], pack("<I", 1)),
                (w30.RET_MAP["reg_country_ch_max"], pack("<I", 11)),
                (w30.RET_MAP["reg_country_pwr"], pack("<I", 20)),
                (w30.RET_MAP["wifi_nvs_set"], pack("<I", 0)),
                (w30.RET_MAP["wifi_nvs_commit"], pack("<I", 0)),
                (w30.RET_MAP["wifi_check_home_channel"], pack("<I", home)),
            ])
        return
    if name == "wifi_disable_pmf_config_process":
        for ifx, a863, b1192, a1012, b1348, ic20, cb204, cb200, r1, r2, cret in (
            (2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 6, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 9, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 3, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 3, 1, 0, 0, 0, 0, 0, 0x101, 0, 0),
            (0, 2, 0, 0, 0, 0, 0, 0, 0, 0x102, 0),
            (0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0x103),
            (0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 6, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 9, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 2, 1, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 2, 0, vap, 0, 0, 0, 0, 0),
            (1, 0, 0, 2, 0, vap, _cb("n80211_cb_204"), 0, 0, 0, 0),
            (1, 0, 0, 2, 0, vap, _cb("n80211_cb_204"), _cb("n80211_cb_200"), 0, 0, 0),
            (1, 0, 0, 2, 0, 0, 0, 0, 0x101, 0, 0),
            (1, 0, 0, 2, 0, 0, 0, 0, 0, 0x102, 0),
            (1, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0x103),
            (1, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0),
        ):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([ifx])),
                (w30.RET_MAP["wifi_nvs_get"], pack("<I", nvs)),
                (nvs + 863, bytes([a863])), (nvs + 1192, bytes([b1192])),
                (nvs + 1012, bytes([a1012])), (nvs + 1348, bytes([b1348])),
                (ic + 20, pack("<I", ic20)), (arena + 0x848, pack("<I", n80211_tbl)),
                (n80211_tbl + 200, pack("<I", cb200)), (n80211_tbl + 204, pack("<I", cb204)),
                (w30.RET_MAP["wifi_nvs_set"], pack("<I", r1)),
                (w30.RET_MAP["wifi_nvs_set2"], pack("<I", r2)),
                (w30.RET_MAP["wifi_nvs_commit"], pack("<I", cret)),
            ])
        return
    if name == "wifi_set_band_process":
        vap2 = arena + 0x1800
        for req_b, cur_b, mode, ic16, v152, sc70, ic20, n1, n11, max_c, pm, bw in (
            (1, 1, 1, 0, 0, 0, 0, 0, 0, 1, 3, 2),
            (2, 1, 0, 0, 0, 0, 0, 0, 0, 1, 3, 2),
            (1, 2, 0, 0, 0, 0, 0, 0, 0, 1, 3, 2),
            (2, 1, 4, 0, 0, 0, 0, 0, 0, 1, 3, 2),
            (2, 1, 1, 0, 0, 0, 0, 0, 0, 1, 3, 2),
            (2, 1, 1, vap, 1, 0, 0, 0, 0, 1, 3, 2),
            (2, 1, 1, vap, 0, 0, 0, 0, 0, 1, 3, 2),
            (1, 2, 2, 0, 0, 0, 0, 0, 0, 1, 3, 2),
            (1, 2, 2, 0, 0, 0, vap2, 0, 0, 1, 3, 2),
            (1, 2, 2, 0, 0, 0, vap2, 0, 0, 1, 3, 1),
            (1, 2, 2, 0, 0, 0, vap2, 0, 0, 1, 1, 2),
            (2, 1, 2, 0, 0, 0, vap2, 0, 0, 1, 3, 2),
            (2, 1, 2, 0, 0, 0, vap2, 0, 0, 1, 3, 1),
            (2, 1, 2, 0, 0, 0, vap2, 0, 0, 1, 1, 2),
            (2, 1, 2, 0, 0, 0, vap2, bss, 0, 1, 3, 2),
            (2, 1, 2, 0, 0, 0, vap2, 0, bss, 11, 3, 2),
            (2, 1, 3, vap, 0, 0, vap2, 0, 0, 1, 3, 2),
            (2, 1, 3, vap, 1, 0, vap2, 0, 0, 1, 3, 2),
        ):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([req_b])), (nvs, bytes([mode])), (nvs + 1014, bytes([max_c])),
                (nvs + 1011, b"\x06"), (nvs + 1018, bytes([pm, bw, 1])),
                (nvs + 1333, bytes([pm, bw, 1, 36])),
                (ic + 16, pack("<I", ic16)), (ic + 20, pack("<I", ic20)),
                (vap + 152, pack("<I", v152)), (arena + 0x3660 + 70, bytes([sc70])),
                (vap2 + 240, b"\x00" * 44), (vap2 + 560, b"\x00" * 16),
                (vap2 + 240, pack("<I", n1)), (vap2 + 240 + 40 + 280, pack("<I", n11)),
                (w30.RET_MAP["chm_get_current_band"], pack("<I", cur_b)),
            ])
        return
    if name == "wifi_ap_remove_sta_node_process":
        vap2 = arena + 0x1800
        for ptr, w12, node, is_bcast, n1, n11, max_c, qret, aret, sret in (
            (0, 0, 0, 0, 0, 0, 1, 0, 0, 0),
            (cmd, 0, 0, 0, 0, 0, 1, 0, 0, 0),
            (cmd, buf, 0, 0, 0, 0, 1, 0, 0, 0),
            (cmd, buf, bss, 1, bss, 0, 1, 0, 0, 0),
            (cmd, buf, bss, 1, 0, bss, 11, 0, 0, 1),
            (cmd, buf, bss, 0, 0, 0, 1, 1, 0, 0),
            (cmd, buf, bss, 0, 0, 0, 1, 0, 0, 0),
            (cmd, buf, bss, 0, 0, 0, 1, 0, 0, 1),
            (cmd, buf, bss, 0, 0, 0, 1, 0, 1, 1),
        ):
            yield case((ptr,), [
                *base, (cmd + 10, b"\x05"), (cmd + 12, pack("<I", w12)),
                (buf, b"\x11\x22\x33\x44\x55\x66"), (ic + 20, pack("<I", vap2)),
                (vap2 + 236, pack("<I", bss if is_bcast else 0)),
                (vap2 + 240, b"\x00" * 44), (vap2 + 560, b"\x00" * 16),
                (vap2 + 240, pack("<I", n1)), (vap2 + 240 + 40 + 280, pack("<I", n11)),
                (nvs + 1014, bytes([max_c])),
                (w30.RET_MAP["cnx_node_search"], pack("<I", node)),
                (w30.RET_MAP["hostap_query_mac_in_list"], pack("<I", qret)),
                (w30.RET_MAP["hostap_add_in_mac_list"], pack("<I", aret)),
                (w30.RET_MAP["ieee80211_send_mgmt"], pack("<I", sret)),
            ])
        return
    if name == "wifi_set_band_mode_process":
        vap2 = arena + 0x1800
        for req, cur, diff, nret, mode, ic16, v152, ic20, n1, n11, max_c, hb, cb, sc70, offc in (
            (1, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0),
            (1, 1, 1, 0, 1, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0),
            (1, 1, 1, 0x101, 1, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0),
            (2, 1, 0, 0x101, 1, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0),
            (2, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0),
            (3, 1, 0, 0, 1, vap, 1, 0, 0, 0, 1, 1, 1, 0, 0),
            (2, 1, 0, 0, 1, vap, 1, 0, 0, 0, 1, 1, 1, 0, 0),
            (3, 2, 0, 0, 1, vap, 1, 0, 0, 0, 1, 1, 1, 0, 0),
            (1, 2, 0, 0, 1, vap, 1, 0, 0, 0, 1, 1, 1, 0, 0),
            (1, 3, 0, 0, 1, vap, 1, 0, 0, 0, 1, 1, 1, 0, 0),
            (1, 3, 0, 0, 1, vap, 1, 0, 0, 0, 1, 2, 1, 0, 0),
            (1, 3, 0, 0, 1, vap, 1, 0, 0, 0, 1, 1, 1, 1, 0),
            (1, 3, 0, 0, 1, vap, 1, 0, 0, 0, 1, 1, 1, 0, 1),
            (1, 3, 0, 0, 1, vap, 1, 0, 0, 0, 1, 1, 2, 0, 1),
            (2, 3, 0, 0, 1, vap, 1, 0, 0, 0, 1, 2, 2, 0, 0),
            (4, 3, 0, 0, 1, vap, 1, 0, 0, 0, 1, 1, 1, 0, 0),
            (2, 1, 0, 0, 2, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0),
            (2, 1, 0, 0, 2, 0, 0, vap2, bss, 0, 1, 1, 1, 0, 0),
            (2, 1, 0, 0, 2, 0, 0, vap2, 0, bss, 11, 1, 1, 0, 0),
        ):
            yield case((cmd,), [
                *base, (cmd + 8, bytes([req])), (nvs, bytes([mode])), (nvs + 1014, bytes([max_c])),
                (nvs + 1480, pack("<I", cur)), (ic + 16, pack("<I", ic16)), (ic + 20, pack("<I", ic20)),
                (vap + 152, pack("<I", v152)), (arena + 0x3660 + 70, bytes([sc70])),
                (vap2 + 240, b"\x00" * 44), (vap2 + 560, b"\x00" * 16),
                (vap2 + 240, pack("<I", n1)), (vap2 + 240 + 40 + 280, pack("<I", n11)),
                (buf, bytes([6, 0])),
                (w30.RET_MAP["wifi_nvs_compare_cfg_diff"], pack("<I", diff)),
                (w30.RET_MAP["wifi_nvs_set"], pack("<I", nret)),
                (w30.RET_MAP["chm_get_home_channel"], pack("<I", buf)),
                (w30.RET_MAP["chm_get_current_channel"], pack("<I", buf)),
                (w30.RET_MAP["chm_get_band_from_chan"], pack("<I", hb)),
                (w30.RET_MAP["chm_get_band_from_chan2"], pack("<I", cb)),
                (w30.RET_MAP["is_off_channel"], pack("<I", offc)),
            ])
        # AP and APSTA modes with no active STA: one associated station at a
        # chosen node slot (0 is the AP's own slot, outside the 1..max_conn
        # scan), so only the slot loop decides between keeping the radio
        # running (2.4 GHz -> dual band) and stopping it; and RAM storage.
        for mode, slot, max_c, storage in (
            (2, 1, 1, 0), (3, 1, 1, 0), (2, 2, 1, 0), (3, 2, 2, 0),
            (2, 0, 1, 0), (3, 10, 10, 0), (3, 11, 11, 0), (2, 1, 1, 1),
        ):
            slot_off = 236 + 4 * slot if slot <= 10 else 560 + 4 * (slot - 11)  # nodes +0xec, nodes_ext +0x230
            yield case((cmd,), [
                *base, (cmd + 8, bytes([3])), (nvs, bytes([mode])), (nvs + 1014, bytes([max_c])),
                (nvs + 1480, pack("<I", 1)), (ic + 16, pack("<I", 0)), (ic + 20, pack("<I", vap2)),
                (ic + 0x215, bytes([storage])),
                (vap2 + 236, b"\x00" * 44), (vap2 + 560, b"\x00" * 20),
                (vap2 + slot_off, pack("<I", bss)),
                (buf, bytes([6, 0])),
                (w30.RET_MAP["wifi_nvs_compare_cfg_diff"], pack("<I", 0)),
                (w30.RET_MAP["wifi_nvs_set"], pack("<I", 0)),
                (w30.RET_MAP["chm_get_home_channel"], pack("<I", buf)),
                (w30.RET_MAP["chm_get_current_channel"], pack("<I", buf)),
                (w30.RET_MAP["chm_get_band_from_chan"], pack("<I", 1)),
                (w30.RET_MAP["chm_get_band_from_chan2"], pack("<I", 1)),
                (w30.RET_MAP["is_off_channel"], pack("<I", 0)),
            ])
        return
    if name == "ieee80211_ioctl":
        for ptr, op, b8, is_wt, sem_c, lret, ist, stp, pret, stake in (
            (0, 0, 0, 0, 0, 0, 3, 0, 0, 1),
            (cmd, 117, 0, 0, 0, 0, 3, 0, 0, 1),
            (cmd, 49, 2, 1, 0, 0, 3, 0, 0, 1),
            (cmd, 49, 1, 1, 0, 0, 3, 0, 0, 1),
            (cmd, 5, 0, 1, 0, 0, 3, 0, 0, 1),
            (cmd, 5, 0, 0, 0, 0, 3, 0, 0, 1),
            (cmd, 5, 0, 0, 0x9999, 0x101, 3, 0, 0, 1),
            (cmd, 5, 0, 0, 0x9999, 0, 0, 0, 0, 1),
            (cmd, 38, 0, 0, 0x9999, 0, 0, 0, 0, 1),
            (cmd, 0, 0, 0, 0x9999, 0, 0, 0, 0, 1),
            (cmd, 5, 0, 0, 0x9999, 0, 3, 1, 0, 1),
            (cmd, 2, 0, 0, 0x9999, 0, 3, 1, 0, 1),
            (cmd, 26, 0, 0, 0x9999, 0, 3, 1, 0, 1),
            (cmd, 5, 0, 0, 0x9999, 0, 3, 0, 1, 1),
            (cmd, 49, 2, 0, 0x9999, 0, 3, 0, 0, 1),
            (cmd, 5, 0, 0, 0x9999, 0, 3, 0, 0, 0),
            (cmd, 5, 0, 0, 0x9999, 0, 3, 0, 0, 1),
        ):
            yield case((ptr,), [
                *base, (cmd, pack("<BBHIIII", op, 0, 0, 0, b8, 0x55, 0)),
                (w30.RET_MAP["current_task_is_wifi_task"], pack("<I", is_wt)),
                (w30.RET_MAP["osi_sem_create"], pack("<I", sem_c)),
                (w30.RET_MAP["wifi_api_lock"], pack("<I", lret)),
                (w30.RET_MAP["wifi_get_init_state"], pack("<I", ist)),
                (w30.RET_MAP["wifi_is_stop_in_progress"], pack("<I", stp)),
                (w30.RET_MAP["pp_post"], pack("<I", pret)),
                (w30.RET_MAP["osi_sem_take"], pack("<I", stake)),
            ])
        return
    if name == "wifi_scan_start_process":
        for mode, b8, s_type, ic16, v152, v320, m97, ic116, wps, espn, saved, w12, sret in (
            (2, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, vap, 1, 0, 1, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, vap, 0, 1, 1, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, vap, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, vap, 0, 0, 1, 1, 0, 0, 0, 0, 0),
            (1, 0, 0, vap, 0, 0, 1, 0, 1, 0, 0, 0, 0),
            (1, 0, 0, vap, 0, 0, 1, 0, 0, 1, 0, 0, 0),
            (1, 1, 0, vap, 0, 0, 1, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, vap, 0, 0, 1, 0, 0, 0, 1, 0x1234, 0),
            (1, 0, 0, vap, 0, 0, 1, 0, 0, 0, 0, 0x1234, 0x101),
        ):
            yield case((cmd,), [
                *base, (nvs, bytes([mode])), (cmd + 8, bytes([b8])), (cmd + 12, pack("<I", w12)),
                (cmd + 20 + 12, pack("<I", s_type)),
                (ic + 16, pack("<I", ic16)), (ic + 116, pack("<I", ic116)),
                (vap + 152, pack("<I", v152)), (vap + 320, bytes([v320])),
                (arena + 0x3740 + 97, bytes([m97])), (arena + 0x349c, bytes([wps])),
                (arena + 0x3408, bytes([saved])),
                (w30.RET_MAP["ieee80211_espnow_get_init_flag"], pack("<I", espn)),
                (w30.RET_MAP["ieee80211_sta_scan"], pack("<I", sret)),
            ])
        return
    if name == "wifi_menuconfig_init":
        valid = bytearray(160)
        valid[4:12] = pack("<II", 52, 1)
        valid[56:64] = pack("<II", 10, 32)
        valid[64:76] = pack("<III", 1, 10, 32)
        valid[92:96] = pack("<I", 1)
        valid[112:120] = pack("<II", 6, 1)
        valid[124:128] = pack("<I", 16)
        valid[148] = 0
        valid[156:160] = pack("<I", 0x1f2f3f4f)
        def _mod(changes):
            b = bytearray(valid)
            for off, val in changes:
                b[off:off + len(val)] = val
            return bytes(b)
        for ptr, data in (
            (0, valid),
            (buf, _mod([(156, pack("<I", 0))])),
            (buf, _mod([(4, pack("<I", 50))])),
            (buf, _mod([(8, pack("<I", 2))])),
            (buf, _mod([(56, pack("<I", 1))])),
            (buf, _mod([(60, pack("<I", 2000))])),
            (buf, _mod([(64, pack("<II", 0, 0))])),
            (buf, _mod([(64, pack("<II", 0, 10))])),
            (buf, _mod([(64, pack("<III", 1, 10, 0))])),
            (buf, _mod([(64, pack("<I", 2))])),
            (buf, _mod([(124, pack("<I", 2))])),
            (buf, _mod([(112, pack("<I", 1))])),
            (buf, _mod([(92, pack("<I", 0)), (112, pack("<I", 1))])),
            (buf, _mod([(116, pack("<I", 2))])),
            (buf, _mod([(148, b"\x01")])),
            (buf, bytes(valid)),
        ):
            yield case((ptr,), [*base, (buf, data)])
        # Both edges of each range check, and the first value outside it:
        # static rx 2..32, dynamic rx <= 1024, static tx 1..64 (type 0),
        # dynamic tx 1..128 (type 1), mgmt short bufs 6..32, rx BA window 2..32.
        for changes in (
            [(56, pack("<I", 2))], [(56, pack("<I", 32))], [(56, pack("<I", 33))],
            [(60, pack("<I", 1024))], [(60, pack("<I", 1025))],
            [(64, pack("<II", 0, 1))], [(64, pack("<II", 0, 64))], [(64, pack("<II", 0, 65))],
            [(72, pack("<I", 1))], [(72, pack("<I", 128))], [(72, pack("<I", 129))],
            [(124, pack("<I", 6))], [(124, pack("<I", 32))], [(124, pack("<I", 33))],
            [(112, pack("<I", 2))], [(112, pack("<I", 32))], [(112, pack("<I", 33))],
        ):
            yield case((buf,), [*base, (buf, _mod(changes))])
        return
    if name == "ieee80211_set_phy_mode":
        nvs = arena + 0x2000
        sta_vif = arena + 0x1800
        ap_vif = arena + 0x1a00
        for ifx, band, mode, extra, cur_band, nvs_m, ic_m, nvs_e, diff1, diff2, nvs_rc, has_vif in (
            (0, 1, 7, 1, 1, 7, 7, 1, 0, 0, 0, 1),
            (0, 1, 7, 1, 1, 7, 7, 1, 1, 0, 0, 1),
            (0, 1, 7, 1, 1, 7, 7, 1, 0, 1, 0, 1),
            (0, 1, 7, 2, 1, 7, 7, 1, 0, 0, 0, 1),
            (0, 1, 3, 1, 1, 7, 7, 1, 0, 0, 0, 0),
            (0, 1, 3, 1, 2, 7, 7, 1, 0, 0, 1, 1),
            (0, 2, 7, 1, 2, 7, 5, 1, 0, 0, 0, 1),
            (1, 1, 7, 1, 1, 7, 7, 1, 0, 0, 0, 1),
            (1, 1, 7, 1, 1, 7, 7, 1, 1, 0, 0, 1),
            (1, 1, 7, 1, 1, 7, 7, 1, 0, 1, 0, 1),
            (1, 1, 7, 2, 1, 7, 7, 1, 0, 0, 0, 1),
            (1, 1, 5, 1, 1, 7, 7, 1, 0, 0, 0, 0),
            (1, 2, 7, 1, 1, 7, 5, 1, 0, 0, 0, 1),
            (2, 1, 7, 1, 1, 7, 7, 1, 0, 0, 0, 1),
        ):
            yield case((ifx, band, mode, extra), [
                *base,
                (nvs_ptr, pack("<I", nvs)),
                (w30.RET_MAP["wifi_nvs_get"], pack("<I", nvs)),
                (w30.RET_MAP["chm_get_current_band"], pack("<I", cur_band)),
                (w30.RET_MAP["wifi_nvs_compare_cfg_diff"], pack("<I", diff1)),
                (w30.RET_MAP["wifi_nvs_compare_cfg_diff2"], pack("<I", diff2)),
                (w30.RET_MAP["wifi_nvs_set"], pack("<I", nvs_rc)),
                (w30.RET_MAP["wifi_nvs_set2"], pack("<I", nvs_rc)),
                (w30.RET_MAP["wifi_nvs_commit"], pack("<I", 0)),
                (ic + 16, pack("<I", sta_vif if has_vif else 0)),
                (ic + 20, pack("<I", ap_vif if has_vif else 0)),
                (ic + 533, b"\x00"),
                (ic + 674, bytes([ic_m])),
                (ic + 676, bytes([ic_m])),
                (nvs + 156, bytes([nvs_m])),
                (nvs + 1018, bytes([nvs_m])),
                (nvs + 1185, bytes([nvs_e])),
                (nvs + 1341, bytes([nvs_e])),
            ])
        # Distinct STA and SoftAP protocol/low-rate values, so a swapped interface
        # selector reads or writes the other interface's field.
        for ifx, band, mode, extra, cur_band, sta_e, ap_e, diff2 in (
            (0, 1, 7, 1, 1, 1, 2, 0),
            (1, 1, 5, 2, 1, 1, 2, 0),
            (0, 2, 7, 1, 2, 0, 3, 1),
            (1, 2, 5, 1, 2, 3, 0, 1),
            (2, 1, 7, 1, 1, 1, 3, 0),
        ):
            yield case((ifx, band, mode, extra), [
                *base,
                (nvs_ptr, pack("<I", nvs)),
                (w30.RET_MAP["wifi_nvs_get"], pack("<I", nvs)),
                (w30.RET_MAP["chm_get_current_band"], pack("<I", cur_band)),
                (w30.RET_MAP["wifi_nvs_compare_cfg_diff"], pack("<I", 0)),
                (w30.RET_MAP["wifi_nvs_compare_cfg_diff2"], pack("<I", diff2)),
                (w30.RET_MAP["wifi_nvs_set"], pack("<I", 0)),
                (w30.RET_MAP["wifi_nvs_set2"], pack("<I", 0)),
                (w30.RET_MAP["wifi_nvs_commit"], pack("<I", 0)),
                (ic + 16, pack("<I", sta_vif)),
                (ic + 20, pack("<I", ap_vif)),
                (ic + 533, b"\x00"),
                (ic + 674, bytes([5])),
                (ic + 676, bytes([7])),
                (nvs + 156, bytes([7])),
                (nvs + 1018, bytes([5])),
                (nvs + 1185, bytes([sta_e])),
                (nvs + 1341, bytes([ap_e])),
            ])
        return
    if name == "wifi_send_mgmt_frame":
        vif = arena + 0x1800
        node = arena + 0x1a00
        eb = arena + 0x1c00
        eb_hdr = arena + 0x1d00
        for ifx, has_vif, has_node, subtype, length, status, qret, addret, mgmt_rc, pmf, key, rob, get_eb, out_rc in (
            (0, 1, 0, 0xb0, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0),  # null node -> 261
            (1, 1, 0, 0xb0, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0),  # AP search null -> 261
            (1, 1, 1, 0xb0, 4, 0, 1, 0, 0, 0, 0, 0, 0, 0),  # AP AUTH in list -> 0
            (1, 1, 1, 0xc0, 4, 0, 1, 0, 0, 0, 0, 0, 0, 0),  # AP DEAUTH in list -> 0
            (1, 1, 1, 0x10, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0),  # AP ASSOC_RESP status=0 -> send_mgmt ok
            (1, 1, 1, 0x10, 4, 1, 1, 0, 0, 0, 0, 0, 0, 0),  # AP ASSOC_RESP status=1 in list -> 0
            (1, 1, 1, 0x30, 4, 1, 0, 0, 1, 0, 0, 0, 0, 0),  # AP REASSOC_RESP status=1, add ok, send_mgmt fail -> del
            (1, 1, 1, 0x10, 4, 0, 0, 0, 1, 0, 0, 0, 0, 0),  # AP ASSOC_RESP status=0, send_mgmt fail -> s3==0
            (2, 1, 1, 0xd0, 4, 0, 0, 0, 0, 1, 0, 0, eb, 0), # ifx=2, pmf=1, key=0 -> normal
            (1, 1, 1, 0xd0, 6, 0, 0, 0, 0, 1, 1, 0, eb, 1), # ifx=1, subtype=0xd0, rob=0, out_rc=1 -> s3==0
            (1, 1, 1, 0xb0, 6, 0, 0, 0, 0, 1, 1, 1, eb, 1), # robust AUTH output fail -> del
            (1, 1, 1, 0xb0, 6, 0, 0, 0, 0, 1, 1, 1, eb, 0),  # robust mgmt frame ok + add_in_mac_list
            (1, 1, 1, 0xc0, 6, 0, 0, 0, 0, 1, 1, 1, eb, 1),  # robust DEAUTH output fail -> del
            (0, 1, 1, 0xd0, 6, 5, 0, 0, 0, 1, 1, 1, 0, 0),   # robust alloc fail -> 257
            (0, 1, 1, 0xd0, 0, 0, 0, 0, 0, 0, 0, 0, eb, 0),  # normal getmgtframe len=0
            (0, 1, 1, 0xd0, 6, 2, 0, 0, 0, 0, 0, 0, 0, 0),   # normal getmgtframe fail -> 257
        ):
            req = bytearray(64)
            req[20:24] = pack("<I", ifx)
            req[24] = subtype
            req[28:32] = pack("<I", length)
            req[32:38] = b"\xaa\xbb\xcc\xdd\xee\xff"
            req[38:44] = bytes([status, 1, 2, 3, 4, 5])
            yield case((cmd,), [
                *base,
                (cmd, bytes(req)),
                (ic + 16, pack("<I", vif if (has_vif and ifx == 0) else 0)),
                (ic + 20, pack("<I", vif if (has_vif and ifx != 0) else 0)),
                (vif + 228, pack("<I", node if has_node else 0)),
                (w30.RET_MAP["cnx_node_search"], pack("<I", node if has_node else 0)),
                (node + 12, pack("<I", key)),
                (node + 763, bytes([pmf])),
                (eb + 44, pack("<I", eb_hdr)),
                (eb_hdr, pack("<I", 0)),
                (w30.RET_MAP["hostap_query_mac_in_list"], pack("<I", qret)),
                (w30.RET_MAP["hostap_add_in_mac_list"], pack("<I", addret)),
                (w30.RET_MAP["ieee80211_send_mgmt"], pack("<I", mgmt_rc)),
                (w30.RET_MAP["ieee80211_is_robust_mgmt_frm"], pack("<I", rob)),
                (w30.RET_MAP["ieee80211_get_robustmgtframe"], pack("<I", get_eb)),
                (w30.RET_MAP["ieee80211_getmgtframe"], pack("<I", get_eb)),
                (w30.RET_MAP["ieee80211_mgmt_output"], pack("<I", out_rc)),
            ])
        return
    if name == "wifi_connect_process":
        nvs = arena + 0x2000
        for mode, rmac_en, mesh, wps, espn, saved, ssid_len, match_slot, ic750, valid1, valid2 in (
            (0, 0, 0, 0, 0, 0, 4, -1, 0, 0, 0),  # bad mode -> 0x3005
            (1, 0, 0, 0, 0, 0, 4, -1, 0, 0, 0),  # rmac disabled -> sta_connect
            (1, 1, 1, 0, 0, 0, 4, -1, 0, 0, 0),  # mesh active -> sta_connect
            (1, 1, 0, 1, 0, 0, 4, -1, 0, 0, 0),  # wps active -> sta_connect
            (1, 1, 0, 0, 1, 0, 4, -1, 0, 0, 0),  # espnow active -> log + sta_connect
            (1, 1, 0, 0, 0, 1, 0, -1, 0, 0, 0),  # saved=1, empty ssid -> random mac
            (1, 1, 0, 0, 0, 0, 4, 0, 1, 1, 1),   # match slot 0, ic750=1, valid mac -> reuse mac
            (1, 1, 0, 0, 0, 0, 4, 2, 0, 1, 1),   # match slot 2, ic750=0 -> gen rand mac & save
            (1, 1, 0, 0, 0, 0, 4, 1, 1, 0, 0),   # match slot 1, invalid mac both -> fallback random
            (1, 1, 0, 0, 0, 0, 4, -1, 0, 1, 1),  # no match, free slot 0 -> gen rand mac & save
            (1, 1, 0, 0, 0, 0, 33, -1, 0, 1, 1), # ssid_len > 32 -> fallback random
            (1, 1, 0, 0, 0, 0, 4, -3, 0, 1, 1),  # same len 4, diff bytes -> memcmp != 0
            (3, 1, 0, 0, 0, 0, 4, -2, 0, 1, 1),  # no match, all 5 slots full -> fallback random
        ):
            nvs_mem = bytearray(1024)
            nvs_mem[0] = mode
            nvs_mem[4:8] = pack("<I", ssid_len)
            nvs_mem[8:12] = b"Test"
            if match_slot == -2:
                for i in range(5):
                    nvs_mem[160 + i * 140:164 + i * 140] = pack("<I", 5)
                    nvs_mem[164 + i * 140:169 + i * 140] = b"Other"
            elif match_slot == -3:
                nvs_mem[160:164] = pack("<I", 4)
                nvs_mem[164:168] = b"Diff"
            elif match_slot >= 0:
                nvs_mem[160 + match_slot * 140:164 + match_slot * 140] = pack("<I", ssid_len)
                nvs_mem[164 + match_slot * 140:164 + match_slot * 140 + 4] = b"Test"
            yield case((), [
                *base,
                (nvs_ptr, pack("<I", nvs)),
                (nvs, bytes(nvs_mem)),
                (w30.RET_MAP["wifi_nvs_get"], pack("<I", nvs)),
                (arena + 0x3740 + 97, bytes([rmac_en, 15])),
                (ic + 116, pack("<I", mesh)),
                (ic + 491, b"\x02"),
                (ic + 526, b"\x11\x22\x33\x44\x55\x66"),
                (ic + 720, b"\x02\x11\x22\x33\x44\x55" * 5),
                (ic + 750, bytes([ic750] * 5)),
                (arena + 0x349c, bytes([wps])),
                (arena + 0x3408, bytes([saved])),
                (w30.RET_MAP["ieee80211_espnow_get_init_flag"], pack("<I", espn)),
                (w30.RET_MAP["is_valid_sta_mac"], pack("<I", valid1)),
                (w30.RET_MAP["is_valid_sta_mac2"], pack("<I", valid2)),
                (w30.RET_MAP["ieee80211_sta_connect"], pack("<I", 0)),
            ])
        # SSID lengths 1 and 32 (both ends of the accepted range) through the saved-slot
        # match, the free-slot search and the reuse/new-MAC paths; and a full cache whose
        # word just past the fifth entry is nonzero, so the search stops at five slots.
        ssid32 = bytes(range(0x41, 0x61))
        for ssid, match_slot, ic750, tail in (
            (b"T", 1, 0, 0), (b"T", 3, 1, 0), (b"T", -1, 0, 0),
            (ssid32, 2, 0, 0), (ssid32, 4, 1, 0), (ssid32, -1, 0, 0),
            (b"Test", -2, 0, 0x5a5a5a5a),
        ):
            nvs_mem = bytearray(1024)
            nvs_mem[0] = 1
            nvs_mem[4:8] = pack("<I", len(ssid))
            nvs_mem[8:8 + len(ssid)] = ssid
            if match_slot == -2:
                for i in range(5):
                    nvs_mem[160 + i * 140:164 + i * 140] = pack("<I", 5)
                    nvs_mem[164 + i * 140:169 + i * 140] = b"Other"
                nvs_mem[860:864] = pack("<I", tail)
            elif match_slot >= 0:
                nvs_mem[160 + match_slot * 140:164 + match_slot * 140] = pack("<I", len(ssid))
                nvs_mem[164 + match_slot * 140:164 + match_slot * 140 + len(ssid)] = ssid
            yield case((), [
                *base,
                (nvs_ptr, pack("<I", nvs)),
                (nvs, bytes(nvs_mem)),
                (w30.RET_MAP["wifi_nvs_get"], pack("<I", nvs)),
                (arena + 0x3740 + 97, bytes([1, 15])),
                (ic + 116, pack("<I", 0)),
                (ic + 491, b"\x02"),
                (ic + 526, b"\x11\x22\x33\x44\x55\x66"),
                (ic + 720, b"\x02\x11\x22\x33\x44\x55" * 5),
                (ic + 750, bytes([ic750] * 5)),
                (arena + 0x349c, bytes([0])),
                (arena + 0x3408, bytes([0])),
                (w30.RET_MAP["ieee80211_espnow_get_init_flag"], pack("<I", 0)),
                (w30.RET_MAP["is_valid_sta_mac"], pack("<I", 1)),
                (w30.RET_MAP["is_valid_sta_mac2"], pack("<I", 1)),
                (w30.RET_MAP["ieee80211_sta_connect"], pack("<I", 0)),
            ])
        # Re-entrant app log hook (log_reentry.py; COORDINATOR-NOTES "2026-12-21 rulings: log-hook
        # re-entry cases"). The stored STA SSID ("Test", length 4) is in no saved-AP slot, so the
        # WARNING log at 0x21c (level 2) runs the app's hook, which calls
        # esp_wifi_set_config(WIFI_IF_STA) inline. Retail's handler chain runs: wifi_set_config_process
        # (STA arm) -> wifi_station_set_config_local_2.constprop.0, both retail bodies linked into the
        # image (log_reentry.NESTED), on this machine's state. local_2 stores the new SSID length at
        # g_wifi_nvs+4 (+0x40, strnlen clamped to 32); after the hook, .L818 finds the empty slot 0
        # and 0x264 re-reads that length:
        #   - an empty SSID (the app clears the STA config) stores 0: 0x26e taken, no MAC is saved;
        #   - the control, SSID "Other" (length 5): 0x26e falls through and slot 0 is stored.
        # wpa_funcs (g_ic+436) is registered, as after esp_wifi_init; its +88 (wpa_config_done) and
        # +104 slots are stubs. The STA interface exists (g_ic+16) and is not connecting (+320 is
        # not 1, so the STA arm does not refuse at 0x3c). Plumbing not executed (ruling 2026-12-21, log_reentry.py): the heap
        # request, pm_wake_up/pm_wake_done and the request's free touch no state this body reads.
        wpa = arena + 0x1900
        vif = arena + 0x1800
        for ssid in (b"", b"Other"):
            nvs_mem = bytearray(1280)
            nvs_mem[0] = 1
            nvs_mem[4:8] = pack("<I", 4)
            nvs_mem[8:12] = b"Test"
            args, mem = case((), [
                *base,
                (nvs_ptr, pack("<I", nvs)),
                (nvs, bytes(nvs_mem)),
                (w30.RET_MAP["wifi_nvs_get"], pack("<I", nvs)),
                (arena + 0x3740 + 64, pack("<I", 0)),
                (arena + 0x3740 + 97, bytes([1, 15])),
                (ic + 16, pack("<I", vif)),
                (vif + 320, b"\x00"),
                (ic + 116, pack("<I", 0)),
                (ic + 436, pack("<I", wpa)),
                (ic + 533, b"\x00"),
                (wpa + 88, pack("<I", _cb("wpa_cb_88"))),
                (wpa + 104, pack("<I", _cb("wpa_cb_104"))),
                (ic + 491, b"\x02"),
                (ic + 526, b"\x11\x22\x33\x44\x55\x66"),
                (ic + 720, b"\x02\x11\x22\x33\x44\x55" * 5),
                (ic + 750, bytes(5)),
                (arena + 0x349c, bytes([0])),
                (arena + 0x3408, bytes([0])),
                (w30.RET_MAP["ieee80211_espnow_get_init_flag"], pack("<I", 0)),
                (w30.RET_MAP["is_valid_sta_mac"], pack("<I", 1)),
                (w30.RET_MAP["is_valid_sta_mac2"], pack("<I", 1)),
                (w30.RET_MAP["ieee80211_sta_connect"], pack("<I", 0)),
                # the nested call's callees: NVS writes succeed, no SAE/WPA3, no valid saved PMK
                (w30.RET_MAP["wifi_nvs_set"], pack("<I", 0)),
                (w30.RET_MAP["wifi_nvs_set2"], pack("<I", 0)),
                (w30.RET_MAP["wifi_nvs_set_fail_at"], pack("<I", 0)),
                (w30.RET_MAP["wifi_nvs_commit"], pack("<I", 0)),
                (w30.RET_MAP["map_wifi_config_sae_pwe_to_supp"], pack("<I", 0)),
                (w30.RET_MAP["sta_is_wpa3_enabled"], pack("<I", 0)),
                (w30.RET_MAP["wifi_pmk_is_valid"], pack("<I", 0)),
            ])
            conf = bytearray(184)  # wifi_sta_config_t: esp_wifi_set_config copies 184 bytes
            conf[0:len(ssid)] = ssid
            mem = CaseMemory(mem)
            mem.log_reentry = {"ordinal": 1, "api": "esp_wifi_set_config", "ifx": 0, "conf": bytes(conf).hex()}
            yield args, mem
        return
    if name == "wifi_station_set_config_local_2":
        nvs = arena + 0x2000
        def _sta_local2_case(bssid_set, auth, flags, cfg64, ic514, old_ssid_mode, fail_at,
                             full_creds=False, nvs_fill=0, flags2=0x00600005, rmac_valid=None, slot_pmk=None):
            cfg = bytearray(192)
            cfg[0:5] = b"MyAP\x00"
            cfg[32:41] = b"password\x00"
            if full_creds:  # 32-byte SSID and 64-byte password, neither NUL-terminated
                cfg[0:32] = bytes(range(0x41, 0x61))
                cfg[32:96] = bytes(range(0x61, 0x61 + 64))
            cfg[96:100] = pack("<I", 1)
            cfg[100] = bssid_set
            cfg[101:107] = b"\xaa\xbb\xcc\xdd\xee\xff"
            cfg[107] = 6
            cfg[108:110] = pack("<H", 3)
            cfg[112:116] = pack("<I", 1)
            cfg[116] = 0xc0
            cfg[120:124] = pack("<I", auth)
            cfg[128:132] = pack("<I", flags)
            cfg[136:140] = pack("<I", 2)
            cfg[140:144] = pack("<I", 3)
            cfg[144:148] = pack("<I", flags2)
            cfg[151:156] = b"h2eid"
            nvs_mem = bytearray([nvs_fill]) * 1280
            if old_ssid_mode == 1:
                nvs_mem[160 + 140:164 + 140] = pack("<I", 3)
                nvs_mem[164 + 140:167 + 140] = b"Old"
            elif old_ssid_mode == 2:
                nvs_mem[160 + 140:164 + 140] = pack("<I", 4)
                nvs_mem[164 + 140:168 + 140] = b"MyAP"
            elif old_ssid_mode == 3:
                nvs_mem[160 + 140:164 + 140] = pack("<I", 4)
                nvs_mem[164 + 140:168 + 140] = b"Diff"
            elif old_ssid_mode == 4:  # a one-byte saved SSID that differs
                nvs_mem[160 + 140:164 + 140] = pack("<I", 1)
                nvs_mem[164 + 140:165 + 140] = b"Z"
            if slot_pmk is not None:  # saved-AP record 1 already holds a PMK
                nvs_mem[160 + 140 + 107:160 + 140 + 139] = slot_pmk
            return case((cmd, 1), [
                *base,
                (cmd, bytes(cfg)),
                (nvs_ptr, pack("<I", nvs)),
                (nvs, bytes(nvs_mem)),
                (w30.RET_MAP["wifi_nvs_get"], pack("<I", nvs)),
                (w30.RET_MAP["map_wifi_config_sae_pwe_to_supp"], pack("<I", 2)),
                (w30.RET_MAP["wifi_nvs_set"], pack("<I", 0)),
                (w30.RET_MAP["wifi_nvs_set2"], pack("<I", 0)),
                (w30.RET_MAP["wifi_nvs_set_fail_at"], pack("<I", fail_at)),
                (w30.RET_MAP["wifi_nvs_commit"], pack("<I", 0)),
                (arena + 0x3740 + 64, pack("<I", cfg64)),
                (ic + 514, bytes([ic514])),
                (ic + 533, b"\x00"),
                *([] if rmac_valid is None else [(ic + 0x2ee, bytes(rmac_valid))]),
            ])
        for args in (
            (0, 3, 0, 0, 0, 0, 0),
            (1, 9, 0, 0, 1, 1, 0),
            (1, 11, 0x007f0011, 0x800, 0, 2, 0),
            (0, 12, 0x00100010, 0, 0, 3, 0),
        ):
            yield _sta_local2_case(*args)
        for fail_at in range(1, 28):
            yield _sta_local2_case(1, 3, 0x007f0011, 0x800, 0, 2, fail_at)
        # Full-length credentials over a non-zero NVS cache, so every copy length
        # and the password terminator are visible.
        yield _sta_local2_case(1, 3, 0, 0, 0, 0, 0, full_creds=True, nvs_fill=0x5a)
        yield _sta_local2_case(1, 3, 0, 0x800, 1, 2, 0, full_creds=True, nvs_fill=0xa5)
        # A saved PMK that is kept (reset_nvs_pmk clear): the BSSID copy is exactly six bytes.
        yield _sta_local2_case(1, 3, 0, 0, 0, 2, 0, slot_pmk=bytes(range(0x80, 0xa0)))
        # OWE threshold with owe_enabled (bit 20) set: no warning. Bits 19 and 21 clear.
        yield _sta_local2_case(0, 9, 0x00100000, 0x800, 0, 0, 0)
        yield _sta_local2_case(0, 9, 0x00100000, 0, 0, 0, 0)
        # owe_enabled clear with neighbouring bits 19 and 21 set: still warns.
        yield _sta_local2_case(0, 9, 0x00280000, 0, 0, 0, 0)
        # One-byte saved SSID that differs: the rmac cache entry is invalidated.
        yield _sta_local2_case(0, 3, 0, 0, 0, 4, 0, rmac_valid=[1, 1, 1, 1, 1])
        yield _sta_local2_case(0, 3, 0, 0, 0, 2, 0, rmac_valid=[1, 1, 1, 1, 1])
        # max-bandwidth flags clear, and each alone.
        for f2 in (0, 0x00200000, 0x00400000):
            yield _sta_local2_case(0, 3, 0, 0, 0, 0, 0, flags2=f2)
        # Saved SSID of the same length that differs (memcmp != 0 at +0x444), with a threshold
        # authmode wifi_set_config_process accepts. The base case with this saved SSID uses
        # authmode 12, which the only caller rejects (+0x130..0x140) before calling this body.
        yield _sta_local2_case(0, 3, 0x00100010, 0, 0, 3, 0)
        return
    if name == "wifi_set_config_process":
        nvs = arena + 0x2000
        vif = arena + 0x1800
        wpa = arena + 0x1900
        n802 = arena + 0x1a00
        def _mk_cfg_req(ifx=0, ssid=b"MyAP", pwd=b"12345678\x00", scan_m=0, bssid_set=0,
                        bssid=b"\x11\x22\x33\x44\x55\x66", ch=0, listen=3, sort=0, rssi=0xc0,
                        auth=3, pmf_cap=1, pmf_req=0, flags=0, pwe=2, sae_h2e=0, fail_r=0,
                        h2eid=b"h2eid", rrm=0, btm=0, mbo=0, ft=0, owe=0, tdisable=0):
            req = bytearray(224)
            req[8] = ifx
            req[20:20 + len(ssid)] = ssid
            req[52:52 + len(pwd)] = pwd
            req[116:120] = pack("<I", scan_m)
            req[120] = bssid_set
            req[121:127] = bssid
            req[127] = ch
            req[128:130] = pack("<H", listen)
            req[132:136] = pack("<I", sort)
            req[136] = rssi
            req[140:144] = pack("<I", auth)
            req[148] = pmf_cap
            req[149] = pmf_req
            req[150:152] = pack("<H", flags)
            req[156:160] = pack("<I", pwe)
            req[160:164] = pack("<I", sae_h2e)
            req[164:168] = pack("<I", (fail_r & 0xff) | (rrm << 21) | (btm << 22))
            req[171:171 + len(h2eid)] = h2eid
            return req
        def _mk_nvs(mode=1, ssid=b"MyAP", pwd=b"12345678\x00", bssid_set=0,
                    bssid=b"\x11\x22\x33\x44\x55\x66", ch=0, listen=3, scan_m=0, sort=0,
                    rssi=0xc0, auth=3, pmf_cap=1, pmf_req=0, pwe=2, sae_h2e=0, fail_r=0,
                    h2eid=b"h2eid", flags=0, rrm=0, btm=0, slot_ssid=b"MyAP", slot_pwd=b"12345678\x00",
                    all_full=False):
            nm = bytearray(1280)
            nm[0] = mode
            nm[8:8 + len(ssid)] = ssid
            nm[47:47 + len(pwd)] = pwd
            nm[144] = ch
            nm[146] = bssid_set
            nm[147:153] = bssid
            nm[154:156] = pack("<H", listen)
            nm[860] = scan_m
            nm[861] = sort
            nm[862] = rssi
            nm[863] = auth
            nm[864] = pmf_cap
            nm[865] = pmf_req
            nm[866] = (flags >> 0) & 1
            nm[867] = (flags >> 1) & 1
            nm[868] = (flags >> 2) & 1
            nm[1044] = (flags >> 3) & 1
            nm[1045] = (flags >> 4) & 1
            nm[1046] = (flags >> 5) & 1
            nm[1047] = pwe & 0xff
            nm[1048] = sae_h2e & 0xff
            nm[1140] = fail_r & 0xff
            nm[1149:1149 + len(h2eid)] = h2eid
            nm[1192] = (flags >> 6) & 1
            nm[1193] = rrm & 1
            nm[1194] = btm & 1
            if all_full:
                for i in range(5):
                    nm[160 + i * 140:164 + i * 140] = pack("<I", 5)
                    nm[164 + i * 140:169 + i * 140] = b"Other"
            elif slot_ssid is not None:
                nm[160:164] = pack("<I", len(slot_ssid))
                nm[164:164 + len(slot_ssid)] = slot_ssid
                nm[196:196 + len(slot_pwd)] = slot_pwd
            return nm
        def _yield_sc(req, nm, has_vif=1, vif_320=0, vif_152=1, mesh=1, has_wpa=1, has_cb104=1,
                      has_n802_208=1, pwe_ret=2, wpa3=1, pmk_ok=1, local2_rc=0, str1=5, str2=5, ovw=5):
            return case((cmd,), [
                *base,
                (cmd, bytes(req)),
                (nvs_ptr, pack("<I", nvs)),
                (nvs, bytes(nm)),
                (w30.RET_MAP["wifi_nvs_get"], pack("<I", nvs)),
                (w30.RET_MAP["map_wifi_config_sae_pwe_to_supp"], pack("<I", pwe_ret)),
                (w30.RET_MAP["sta_is_wpa3_enabled"], pack("<I", wpa3)),
                (w30.RET_MAP["wifi_pmk_is_valid"], pack("<I", pmk_ok)),
                (w30.RET_MAP["wifi_station_set_config_local_2"], pack("<I", local2_rc)),
                (w30.RET_MAP["cnx_get_authtype_strength"], pack("<I", str1)),
                (w30.RET_MAP["n80211_cb_208"], pack("<I", 0)),
                (ic + 16, pack("<I", vif if has_vif else 0)),
                (ic + 116, pack("<I", mesh)),
                (ic + 436, pack("<I", wpa if has_wpa else 0)),
                (ic + 533, b"\x00"),
                (vif + 152, pack("<I", vif_152)),
                (vif + 320, bytes([vif_320])),
                (wpa + 88, pack("<I", _cb("wpa_cb_88"))),
                (wpa + 104, pack("<I", _cb("wpa_cb_104") if has_cb104 else 0)),
                (arena + 0x848, pack("<I", n802)),
                (n802 + 208, pack("<I", _cb("n80211_cb_208") if has_n802_208 else 0)),
                (arena + 0x348c, bytes([ovw])),
            ])
        # Cover all branches: ifx/vif/mesh/mode/pwe/rssi/listen/auth/pwd/flags/wpa3/same_nvs diffs/slot diffs/wpa/ovw
        yield _yield_sc(_mk_cfg_req(ifx=2), _mk_nvs())
        yield _yield_sc(_mk_cfg_req(ifx=1), _mk_nvs(), has_n802_208=1)
        yield _yield_sc(_mk_cfg_req(ifx=1), _mk_nvs(), has_n802_208=0)
        yield _yield_sc(_mk_cfg_req(), _mk_nvs(), vif_320=1)
        yield _yield_sc(_mk_cfg_req(ssid=b""), _mk_nvs(), has_vif=0, mesh=1)
        yield _yield_sc(_mk_cfg_req(ssid=b""), _mk_nvs(), has_vif=1, vif_152=5, mesh=1)
        yield _yield_sc(_mk_cfg_req(ssid=b""), _mk_nvs(), has_vif=1, vif_152=1, mesh=0)
        yield _yield_sc(_mk_cfg_req(ssid=b""), _mk_nvs(), has_vif=1, vif_152=1, mesh=1)
        yield _yield_sc(_mk_cfg_req(), _mk_nvs(mode=2))
        yield _yield_sc(_mk_cfg_req(), _mk_nvs(), pwe_ret=0xffffffff)
        yield _yield_sc(_mk_cfg_req(rssi=5, listen=0, auth=17), _mk_nvs())
        yield _yield_sc(_mk_cfg_req(auth=11), _mk_nvs())
        yield _yield_sc(_mk_cfg_req(auth=0, pwd=b"12345678\x00", flags=0x14, pmf_cap=0), _mk_nvs(), wpa3=0)
        yield _yield_sc(_mk_cfg_req(auth=0, pwd=b"\x00", flags=0x50), _mk_nvs(), wpa3=0)
        yield _yield_sc(_mk_cfg_req(auth=9, pwd=b"\x00", flags=0x10), _mk_nvs(), str1=5)
        yield _yield_sc(_mk_cfg_req(auth=3, pwd=b"\x00", flags=0x10), _mk_nvs(), str1=10)
        yield _yield_sc(_mk_cfg_req(), _mk_nvs(), has_wpa=0, pmk_ok=1)
        yield _yield_sc(_mk_cfg_req(), _mk_nvs(), has_wpa=1, pmk_ok=0)
        yield _yield_sc(_mk_cfg_req(), _mk_nvs(slot_ssid=b"Diff"), local2_rc=1)
        yield _yield_sc(_mk_cfg_req(), _mk_nvs(all_full=True), ovw=5)
        yield _yield_sc(_mk_cfg_req(), _mk_nvs(all_full=True), ovw=2)
        # NVS comparison single-field diffs (cover every branch 0x286..0x3c6)
        for kwargs in (
            {"bssid_set": 1, "bssid": b"\xaa\xbb\xcc\xdd\xee\xff"},
            {"bssid_set": 1},
            {"ch": 6},
            {"scan_m": 1},
            {"sort": 1},
            {"auth": 4},
            {"rssi": 0xd0},
            {"listen": 5},
            {"pmf_cap": 2},
            {"pmf_req": 1},
            {"flags": 0x01},
            {"flags": 0x04},
            {"flags": 0x08},
            {"flags": 0x10},
            {"flags": 0x20},
            {"fail_r": 1},
            {"pwe": 3},
            {"sae_h2e": 1},
            {"h2eid": b"other"},
            {"flags": 0x40},
            {"flags": 0x02},
            {"rrm": 1},
            {"btm": 1},
        ):
            req_d = _mk_cfg_req(**kwargs)
            nm_d = _mk_nvs(bssid_set=1 if "bssid" in kwargs else 0,
                           ch=6 if kwargs == {"ch": 6} else 0)
            if kwargs == {"ch": 6}:
                nm_d[144] = 7
            if kwargs == {"bssid_set": 1}:
                nm_d[146] = 0
            if kwargs == {"pwe": 3}:
                yield _yield_sc(req_d, nm_d, pwe_ret=3)
            else:
                yield _yield_sc(req_d, nm_d)
        # bssid_set=1 exact match + ch=6 exact match + flags bit2 diff with bit0/bit1 matched
        yield _yield_sc(_mk_cfg_req(bssid_set=1, ch=6), _mk_nvs(bssid_set=1, ch=6))
        yield _yield_sc(_mk_cfg_req(flags=0x04), _mk_nvs(flags=0x03))
        # Slot comparison diffs (0x414, 0x44e, 0x458, 0x464, 0x476, 0x482, 0x4dc)
        yield _yield_sc(_mk_cfg_req(), _mk_nvs(slot_pwd=b"DiffPass"), has_cb104=0)
        yield _yield_sc(_mk_cfg_req(), _mk_nvs(slot_pwd=b"DiffPass"), has_cb104=1)
        yield _yield_sc(_mk_cfg_req(h2eid=b"other"), _mk_nvs())
        yield _yield_sc(_mk_cfg_req(), _mk_nvs(), pwe_ret=3)
        yield _yield_sc(_mk_cfg_req(sae_h2e=1), _mk_nvs())
        yield _yield_sc(_mk_cfg_req(flags=0x08), _mk_nvs())
        yield _yield_sc(_mk_cfg_req(flags=0x10), _mk_nvs())
        # Boundaries found by the round-3 mutation sweep: an RSSI threshold of 0
        # is replaced by -127, threshold authmode 16 is accepted, a 7-byte
        # password keeps the OPEN threshold, a 32-byte SSID matches its saved
        # record, and both saved-AP scans stop after five records (the bytes
        # after record 4 read as a zero length here).
        yield _yield_sc(_mk_cfg_req(rssi=0), _mk_nvs())
        yield _yield_sc(_mk_cfg_req(auth=16), _mk_nvs())
        yield _yield_sc(_mk_cfg_req(auth=0, pwd=b"1234567\x00"), _mk_nvs())
        yield _yield_sc(_mk_cfg_req(ssid=b"S" * 32), _mk_nvs(ssid=b"S" * 32, slot_ssid=b"S" * 32))
        yield _yield_sc(_mk_cfg_req(), _mk_nvs(all_full=True, rssi=0, auth=0), ovw=2)
        yield _yield_sc(_mk_cfg_req(ssid=b""), _mk_nvs(all_full=True, rssi=0, auth=0), mesh=0)
        # Password checks read password[0] only: a one-byte password with a WPA2
        # threshold logs nothing, an empty password followed by stray bytes still
        # logs the zero-length warning, and OWE with a one-byte password warns
        # even when the threshold strength does not exceed OWE's.
        yield _yield_sc(_mk_cfg_req(auth=3, pwd=b"a\x00"), _mk_nvs())
        yield _yield_sc(_mk_cfg_req(auth=3, pwd=b"\x00x\x00"), _mk_nvs())
        yield _yield_sc(_mk_cfg_req(auth=0, pwd=b"a\x00", flags=0x10), _mk_nvs(), str1=5)
        # The free-slot scan starts at slot 0: with no saved record matching and
        # slot 0 empty (length 0, or erased 0xffffffff) the config goes to slot 0.
        yield _yield_sc(_mk_cfg_req(), _mk_nvs(slot_ssid=None))
        nm_erased = _mk_nvs(slot_ssid=None)
        nm_erased[160:164] = pack("<I", 0xffffffff)
        yield _yield_sc(_mk_cfg_req(), nm_erased)
        return
    if name == "wifi_softap_set_config":
        nvs = arena + 0x2000
        sta_vif = arena + 0x1800
        ap_vif = arena + 0x1900
        bss = arena + 0x1980
        wpa = arena + 0x1a00
        n802 = arena + 0x1b00
        country = arena + 0x1c00
        def _ap_case(ptr_ok=1, mode=2, ssid=b"MyAP", ssid_len=4, auth=3, pwd=b"12345678\x00",
                     ch=6, hidden=0, max_conn=4, bcn=100, pairwise=4, pmf_req=0, cfg64=0x411,
                     flags=0, dtim=3, max_idle=1, gtk_rekey=0, same_nvs=0, nvs_diff=None,
                     ch_ok=1, sta_conn=0, sta_has_bss=1, sta_state=5, band_ret=1, pmk_ok=0,
                     hex_rc=0, fail_at=0, has_ap_vif=1, has_wpa80=1, has_n200=1, has_n204=1,
                     has_pbkdf2=1, diff1=0, diff2=0, commit_rc=0, pwe_ret=2, ch_ok2=1, bss_ch=6,
                     adjust_rc=0, cfg_extra=(), nvs_extra=()):
            cfg = bytearray(160)
            cfg[0:len(ssid)] = ssid
            cfg[32:32 + len(pwd)] = pwd
            cfg[96] = ssid_len
            cfg[97] = ch
            cfg[100:104] = pack("<I", auth)
            cfg[104] = hidden
            cfg[105] = max_conn
            cfg[106:108] = pack("<H", bcn)
            cfg[108] = dtim
            cfg[109] = max_idle
            cfg[112:116] = pack("<I", pairwise)
            cfg[118] = pmf_req
            cfg[120:124] = pack("<I", 2)
            cfg[124:128] = pack("<I", flags)
            cfg[126:128] = pack("<H", gtk_rekey)
            nvs_mem = bytearray(1408)
            nvs_mem[0] = mode
            nvs_mem[1028:1031] = b"US\x00"
            if same_nvs:
                nvs_mem[872:876] = pack("<I", len(ssid))
                nvs_mem[876:876 + len(ssid)] = ssid
                nvs_mem[1200:1204] = pack("<I", len(ssid))
                nvs_mem[1204:1204 + len(ssid)] = ssid
                nvs_mem[914:914 + len(pwd)] = pwd
                nvs_mem[1236:1236 + len(pwd)] = pwd
                nvs_mem[1011] = ch
                nvs_mem[1012] = auth
                nvs_mem[1013] = hidden
                nvs_mem[1014] = max_conn
                nvs_mem[1016:1018] = pack("<H", bcn)
                nvs_mem[1022] = pmf_req
                nvs_mem[1025] = (flags >> 1) & 1
                nvs_mem[1026:1028] = pack("<H", 0)
                nvs_mem[1196] = pwe_ret & 0xff
                nvs_mem[1340] = flags & 1
                nvs_mem[1348] = (flags >> 2) & 1
                if nvs_diff:
                    off, val = nvs_diff
                    nvs_mem[off:off + len(val)] = val
            # Raw overrides, applied last (empty for the original cases).
            for off, val in cfg_extra:
                cfg[off:off + len(val)] = val
            for off, val in nvs_extra:
                nvs_mem[off:off + len(val)] = val
            return case((cmd if ptr_ok else 0,), [
                *base,
                (cmd, bytes(cfg)),
                (nvs_ptr, pack("<I", nvs)),
                (nvs, bytes(nvs_mem)),
                (country, b"US\x00"),
                (w30.RET_MAP["wifi_nvs_get"], pack("<I", nvs)),
                (w30.RET_MAP["map_wifi_config_sae_pwe_to_supp"], pack("<I", pwe_ret)),
                (w30.RET_MAP["wifi_nvs_set"], pack("<I", 0)),
                (w30.RET_MAP["wifi_nvs_set2"], pack("<I", 0)),
                (w30.RET_MAP["wifi_nvs_set_fail_at"], pack("<I", fail_at)),
                (w30.RET_MAP["wifi_nvs_commit"], pack("<I", commit_rc)),
                (w30.RET_MAP["wifi_nvs_compare_cfg_diff"], pack("<I", diff1)),
                (w30.RET_MAP["wifi_nvs_compare_cfg_diff2"], pack("<I", diff2)),
                (w30.RET_MAP["wifi_pmk_is_valid"], pack("<I", pmk_ok)),
                (w30.RET_MAP["hexstr2bin"], pack("<I", hex_rc)),
                (w30.RET_MAP["ieee80211_regdomain_ap_min_chan"], pack("<I", 1)),
                (w30.RET_MAP["ieee80211_regdomain_ap_max_chan"], pack("<I", 11)),
                (w30.RET_MAP["ieee80211_regdomain_check_ap_channel"], pack("<I", ch_ok)),
                (w30.RET_MAP["chm_get_band_from_chan"], pack("<I", band_ret)),
                (w30.RET_MAP["chm_get_band_from_chan2"], pack("<I", band_ret)),
                (w30.RET_MAP["ieee80211_adjust_2nd_chan"], pack("<I", adjust_rc)),
                (w30.RET_MAP["ieee80211_regdomain_get_country"], pack("<I", country)),
                (w30.RET_MAP["band2str"], pack("<I", country)),
                (w30.RET_MAP["wifi_softap_max_support_num"], pack("<I", 4)),
                (w30.RET_MAP["n80211_cb_200"], pack("<I", 0)),
                (w30.RET_MAP["n80211_cb_204"], pack("<I", 0)),
                (w30.RET_MAP["pbkdf2_cb"], pack("<I", 0)),
                (arena + 0x3740 + 64, pack("<I", cfg64)),
                (arena + 0x37c0 + 12, pack("<I", _cb("pbkdf2_cb") if has_pbkdf2 else 0)),
                (ic + 16, pack("<I", sta_vif if sta_conn else 0)),
                (ic + 20, pack("<I", ap_vif if has_ap_vif else 0)),
                (ic + 436, pack("<I", wpa)),
                (ic + 533, b"\x00"),
                (sta_vif + 152, pack("<I", sta_state)),
                (sta_vif + 228, pack("<I", bss if sta_has_bss else 0)),
                (bss + 171, bytes([bss_ch])),
                (wpa + 80, pack("<I", _cb("wpa_cb_80") if has_wpa80 else 0)),
                (arena + 0x848, pack("<I", n802)),
                (n802 + 200, pack("<I", _cb("n80211_cb_200") if has_n200 else 0)),
                (n802 + 204, pack("<I", _cb("n80211_cb_204") if has_n204 else 0)),
            ])
        yield _ap_case(ptr_ok=0)
        yield _ap_case(mode=1)
        yield _ap_case(auth=11)
        yield _ap_case(auth=9, cfg64=0)
        yield _ap_case(auth=6, cfg64=0)
        yield _ap_case(auth=6, cfg64=1, has_wpa80=0)
        yield _ap_case(auth=3, flags=4, cfg64=1, pwe_ret=1)
        yield _ap_case(auth=3, flags=4, cfg64=1, pwe_ret=2)
        yield _ap_case(auth=10)
        yield _ap_case(auth=5)
        yield _ap_case(auth=3, pwd=b"short\x00")
        yield _ap_case(auth=3, pwd=b"0" * 64, hex_rc=0xffffffff)
        yield _ap_case(auth=3, pwd=b"0" * 64, hex_rc=0)
        # The secondary-channel adjustment status is not a set-config error;
        # an active SoftAP is still stopped before its configuration changes.
        yield _ap_case(auth=3, adjust_rc=0x102)
        yield _ap_case(auth=0, ch=0, ssid=b"\xff\xff", hidden=2, max_conn=10, bcn=50, dtim=0, max_idle=0, gtk_rekey=5)
        yield _ap_case(auth=0, ssid_len=0, gtk_rekey=20)
        yield _ap_case(auth=0, ssid_len=40)
        yield _ap_case(auth=3, ch=14, ch_ok=0, sta_conn=0, band_ret=1)
        yield _ap_case(auth=3, ch=14, ch_ok=0, sta_conn=0, band_ret=2)
        yield _ap_case(auth=3, ch=14, ch_ok=0, sta_conn=1, sta_has_bss=0)
        yield _ap_case(auth=3, ch=14, ch_ok=0, sta_conn=1, sta_state=1)
        yield _ap_case(auth=3, ch=14, ch_ok=0, sta_conn=1, sta_state=5)
        yield _ap_case(auth=6, pairwise=9, cfg64=0x411, flags=7, has_ap_vif=0, has_pbkdf2=0)
        yield _ap_case(auth=6, pairwise=9, cfg64=0x411, flags=0)
        yield _ap_case(auth=6, pairwise=9, cfg64=0x401, flags=0)
        yield _ap_case(auth=4, pairwise=3, cfg64=0x411, flags=0)
        yield _ap_case(auth=4, pairwise=1, cfg64=0x411, flags=0)
        yield _ap_case(auth=3, pwd=b"0" * 64, hex_rc=0, same_nvs=1, pmk_ok=1, nvs_diff=(1011, b"\x01"))
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=1, nvs_diff=(1011, b"\x01"))
        yield _ap_case(auth=3, ch=14, ch_ok=0, sta_conn=1, sta_state=5, bss_ch=14)
        yield _ap_case(auth=6, pairwise=8, cfg64=0x401, flags=0)
        yield _ap_case(auth=6, pairwise=3, cfg64=0x411, flags=0)
        yield _ap_case(auth=6, pairwise=1, cfg64=0x411, flags=0, pmf_req=1)
        yield _ap_case(auth=3, pairwise=9, cfg64=0x411, has_n200=0)
        yield _ap_case(auth=3, has_n204=0)
        yield _ap_case(auth=2, pmf_req=0)
        yield _ap_case(auth=4, pmf_req=1)
        yield _ap_case(auth=4, pmf_req=0)
        yield _ap_case(auth=9, cfg64=0x411, pmf_req=0, commit_rc=1)
        yield _ap_case(auth=3, pmk_ok=1)
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=0, has_pbkdf2=1)
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=0, has_pbkdf2=0)
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=0, has_pbkdf2=1, commit_rc=1)
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=0, has_pbkdf2=1, has_ap_vif=0)
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=0, has_pbkdf2=1, has_n200=0)
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=1, diff1=0, diff2=0)
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=1, diff1=1, diff2=0)
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=1, diff1=0, diff2=1)
        yield _ap_case(auth=0, same_nvs=1, diff1=0, diff2=0)
        # same_nvs single-field diffs
        for nvs_diff in (
            (1204, b"XXXX"),
            (914, b"XXXXXXXX"),
            (1236, b"XXXXXXXX"),
            (1012, b"\x00"),
            (1012, b"\x04"),
            (1011, b"\x01"),
            (1014, b"\x02"),
            (1013, b"\x01"),
            (1022, b"\x01"),
            (1016, pack("<H", 200)),
            (1196, b"\x01"),
            (1340, b"\x01"),
            (1025, b"\x01"),
            (1026, pack("<H", 1)),
            (1348, b"\x01"),
        ):
            yield _ap_case(auth=3, same_nvs=1, nvs_diff=nvs_diff)
        yield _ap_case(auth=10, same_nvs=1, nvs_diff=(1012, b"\x00"))
        # wifi_nvs_set error paths
        for fail_at in range(1, 26):
            yield _ap_case(auth=3, fail_at=fail_at)
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=0, has_pbkdf2=1, fail_at=6)
        # Offsets used below: cfg +124 flags byte, +126 bss_max_idle period,
        # +128 protected_keep_alive; nvs +872 ap_ssid.len, +876 ap_ssid bytes,
        # +908 the byte after them, +914 ap_passwd (+978 its terminator),
        # +1012 ap_authmode, +1021/+1022 pmf_e/pmf_r, +1030 country.cc[2],
        # +1200 ap_pmk_info ssid.len, +1204 its ssid, +1236 its password,
        # +1300 its pmk. Menuconfig feature_caps bits: 0x1 WPA3_SAE, 0x10 GCMP,
        # 0x400 OWE_SOFTAP.
        long_ssid = bytes(range(0x41, 0x61))  # 32 bytes, no NUL
        # Unchanged-config check: last ssid/password byte differs in one copy only.
        for off, val in ((876 + 31, b"!"), (1204 + 31, b"!"), (914 + 63, b"!"), (1236 + 63, b"!")):
            yield _ap_case(auth=3, ssid=long_ssid, ssid_len=32, same_nvs=1, pmk_ok=1, nvs_extra=((off, val),))
        yield _ap_case(auth=3, ssid=long_ssid, ssid_len=32, same_nvs=1, pmk_ok=1)
        # Auth change with a valid PMK: refresh only when the stored mode was open.
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=1, nvs_diff=(1012, b"\x00"))
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=1, nvs_diff=(1012, b"\x02"))
        yield _ap_case(auth=6, pairwise=9, cfg64=0x411, same_nvs=1, pmk_ok=1, nvs_diff=(1012, b"\x00"))
        # Unchanged config with sae_ext and wpa3-compatible flags set.
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=1, flags=2)
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=1, flags=4, cfg64=0x411)
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=1, flags=7, cfg64=0x411)
        # WEP stored and requested again: no PMK check, so the diff calls decide.
        yield _ap_case(auth=1, same_nvs=1, pmk_ok=0)
        # Non-SAE auth without SAE support or wpa3 callback is accepted.
        yield _ap_case(auth=3, cfg64=0x410)
        yield _ap_case(auth=3, cfg64=0x411, has_wpa80=0)
        yield _ap_case(auth=8)
        yield _ap_case(auth=3, pwd=b"1234567\x00")
        yield _ap_case(auth=3, pwd=b"p" * 63 + b"\x00")
        # Out-of-range channel log with a third country character.
        yield _ap_case(auth=3, ch=14, ch_ok=0, sta_conn=0, band_ret=1, nvs_extra=((1030, b"O"),))
        # !rewrite path: stored PMK-info length differs from the ssid length.
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=0, has_pbkdf2=1, nvs_extra=((1200, pack("<I", 7)),))
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=0, has_pbkdf2=1, nvs_extra=((1300, b"\x5a"),))
        yield _ap_case(auth=3, same_nvs=1, pmk_ok=0, has_pbkdf2=1, nvs_extra=((1200, pack("<I", 7)), (1300, b"\x5a")))
        # SSID length from strnlen and the 32-byte clamp.
        yield _ap_case(auth=3, ssid=long_ssid, ssid_len=0)
        yield _ap_case(auth=3, ssid=long_ssid, ssid_len=33)
        yield _ap_case(auth=3, ssid=long_ssid, ssid_len=32)
        # Stale bytes around the stored password terminator.
        yield _ap_case(auth=3, nvs_extra=((850, b"\x55"), (978, b"\x77\x66")))
        yield _ap_case(auth=3, hidden=1)
        for bcn in (99, 199, 60000, 60001):
            yield _ap_case(auth=3, bcn=bcn)
        # sae_ext needs WPA3_PSK, GCMP256 and the GCMP menuconfig bit.
        for auth, pairwise, cfg64, flags in (
            (6, 9, 0x411, 2), (6, 9, 0x411, 0), (6, 8, 0x411, 2), (6, 4, 0x411, 2),
            (6, 9, 0x401, 2), (7, 9, 0x411, 2), (6, 8, 0x411, 0), (6, 3, 0x411, 0),
            (6, 8, 0x401, 0),
        ):
            yield _ap_case(auth=auth, pairwise=pairwise, cfg64=cfg64, flags=flags)
        yield _ap_case(auth=9, cfg64=0x411, pairwise=3)
        yield _ap_case(auth=4, pairwise=5)
        yield _ap_case(auth=4, pairwise=6)
        yield _ap_case(auth=2, nvs_extra=((1021, b"\x01"), (1022, b"\x01")))
        yield _ap_case(auth=0, nvs_extra=((1021, b"\x01"), (1022, b"\x01")))
        # Derive, then fail at the PMF_E set before the final PMK-info copy.
        tail_pwd = b"12345678" + b"\x00" * 55 + b"Z"
        for fail_at in (17, 19):
            yield _ap_case(auth=3, ssid=long_ssid, ssid_len=32, pwd=tail_pwd, fail_at=fail_at)
        yield _ap_case(auth=3, ssid=long_ssid, ssid_len=32, pwd=tail_pwd)
        # PMK-info copy without a derive: no pbkdf2, or a raw 64-hex PMK.
        yield _ap_case(auth=3, ssid=long_ssid, ssid_len=32, has_pbkdf2=0)
        yield _ap_case(auth=3, ssid=long_ssid, ssid_len=32, pwd=b"0" * 64, hex_rc=0)
        # BSS max idle period and protected keep-alive.
        for period, keep in ((9, 0), (10, 0), (11, 0), (1, 1), (0, 1), (20, 1)):
            yield _ap_case(auth=3, cfg_extra=((126, pack("<H", period)), (128, bytes([keep]))))
        # Re-entrant app log hook (log_reentry.py; COORDINATOR-NOTES "2026-12-21 rulings: log-hook
        # re-entry cases"): the stored config matches the
        # request and its PMK is invalid (s5 == 0), WPA3-compatible flag set, so the INFO log at
        # 0x26a runs the app's hook, which calls esp_wifi_set_config(WIFI_IF_AP) inline: this
        # body runs nested with another SSID or password. A nested call that completes also
        # refreshes the PMK info (0x8de or .L443), so the outer re-read at 0x586/0x598 differs
        # only when the nested call fails after storing the new SSID (or password) and before
        # that refresh: its fail_at-th wifi_nvs_set fails (NVS write failure, as the fail_at
        # cases above; in domain, coordinator ruling 2026-12-21). The outer call's own wifi_nvs_set
        # calls succeed. Plumbing not executed (ruling 2026-12-21, log_reentry.py): the heap request,
        # pm_wake_up/pm_wake_done and wpa_config_done -> esp_set_scan_ie touch no state this body reads.
        # The 6th wifi_nvs_set is the nested call's (23, SSID), the 7th its (24, password).
        for ssid, pwd, fail_at in ((b"OtherAP", b"12345678\x00", 0), (b"OtherAP", b"12345678\x00", 6),
                                   (b"MyAP", b"abcdefgh\x00", 7)):
            args, mem = _ap_case(auth=3, flags=4, cfg64=1, same_nvs=1, pmk_ok=0, has_pbkdf2=1, fail_at=fail_at)
            conf = bytearray(mem[cmd - arena:cmd - arena + 160]) + bytearray(24)
            conf[0:32] = ssid.ljust(32, b"\x00")
            conf[32:96] = pwd.ljust(64, b"\x00")
            conf[124:126] = b"\x00\x00"  # the nested request does not set the WPA3-compatible flag
            mem = CaseMemory(mem)
            mem.log_reentry = {"ordinal": 1, "api": "esp_wifi_set_config", "ifx": 1, "conf": bytes(conf).hex()}
            yield args, mem
        # Audit A-1222-full: case 11 stubs hexstr2bin to -1 on a valid 64-digit hex password, where the
        # real function returns 0 (labelled in domain_overrides.json). Its in-domain twin: 64 characters
        # that are not hex digits, on which hexstr2bin returns -1.
        yield _ap_case(auth=3, pwd=b"g" * 64, hex_rc=0xffffffff)
        # Case 22 with pbkdf2_sha1 present (case 22 is labelled: the pinned crypto table sets it).
        yield _ap_case(auth=6, pairwise=9, cfg64=0x411, flags=7, has_ap_vif=0, has_pbkdf2=1)
        return
    return FALLTHROUGH
