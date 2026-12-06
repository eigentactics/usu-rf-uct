# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave26', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def _cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave26_callbacks as w26
    menu = arena + 0x3740
    dyn_cs = arena + 0x3640
    disc_pend = arena + 0x3608
    disc_evt = arena + 0x3610
    if name in ("send_wake_null_timeout", "sta_assoc_comeback", "sta_sa_query_timeout", "sta_try_sa_query"):
        yield case((), [])
        return
    if name == "wifi_sta_reg_rxcb":
        for cb in (0, 0x42001234, 0x40380000, w26.CALLBACK_ADDRS["sta_rxcb_fn"]):
            yield case((cb,), [(arena + 0x3600, pack("<I", 0xdeadbeef))])
        return
    if name == "sta_get_owe_data":
        for nvs_val in (arena + 0x1000, arena + 0x2000):
            yield case((), [(arena + 0x800, pack("<I", nvs_val))])
        return
    if name in ("sta_is_11r_enabled", "sta_is_bss_max_idle_enabled", "sta_is_wifi_ent_enabled",
                "sta_support_auto_mode_connect_passive_channel_hidden_ap"):
        for flags in (0, 0x40, 0x80, 0x100, 0x200, 0x3c0, 0xffffffff):
            yield case((), [(menu + 64, pack("<I", flags))])
        return
    if name == "sta_recv_ctl":
        for subtype in (0, 128, 129, 0x80, 0xd0):
            yield case((arena + 0x1000, arena + 0x1400, subtype), [])
        return
    if name == "ieee80211_parse_obss_scan_param":
        bss, ie = arena + 0x1000, arena + 0x1800
        payload = bytes(range(1, 17))
        yield case((0, ie), [(ie, payload)])
        yield case((bss, 0), [(bss + 697, b"\xaa" * 16)])
        yield case((bss, ie), [(bss + 697, b"\x00" * 16), (ie, payload)])
        return
    if name == "sta_rx_cb":
        eb, rxbuf, bss, priv = (
            arena + 0x1800, arena + 0x1d00, arena + 0x1400, arena + 0x2200,
        )
        for vif in (arena + 0x1000, arena + 0x1200):
            # A short frame is enough for the real sta_input sibling to update
            # its counters and antenna state, recycle the buffer, and return.
            # sta_input follows both ebuf pointers before checking the length.
            yield case((eb, 0x12, 0x34), [
                (ic + 16, pack("<I", vif)),
                (eb + 16, pack("<I", rxbuf)),
                (eb + 44, pack("<I", priv)),
                (rxbuf + 28, pack("<I", 0x80000000)),
                (rxbuf + 44, pack("<I", 15)),
                (priv, pack("<I", 0)),
                (vif + 228, pack("<I", bss)),
            ])
        return
    if name == "wifi_sta_reg_eapol_txdone_cb":
        for cb in (0, 0x42005678, w26.CALLBACK_ADDRS["eapol_txdone_cb"]):
            yield case((cb,), [(arena + 0x3604, pack("<I", 0x11223344))])
        return
    if name == "ieee80211_is_action_category_robust":
        for cat in (-1, 0, 1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 15, 19, 20, 21, 22, 23, 126, 127, 128):
            yield case((cat & 0xffffffff,), [])
        return
    if name == "send_wake_null_timeout_process":
        for off in (0, 1):
            yield case((), [(w26.RET_MAP["is_off_channel"], pack("<I", off))])
        return
    if name == "sta_is_wpa3_enabled":
        wpa = arena + 0x1200
        for f72, f76, mflags in ((0, 1, 1), (1, 0, 1), (1, 1, 0), (1, 1, 1), (1, 1, 2)):
            yield case((), [(ic + 436, pack("<I", wpa)), (wpa + 72, pack("<II", f72, f76)), (menu + 64, pack("<I", mflags))])
        return
    if name == "reset_cs_thres":
        for en in (0, 1):
            yield case((), [(ic + 664, bytes([en])), (dyn_cs, b"\x11" * 12)])
        return
    if name == "ieee80211_sta_tx_disconnect_cb":
        for pend in (0, 1):
            yield case((), [(disc_pend, bytes([pend])), (disc_evt, bytes(range(1, 42)))])
        return
    if name == "sta_michael_mic_failure":
        wpa = arena + 0x1200
        cb = w26.CALLBACK_ADDRS["mic_fail_cb"]
        yield case((arena + 0x1000, 1, 2), [(ic + 436, pack("<I", 0))])
        yield case((arena + 0x1000, 1, 2), [(ic + 436, pack("<I", wpa)), (wpa + 68, pack("<I", 0))])
        yield case((arena + 0x1000, 1, 2), [(ic + 436, pack("<I", wpa)), (wpa + 68, pack("<I", cb)), (w26.RET_MAP["mic_fail_cb"], pack("<I", 42))])
        return
    if name == "ieee80211_wme_standard_ac_to_esp_ac":
        for ac in (0, 1, 2, 3, 4, 255):
            yield case((ac,), [])
        return
    if name == "ieee80211_set_bss_max_idle_period":
        bss, ie = arena + 0x1000, arena + 0x1800
        yield case((bss, 0), [(bss + 818, b"\x55\x55\x55")])
        yield case((bss, ie), [(bss + 818, b"\x00\x00\x00"), (ie, bytes([90, 3, 0x34, 0x12, 0x00]))])
        yield case((bss, ie), [(bss + 818, b"\x00\x00\x00"), (ie, bytes([90, 3, 0x78, 0x56, 0x01]))])
        return
    osi_tbl = arena + 0x2c00
    osi_base = [
        (arena + 0x840, pack("<I", osi_tbl)),
        (osi_tbl + 176, pack("<I", w26.CALLBACK_ADDRS["osi_free_cb"])),
        (osi_tbl + 224, pack("<I", w26.CALLBACK_ADDRS["osi_timer_arm_cb"])),
        (osi_tbl + 228, pack("<I", w26.CALLBACK_ADDRS["osi_timer_disarm_cb"])),
        (osi_tbl + 232, pack("<I", w26.CALLBACK_ADDRS["osi_timer_done_cb"])),
        (osi_tbl + 236, pack("<I", w26.CALLBACK_ADDRS["osi_timer_setfn_cb"])),
        (osi_tbl + 240, pack("<I", w26.CALLBACK_ADDRS["osi_timer_arm_us_cb"])),
        (osi_tbl + 316, pack("<I", w26.CALLBACK_ADDRS["osi_get_random_cb"])),
        (osi_tbl + 400, pack("<I", w26.CALLBACK_ADDRS["osi_coex_cb"])),
        (osi_tbl + 412, pack("<I", w26.CALLBACK_ADDRS["osi_led_cb"])),
    ]
    if name == "sta_auth_ft":
        bss, vif = arena + 0x1000, arena + 0x1400
        yield case((0, 0, 0, 0, 2), [])
        yield case((bss, 0, 0, 0, 2), [(bss, pack("<I", 0))])
        yield case((bss, 0, 0, 0, 1), [(bss, pack("<I", vif))])
        yield case((bss, 0, 0, 0, 2), [(bss, pack("<I", vif))])
        return
    if name == "sta_update_power_off_reset_flag":
        nvs_buf = arena + 0x1000
        for st in (0, 1, 2, 3, 4, 5):
            for diff in (0, 1):
                for ic533 in (0, 1):
                    for set_rc in (0, 1):
                        if st in (1, 4) and (diff or ic533 or set_rc):
                            continue
                        yield case((st,), [
                            (w26.RET_MAP["wifi_nvs_get"], pack("<I", nvs_buf)),
                            (w26.RET_MAP["wifi_nvs_compare_cfg_diff"], pack("<I", diff)),
                            (w26.RET_MAP["wifi_nvs_set"], pack("<I", set_rc)),
                            (w26.RET_MAP["wifi_nvs_commit"], pack("<I", 0)),
                            (ic + 533, bytes([ic533])),
                            (nvs_buf + 1181, b"\xaa"),
                        ])
        return
    if name == "update_cs_thres":
        # g_dynamic_cs: [0]=min(-99), [1]=max(-65), [2]=avg, [3]=margin(15), [4..7]=last_ts, [8]=cur
        for avg, now, last_ts, rssi in (
            (0, 2000000, 500000, -50),
            (-60, 2000000, 500000, -55),
            (-60, 1499999, 500000, -55),
            (-60, 1500000, 500000, -55),
            (-60, 1000000, 500000, -55),
            (-60, 400000, 500000, -55),
            (-95, 2000000, 500000, -95),
            (-30, 2000000, 500000, -30),
        ):
            cs = pack("<bbBBIB", -99, -65, avg & 0xff, 15, last_ts, 0)
            yield case((rssi & 0xffffffff,), [(dyn_cs, cs), (arena + 0x890, pack("<I", now))])
        return
    if name == "sta_retry_assoc":
        vif, bss, wpa, nvs_buf = (
            arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1c00,
        )
        yield case((), [*osi_base, (ic + 16, pack("<I", vif)), (vif + 228, pack("<I", 0))])
        for wpa3, ic508 in ((0, 6), (1, 5), (1, 6)):
            yield case((), [
                *osi_base, (ic + 16, pack("<I", vif)), (vif + 228, pack("<I", bss)),
                (vif + 152, pack("<I", 3)),
                (ic + 436, pack("<I", wpa)), (wpa + 100, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_0"])),
                (ic + 508, bytes([ic508])), (w26.RET_MAP["sta_is_wpa3_enabled"], pack("<I", wpa3)),
                (w26.RET_MAP["wifi_nvs_get"], pack("<I", nvs_buf)),
                (w26.RET_MAP["wifi_nvs_compare_cfg_diff"], pack("<I", 0)),
            ])
        return
    if name == "ieee80211_parse_wmeparams":
        bss, ie = arena + 0x1000, arena + 0x1800
        yield case((bss, ie), [(ie, bytes([221, 23]))])
        ie_ok = bytes([221, 24, 0, 0x50, 0xf2, 2, 1, 1, 0x85, 0,
                       0x13, 0x42, 0x10, 0x00, 0x27, 0x63, 0x20, 0x00,
                       0x42, 0x31, 0x30, 0x00, 0x62, 0x21, 0x40, 0x00])
        yield case((bss, ie), [(bss + 37, b"\x01"), (bss + 135, b"\x05"), (ie, ie_ok)])
        yield case((bss, ie), [(bss + 37, b"\x00"), (bss + 135, b"\x05"), (ie, ie_ok)])
        yield case((bss, ie), [(bss + 37, b"\x01"), (bss + 135, b"\x03"), (ie, ie_ok)])
        return
    if name == "sta_bip_check":
        eb, hdr, buf = arena + 0x1000, arena + 0x1200, arena + 0x1400
        base = [(eb + 4, pack("<I", hdr)), (hdr + 4, pack("<I", buf)),
                (w26.RET_MAP["ieee80211_crypto_gmac_decrypt"], pack("<I", 7)),
                (w26.RET_MAP["ieee80211_crypto_aes_128_cmac_decrypt"], pack("<I", 11))]
        for fc0, cat, robust, igtk, alg in (
            (0x80, 0, 0, 4, 9),
            (0xc0, 0, 0, 0xffff, 9),
            (0xc0, 0, 0, 4, 9),
            (0xc0, 0, 0, 4, 13),
            (0xc0, 0, 0, 4, 14),
            (0xc0, 0, 0, 4, 7),
            (0xa0, 0, 0, 4, 9),
            (0xd0, 5, 0, 4, 9),
            (0xd0, 8, 1, 4, 13),
        ):
            b = bytearray(32)
            b[0] = fc0
            b[24] = cat
            yield case((eb,), [
                *base, (buf, bytes(b)),
                (w26.RET_MAP["ieee80211_is_action_category_robust"], pack("<I", robust)),
                (w26.RET_MAP["ieee80211w_get_active_igtk_key_id"], pack("<I", igtk)),
                (ic + 518, bytes([alg])),
            ])
        return
    if name == "sta_sa_query_process_timeout":
        vif, bss = arena + 0x1000, arena + 0x1400
        yield case((), [*osi_base, (ic + 16, pack("<I", vif)), (vif + 228, pack("<I", 0))])
        yield case((), [*osi_base, (ic + 16, pack("<I", vif)), (vif + 228, pack("<I", bss)),
                        (bss + 764, b"\x01"), (bss + 768, pack("<I", 5))])
        return
    if name == "wifi_station_start":
        vif, wpa = arena + 0x1000, arena + 0x1400
        yield case((arena + 0x1800,), [(ic + 16, pack("<I", 0))])
        yield case((arena + 0x1800,), [(ic + 16, pack("<I", vif)), (vif + 321, b"\x02")])
        for has_wpa, no_11b_rate in ((0, 0), (0, 0x10), (1, 0x10)):
            yield case((arena + 0x1800,), [
                (ic + 16, pack("<I", vif)), (vif + 320, b"\x03\x00"),
                (ic + 436, pack("<I", wpa if has_wpa else 0)),
                (wpa, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_0"])),
                (ic + 464, b"\x05"), (ic + 468, bytes([no_11b_rate])),
                (disc_pend, b"\x01"),
            ])
        # Canonical post-attach world used by the persistent STA MLME grammar.
        # Broad zeroing makes every unspecified field a real zalloc/reset value;
        # the patches below recover the objects and tables installed by attach.
        bss, misc = arena + 0x1400, arena + 0x0f00
        cnx, osi, wpa, wapi = arena + 0x2000, arena + 0x2c00, arena + 0x3000, arena + 0x3100
        chm, scan = arena + 0x3200, arena + 0x3400
        ap, sta = b"\x11\x22\x33\x44\x55\x66", b"\xaa\xbb\xcc\xdd\xee\x01"
        yield case((arena + 0x1880,), [
            (ic, bytes(0x2f8)), (nvs, bytes(0x5cc)), (misc, bytes(0x3c)),
            (vif, bytes(0x244)), (bss, bytes(0x3f0)),
            (cnx + 0xfc8, bytes(0x1c)), (arena + 0x3800, bytes(0x40)),
            (ic + 0x000, pack("<I", cnx)), (ic + 0x004, pack("<I", scan)),
            (ic + 0x010, pack("<I", vif)),
            (ic + 0x130, pack("<II", 0, ic + 0x130)),
            (ic + 0x1b4, pack("<I", wpa)), (ic + 0x1fc, b"\x01\x00"),
            (ic + 0x20e, sta), (ic + 0x274, pack("<I", wapi)),
            (nvs + 0x000, b"\x01"),
            (nvs + 0x004, pack("<I", 8) + b"testssid" + bytes(24)),
            (nvs + 0x090, b"\x06"), (nvs + 0x3f8, pack("<H", 100)),
            (nvs + 0x49d, b"\x00"), (nvs + 0x4a6, pack("<H", 6)),
            (vif + 0x098, pack("<I", 0)), (vif + 0x09c, ap),
            (vif + 0x0a4, pack("<I", 0)), (vif + 0x0a8, b"\x01"),
            (vif + 0x0ac, pack("<I", 0)), (vif + 0x0e4, pack("<I", bss)),
            (vif + 0x0e8, pack("<I", 0)), (vif + 0x138, pack("<I", 0)),
            (vif + 0x140, bytes([0, 0, 6, 0])), (vif + 0x226, pack("<H", 6)),
            (bss + 0x000, pack("<I", vif)), (bss + 0x004, ap),
            (bss + 0x00a, b"\x04"), (bss + 0x00c, pack("<I", 0)),
            (bss + 0x028, pack("<H", 100)), (bss + 0x0a4, bytes([(-40) & 0xff])),
            (bss + 0x2fb, b"\x00"), (bss + 0x2fc, bytes(0x30)),
            (bss + 0x3b2, pack("<H", 0)), (bss + 0x3b4, b"\x00"),
            (bss + 0x3c4, b"\x00"),
            (arena + 0x810, pack("<I", nvs)), (arena + 0x824, pack("<I", scan)),
            (arena + 0x828, pack("<I", chm)), (arena + 0x840, pack("<I", osi)),
            (arena + 0x84c, pack("<I", misc)), (arena + 0x890, pack("<I", 0x55667788)),
            (osi, bytes(0x1a0)),
            (osi + 176, pack("<I", w26.CALLBACK_ADDRS["osi_free_cb"])),
            (osi + 224, pack("<I", w26.CALLBACK_ADDRS["osi_timer_arm_cb"])),
            (osi + 228, pack("<I", w26.CALLBACK_ADDRS["osi_timer_disarm_cb"])),
            (osi + 232, pack("<I", w26.CALLBACK_ADDRS["osi_timer_done_cb"])),
            (osi + 236, pack("<I", w26.CALLBACK_ADDRS["osi_timer_setfn_cb"])),
            (osi + 240, pack("<I", w26.CALLBACK_ADDRS["osi_timer_arm_us_cb"])),
            (osi + 316, pack("<I", w26.CALLBACK_ADDRS["osi_get_random_cb"])),
            (osi + 400, pack("<I", w26.CALLBACK_ADDRS["osi_coex_cb"])),
            (osi + 412, pack("<I", w26.CALLBACK_ADDRS["osi_led_cb"])),
            (wpa, bytes(0x80)),
            (wpa + 0, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_0"])),
            (wpa + 4, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_1"])),
            (wpa + 16, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_2"])),
            (wapi, bytes(0x80)), (chm, bytes(0x100)), (chm + 80, b"\x06"),
            (scan, bytes(0x100)), (menu + 64, pack("<I", 0)),
            (arena + 0x367c, b"\x00"), (arena + 0x3680, pack("<I", 0)),
            (arena + 0x3b00, bytes(0x80)), (arena + 0x3d20, b"\xff" * 6),
            (w26.RET_MAP["wifi_nvs_get"], pack("<I", nvs)),
            (w26.RET_MAP["wifi_nvs_compare_cfg_diff"], pack("<I", 0)),
            (w26.RET_MAP["wifi_nvs_set"], pack("<I", 0)),
            (w26.RET_MAP["wifi_nvs_commit"], pack("<I", 0)),
            (w26.RET_MAP["ieee80211_send_mgmt"], pack("<I", 1)),
            (w26.RET_MAP["ic_get_ptk_alg"], pack("<I", 3)),
            (w26.RET_MAP["osi_coex_cb"], pack("<I", 0)),
            (w26.RET_MAP["mesh_sta_auth_expire_time"], pack("<I", 1500)),
        ])
        return
    if name == "wifi_station_stop":
        vif, wpa = arena + 0x1000, arena + 0x1400
        yield case((), [(ic + 16, pack("<I", 0))])
        yield case((), [(ic + 16, pack("<I", vif)), (vif + 321, b"\x00")])
        for pend, has_wpa, no_11b_rate in (
            (0, 0, 0),
            (0, 0, 0x10),
            (1, 1, 0x10),
        ):
            yield case((), [
                (ic + 16, pack("<I", vif)), (vif + 320, b"\x04\x03"),
                (ic + 436, pack("<I", wpa if has_wpa else 0)),
                (wpa + 4, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_1"])),
                (ic + 464, b"\x02"), (ic + 468, bytes([no_11b_rate])),
                (disc_pend, bytes([pend])), (disc_evt, bytes(range(1, 42))),
            ])
        return
    if name == "sta_eapol_txdone_cb":
        eb, hdr, buf, priv, vif, key, cipher = (
            arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1300,
            arena + 0x1400, arena + 0x1600, arena + 0x1700,
        )
        cb = w26.CALLBACK_ADDRS["eapol_txdone_cb"]
        for fc0, fc1, p16, has_vif, st, key_ok, p0, p19, has_cb in (
            (0x00, 0x00, 0, 1, 5, 0, 0, 1, 1),
            (0x08, 0x00, 0x80000, 1, 5, 0, 0, 1, 1),
            (0x08, 0x00, 0, 0, 5, 0, 0, 1, 1),
            (0x08, 0x00, 0, 1, 3, 0, 0, 1, 1),
            (0x08, 0x00, 0, 1, 5, 0, 0, 1, 0),
            (0x08, 0x00, 0, 1, 5, 0, 0, 1, 1),
            (0x08, 0x01, 1, 1, 5, 1, 1, 1, 1),
            (0x88, 0xc3, 0, 1, 5, 0, 0x400000, 0, 1),
            (0x88, 0x40, 0, 1, 5, 1, 0x400000, 1, 1),
        ):
            yield case((eb,), [
                (ic + 16, pack("<I", vif if has_vif else 0)),
                (vif + 152, pack("<I", st)),
                (eb + 4, pack("<I", hdr)), (eb + 22, pack("<H", 120)), (eb + 44, pack("<I", priv)),
                (hdr + 4, pack("<I", buf)),
                (buf, bytes([fc0, fc1])),
                (priv, pack("<I", p0)), (priv + 16, pack("<I", p16)), (priv + 19, bytes([p19])),
                (arena + 0x3604, pack("<I", cb if has_cb else 0)),
                (w26.RET_MAP["ieee80211_get_key"], pack("<I", key if key_ok else 0)),
                (key + 160, pack("<I", cipher)), (cipher + 4, b"\x08"),
            ])
        return
    if name == "sta_auth_open":
        bss, vif = arena + 0x1000, arena + 0x1400
        yield case((0, 0, 0, 0, 2, 0), [])
        yield case((bss, 0, 0, 0, 2, 0), [(bss, pack("<I", 0))])
        for seq, status in ((1, 0), (2, 13), (2, 7), (2, 0)):
            yield case((bss, 0, 0, 0, seq, status), [
                (bss, pack("<I", vif)), (vif + 228, pack("<I", bss)), (ic + 508, b"\x00"),
            ])
        return
    if name == "sta_try_sa_query_process":
        vif, bss = arena + 0x1000, arena + 0x1400
        yield case((), [*osi_base, (ic + 16, pack("<I", vif)), (vif + 228, pack("<I", 0))])
        for cnt in (0, 1, 10):
            yield case((), [
                *osi_base, (ic + 16, pack("<I", vif)), (vif + 228, pack("<I", bss)),
                (bss + 4, b"\x11\x22\x33\x44\x55\x66"),
                (bss + 764, b"\x00"), (bss + 766, pack("<H", 0x1234)), (bss + 768, pack("<I", cnt)),
            ])
        # Drive the generated 16-bit ID above the 65525 modulus.  This makes
        # either adjacent modulus produce a distinct action transaction ID.
        yield case((), [
            *osi_base, (ic + 16, pack("<I", vif)),
            (vif + 228, pack("<I", bss)),
            (bss + 4, b"\x11\x22\x33\x44\x55\x66"),
            (bss + 764, b"\x00"), (bss + 766, pack("<H", 0x1234)),
            (bss + 768, pack("<I", 0)),
            (w26.RANDOM_OVERRIDE_TAG,
             pack("<IH", w26.RANDOM_OVERRIDE_MAGIC, 0xffff)),
        ])
        return
    if name == "sta_auth_shared":
        bss, vif, frm, ch = arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x2000
        yield case((0, 0, frm, frm + 4, 0, 0, 2, 0), [*osi_base])
        yield case((bss, 0, frm, frm + 4, 0, 0, 2, 0), [*osi_base, (bss, pack("<I", 0))])
        yield case((bss, 0, frm, frm + 4, 0, 0, 2, 13), [*osi_base, (bss, pack("<I", vif)), (ic + 508, b"\x00")])
        # Not shared key / wrong authmode
        yield case((bss, 0, frm, frm + 4, 0, 0, 2, 0), [*osi_base, (bss, pack("<I", vif)), (vif + 152, pack("<I", 2)), (vif + 164, pack("<I", 0))])
        yield case((bss, 0, frm, frm + 4, 0, 0, 2, 0), [*osi_base, (bss, pack("<I", vif)), (vif + 152, pack("<I", 3)), (vif + 164, pack("<I", 16)), (ic + 508, b"\x01")])
        # seq=2 with valid challenge (id=16, len=128)
        ie_ok = bytes([16, 128]) + bytes(range(128))
        for alloc_ok in (0, 1):
            yield case((bss, 0, frm, frm + len(ie_ok), 0, 0, 2, 0), [
                *osi_base, (bss, pack("<I", vif)), (vif + 152, pack("<I", 2)),
                (vif + 164, pack("<I", 16)), (ic + 508, b"\x02"),
                (frm, ie_ok), (w26.RET_MAP["ieee80211_alloc_challenge"], pack("<I", alloc_ok)),
            ])
        # Privacy must be set before a syntactically valid shared-key exchange.
        yield case((bss, 0, frm, frm + len(ie_ok), 0, 0, 2, 0), [
            *osi_base, (bss, pack("<I", vif)), (vif + 152, pack("<I", 2)),
            (vif + 164, pack("<I", 0)), (ic + 508, b"\x02"),
            (frm, ie_ok),
            (w26.RET_MAP["ieee80211_alloc_challenge"], pack("<I", 1)),
        ])
        # Independently distinguish the IE length byte, +1 arithmetic and
        # exact >= boundary used before accepting the challenge element.
        ie_boundary = bytes([16, 128]) + bytes(range(128))
        for end_delta in (18, 128, 129, 130):
            yield case((bss, 0, frm, frm + end_delta, 0, 0, 2, 0), [
                *osi_base, (bss, pack("<I", vif)),
                (vif + 152, pack("<I", 2)),
                (vif + 164, pack("<I", 16)),
                (ic + 508, b"\x02"), (frm, ie_boundary),
                (w26.RET_MAP["ieee80211_alloc_challenge"], pack("<I", 1)),
            ])
        # At two bytes, seq 4 must reject the claimed 128-byte element rather
        # than skip parsing and complete authentication.
        yield case((bss, 0, frm, frm + 2, 0, 0, 4, 0), [
            *osi_base, (bss, pack("<I", vif)),
            (vif + 152, pack("<I", 2)), (vif + 164, pack("<I", 16)),
            (vif + 176, pack("<I", ch)), (ic + 508, b"\x02"),
            (frm, ie_boundary),
        ])
        # seq=2 truncated / bad id / bad len / empty
        yield case((bss, 0, frm, frm + 10, 0, 0, 2, 0), [*osi_base, (bss, pack("<I", vif)), (vif + 152, pack("<I", 2)), (vif + 164, pack("<I", 16)), (ic + 508, b"\x02"), (frm, bytes([16, 128]))])
        yield case((bss, 0, frm, frm + 10, 0, 0, 2, 0), [*osi_base, (bss, pack("<I", vif)), (vif + 152, pack("<I", 2)), (vif + 164, pack("<I", 16)), (ic + 508, b"\x02"), (frm, bytes([17, 4, 1, 2, 3, 4]))])
        yield case((bss, 0, frm, frm + 10, 0, 0, 2, 0), [*osi_base, (bss, pack("<I", vif)), (vif + 152, pack("<I", 2)), (vif + 164, pack("<I", 16)), (ic + 508, b"\x02"), (frm, bytes([16, 4, 1, 2, 3, 4]))])
        yield case((bss, 0, frm, frm, 0, 0, 2, 0), [*osi_base, (bss, pack("<I", vif)), (vif + 152, pack("<I", 2)), (vif + 164, pack("<I", 16)), (ic + 508, b"\x02")])
        yield case((bss, 0, frm, frm, 0, 0, 2, 1), [*osi_base, (bss, pack("<I", vif)), (vif + 152, pack("<I", 2)), (vif + 164, pack("<I", 16)), (ic + 508, b"\x02")])
        yield case((bss, 0, frm, frm, 0, 0, 3, 0), [*osi_base, (bss, pack("<I", vif)), (vif + 152, pack("<I", 2)), (vif + 164, pack("<I", 16)), (ic + 508, b"\x02")])
        yield case((bss, 0, frm, frm + 1, 0, 0, 4, 0), [*osi_base, (bss, pack("<I", vif)), (vif + 152, pack("<I", 2)), (vif + 164, pack("<I", 16)), (ic + 508, b"\x02"), (vif + 176, pack("<I", 0))])
        # seq=4 with challenge ptr & status=0 / status=1, seq=5
        for seq, st, cptr in ((4, 0, ch), (4, 1, 0), (5, 0, 0)):
            yield case((bss, 0, frm, frm, 0, 0, seq, st), [
                *osi_base, (bss, pack("<I", vif)), (vif + 152, pack("<I", 2)),
                (vif + 164, pack("<I", 16)), (ic + 508, b"\x04"), (vif + 176, pack("<I", cptr)),
            ])
        return
    if name == "sta_auth_sae":
        bss, vif, buf, wpa = arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1c00
        base = [*osi_base, (ic + 436, pack("<I", wpa)), (wpa + 76, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_2"]))]
        yield case((0, buf, 32, 1, 0), base)
        yield case((bss, buf, 32, 1, 0), [*base, (bss, pack("<I", 0))])
        yield case((bss, buf, 32, 1, 0), [*base, (bss, pack("<I", vif)), (w26.RET_MAP["sta_is_wpa3_enabled"], pack("<I", 0))])
        for seq, status, ic508, wpa_rc, coex_rc, vif_st in (
            (1, 5, 4, 0, 0, 2),
            (1, 0, 2, 0, 0, 3),
            (1, 0, 4, 0x301b, 0, 2),
            (1, 0, 4, 1, 0, 2),
            (1, 0, 4, 77, 0, 2),
            (1, 76, 4, 0, 0, 2),
            (1, 126, 4, 0, 1, 2),
            (2, 0, 4, 0, 0, 2),
            (3, 0, 4, 0, 0, 2),
            (1, 127, 4, 0, 0, 2),
            (1, 128, 4, 0, 0, 2),
            (1, 0, 5, 0, 0, 2),
        ):
            yield case((bss, buf, 32, seq, status), [
                *base, (bss, pack("<I", vif)), (vif + 152, pack("<I", vif_st)),
                (ic + 508, bytes([ic508])),
                (w26.RET_MAP["sta_is_wpa3_enabled"], pack("<I", 1)),
                (w26.RET_MAP["wpa_cb_2"], pack("<I", wpa_rc)),
                (w26.RET_MAP["osi_coex_cb"], pack("<I", coex_rc)),
            ])
        return
    if name == "sta_rx_eapol":
        vif, bss, eb, hdr, buf = arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1900, arena + 0x1a00
        misc, wpa, wpa440, wpa444, wpa628 = arena + 0x1b00, arena + 0x1c00, arena + 0x1d00, arena + 0x1e00, arena + 0x1f00
        base = [
            *osi_base,
            (arena + 0x84c, pack("<I", misc)),
            (eb + 4, pack("<I", hdr)), (eb + 22, pack("<H", 40)),
            (hdr + 4, pack("<I", buf)),
            (vif + 228, pack("<I", bss)),
            (wpa + 20, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_2"])),
            (wpa + 64, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_3"])),
            (wpa440, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_2"])),
            (wpa440 + 16, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_0"])),
            (wpa444 + 8, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_2"])),
            (wpa628, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_2"])),
        ]
        # 1) misc_nvs[4]!=0 && misc_nvs[8]==2 (WPS/ent path): ic444 null, fn null, fn returns 0, fn returns 1
        for ic444, fn444, ret in ((0, 0, 0), (wpa444, 0, 0), (wpa444, w26.CALLBACK_ADDRS["wpa_cb_2"], 0), (wpa444, w26.CALLBACK_ADDRS["wpa_cb_2"], 1)):
            yield case((vif, bss, eb), [
                *base, (misc + 4, pack("<II", 1, 2)),
                (ic + 444, pack("<I", ic444)), (wpa444 + 8, pack("<I", fn444)),
                (w26.RET_MAP["wpa_cb_2"], pack("<I", ret)),
            ])
        # 2) Non-EAPOL ethertype (0x0800): bss[12] bit0 = 0 and 1
        for b12 in (0, 1):
            yield case((vif, bss, eb), [
                *base, (misc + 4, pack("<II", 0, 0)), (buf + 12, bytes([0x08, 0x00])), (bss + 12, pack("<I", b12)),
            ])
        # 3) EAPOL (0x888e -> LE bytes 0x88, 0x8e) and WAPI (0x88b4 -> LE bytes 0x88, 0xb4)
        # bss[12]=0, bss[36]=0 (returns 1 early); bss[12]=0, bss[36]=1; bss[12]=1
        yield case((vif, bss, eb), [
            *base, (misc + 4, pack("<II", 1, 1)), (buf + 12, bytes([0x88, 0x8e])), (bss + 12, pack("<I", 0)), (bss + 36, b"\x00"),
        ])
        # A disconnected station accepts security states 1 and 2 here, but
        # must reject the first value beyond that exact two-state window.
        yield case((vif, bss, eb), [
            *base, (misc + 4, pack("<II", 0, 0)),
            (buf + 12, bytes([0x88, 0x8e])),
            (bss + 12, pack("<I", 0)), (bss + 36, b"\x03"),
            (ic + 509, b"\x05"), (ic + 436, pack("<I", 0)),
        ])
        # Enterprise/802.1X branch (ic[509] in {4, 6, 10, 13})
        for ic440, fn0, ic576, ic436, fn64, fn16 in (
            (0, 0, 2, wpa, 1, 1),
            (wpa440, 0, 2, wpa, 1, 1),
            (wpa440, 1, 1, wpa, 1, 1),
            (wpa440, 1, 2, 0, 0, 1),
            (wpa440, 1, 2, wpa, 0, 1),
            (wpa440, 1, 2, wpa, 1, 1),
            (wpa440, 1, 3, wpa, 1, 0),
            (wpa440, 1, 3, wpa, 1, 1),
        ):
            yield case((vif, bss, eb), [
                *base, (misc + 4, pack("<II", 0, 0)), (buf + 12, bytes([0x88, 0x8e])),
                (bss + 12, pack("<I", 1)), (ic + 509, b"\x04"),
                (ic + 440, pack("<I", ic440)), (ic + 576, pack("<I", ic576)),
                (ic + 436, pack("<I", ic436)),
                (wpa440, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_2"] if fn0 else 0)),
                (wpa440 + 16, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_0"] if fn16 else 0)),
                (wpa + 64, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_3"] if fn64 else 0)),
            ])
        # Also cover ic[576]==3 with ic[440]==0 after first call? Not possible since ic[440] checked earlier.
        # WAPI path (bss[36]==2)
        for et, ic628, fn0 in ((bytes([0x88, 0x8e]), wpa628, 1), (bytes([0x88, 0xb4]), 0, 0), (bytes([0x88, 0xb4]), wpa628, 0), (bytes([0x88, 0xb4]), wpa628, 1)):
            yield case((vif, bss, eb), [
                *base, (misc + 4, pack("<II", 0, 0)), (buf + 12, et),
                (bss + 12, pack("<I", 0)), (bss + 36, b"\x02"), (ic + 509, b"\x05"),
                (ic + 628, pack("<I", ic628)),
                (wpa628, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_2"] if fn0 else 0)),
            ])
        # Standard WPA path (bss[36]==1, ic[509] in {5, 15, 2} and ic[436] null / non-null returning 0 / 1)
        for ic509, ic576, ic436, ret in ((5, 2, wpa, 0), (5, 2, wpa, 1), (15, 2, 0, 0), (2, 1, wpa, 0)):
            yield case((vif, bss, eb), [
                *base, (misc + 4, pack("<II", 0, 0)), (buf + 12, bytes([0x88, 0x8e])),
                (bss + 12, pack("<I", 0)), (bss + 36, b"\x01"),
                (ic + 509, bytes([ic509])), (ic + 576, pack("<I", ic576)),
                (ic + 436, pack("<I", ic436)),
                (w26.RET_MAP["wpa_cb_2"], pack("<I", ret)),
            ])
        return
    if name == "sta_rx_csa":
        vif, ap_vif, bss, ie = arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1c00
        nvs_buf = nvs
        base = [
            *osi_base, (ic + 16, pack("<I", vif)), (vif + 228, pack("<I", bss)),
            (bss + 40, pack("<H", 100)),
            (nvs_buf + 1016, pack("<H", 102)), (nvs_buf + 1338, b"\x05"),
        ]
        # Bad channel 0 and band mismatch (6 vs 12)
        yield case((0, ie), [*base, (vif + 322, b"\x06"), (ie, bytes([37, 3, 0, 0, 3]))])
        yield case((0, ie), [*base, (vif + 322, b"\x06"), (ie, bytes([37, 3, 0, 12, 3]))])
        # Isolate both ends of the 1..14 channel range and the first channel
        # beyond it.  Channels 13 and 14 use a channel-12 current BSS so the
        # band callback accepts them and the rest of the CSA path is observed.
        for ch_cur, ch_new in ((6, 1), (12, 13), (12, 14), (12, 15)):
            yield case((0, ie), [
                *base, (vif + 322, bytes([ch_cur])),
                (ic + 116, pack("<I", 0)), (ic + 487, b"\x00"),
                (ic + 486, b"\x00"), (ic + 20, pack("<I", 0)),
                (nvs_buf, b"\x01"),
                (ie, bytes([37, 3, 0, ch_new, 3])),
            ])
        # A pending non-mesh CSA must reject a different, otherwise valid
        # channel before it mutates CSA state or arms the timer.
        yield case((0, ie), [
            *base, (vif + 322, b"\x06"),
            (ic + 116, pack("<I", 0)), (ic + 487, b"\x01"),
            (ic + 486, b"\x00"), (ic + 20, pack("<I", 0)),
            (nvs_buf, b"\x01"), (ie, bytes([37, 3, 0, 11, 3])),
        ])
        # Band mismatch (chan 6 vs 36 -> note 36 fails <=14 check first, so band mismatch via chan 1 vs 14 both band 1; wait chm_get_band_from_chan!)
        # Same channel, non-mesh & mesh (a0=0 and a0!=0); ic[487]==1
        for a0, ch_cur, ch_new, cnt, mesh, ic487, has_ap, ap_ch, nvs0, ic486 in (
            (0, 6, 6, 3, 0, 1, 0, 6, 1, 0),
            (0, 6, 6, 3, 0, 0, 0, 6, 1, 0),
            (0, 6, 6, 3, 1, 0, 0, 6, 1, 0),
            (1, 6, 6, 3, 1, 0, 0, 6, 1, 0),
            (0, 6, 11, 3, 1, 0, 1, 11, 1, 0),
            (1, 6, 11, 3, 1, 0, 1, 11, 1, 0),
            (0, 6, 11, 3, 1, 0, 0, 1, 1, 0),
            (1, 6, 11, 3, 1, 0, 1, 1, 3, 1),
            (0, 6, 11, 8, 0, 0, 0, 1, 3, 1),
            (0, 6, 11, 3, 0, 0, 0, 1, 3, 0),
        ):
            yield case((a0, ie), [
                *base, (vif + 322, bytes([ch_cur])), (ic + 116, pack("<I", mesh)),
                (ic + 487, bytes([ic487])), (ic + 486, bytes([ic486])),
                (ic + 20, pack("<I", ap_vif if has_ap else 0)),
                (ap_vif + 322, bytes([ap_ch])),
                (nvs_buf, bytes([nvs0])),
                (ie, bytes([37, 3, 0, ch_new, cnt])),
            ])
        return
    if name == "sta_input":
        vif, bss, bss2, eb, rxbuf, hdr, pkt, priv, mfuncs, misc = (
            arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1c00,
            arena + 0x1d00, arena + 0x1e00, arena + 0x1f00, arena + 0x2200,
            arena + 0x3b00, arena + 0x2400,
        )
        base = [
            *osi_base,
            (eb + 4, pack("<I", hdr)), (eb + 16, pack("<I", rxbuf)), (eb + 44, pack("<I", priv)),
            # The antenna bit is the top bit of meta+28.  Keep the following
            # bytes clear so an off-by-one load from meta+29 is observable.
            (rxbuf + 28, pack("<II", 0x80000000, 0)),
            (hdr + 4, pack("<I", pkt)),
            (vif + 228, pack("<I", bss)), (vif + 232, pack("<I", bss2)),
            (arena + 0x84c, pack("<I", misc)), (misc + 4, pack("<II", 0, 0)),
            (bss + 4, b"\x11\x22\x33\x44\x55\x66"), (bss2 + 4, b"\x11\x22\x33\x44\x55\x66"),
            (mfuncs + 28, pack("<I", w26.CALLBACK_ADDRS["mesh_cb_1"])),
            (mfuncs + 40, pack("<I", w26.CALLBACK_ADDRS["mesh_cb_0"])),
            (arena + 0x3680, pack("<I", w26.CALLBACK_ADDRS["mesh_rxcb_fn"])),
            (arena + 0x3600, pack("<I", w26.CALLBACK_ADDRS["sta_rxcb_fn"])),
            (w26.RET_MAP["ieee80211_decap"], pack("<I", eb)),
            (w26.RET_MAP["ieee80211_decap_amsdu"], pack("<I", eb)),
            (w26.RET_MAP["ieee80211_crypto_decap"], pack("<I", 1)),
            (w26.RET_MAP["sta_rx_eapol"], pack("<I", 0)),
            (w26.RET_MAP["ieee80211_gettid"], pack("<I", 0)),
        ]
        # 1) vif == 0
        yield case((0, eb, 0, 0), [*base, (rxbuf + 44, pack("<I", 64))])
        # 2) Already-reordered fast path (priv[0] & 32): covers 4-addr, QoS, HT, crypto_decap, amsdu, mesh, sta_rxcb
        for fc0, fc1, decap_ok, eapol_rc, amsdu_ret, mesh, eb28, st, has_mrxcb, has_srxcb, ic509 in (
            (0x88, 0xc3, 1, 0, eb, 0, 0, 5, 1, 1, 1),       # 4-addr QoS HT, s6=3 != 2 -> drop
            (0x88, 0xc2, 0, 0, eb, 0, 0, 5, 1, 1, 1),       # crypto_decap fails
            (0x88, 0xc2, 1, 1, eb, 0, 0, 5, 1, 1, 1),       # eapol consumed
            (0x88, 0x02, 1, 0, eb, 0, 0, 5, 1, 1, 2),       # unencrypted + ic509!=1 -> drop
            (0x88, 0x42, 1, 0, 0, 0, 0, 5, 1, 1, 1),        # amsdu returns 0
            (0x88, 0x42, 1, 0, eb, 0, 0, 5, 1, 1, 1),       # amsdu returns eb
            (0x08, 0x02, 1, 0, eb, 1, 0x10000, 5, 1, 1, 1), # mesh + state 5 + mesh_rxcb
            (0x08, 0x02, 1, 0, eb, 1, 0x10000, 3, 0, 1, 1), # mesh + state 3 + mesh_rxcb=0
            (0x08, 0x02, 1, 0, eb, 1, 0, 5, 1, 0, 1),       # mesh + !eb28 + sta_rxcb=0
            (0x08, 0x02, 1, 0, eb, 0, 0, 5, 1, 1, 1),       # normal sta_rxcb
            (0x08, 0x02, 1, 0, eb, 1, 1, 3, 1, 1, 1),       # mesh flag bit 0 is not the mesh-rx bit
        ):
            p = bytearray(40)
            p[0], p[1], p[24] = fc0, fc1, 0x80 if (fc0 == 0x88) else 0x00
            yield case((vif, eb, 0xab, 0x12), [
                *base, (rxbuf + 44, pack("<I", 64)), (priv, pack("<I", 32)),
                (pkt, bytes(p)), (eb + 20, pack("<HH", 24, 32)), (eb + 28, pack("<I", eb28)),
                (vif + 152, pack("<I", st)), (ic + 116, pack("<I", mesh)), (ic + 509, bytes([ic509])),
                (w26.RET_MAP["ieee80211_crypto_decap"], pack("<I", decap_ok)),
                (w26.RET_MAP["sta_rx_eapol"], pack("<I", eapol_rc)),
                (w26.RET_MAP["ieee80211_decap_amsdu"], pack("<I", amsdu_ret)),
                (w26.RET_MAP["ieee80211_decap"], pack("<I", eb if decap_ok or fc1 == 0x02 else 0)),
                (arena + 0x3680, pack("<I", w26.CALLBACK_ADDRS["mesh_rxcb_fn"] if has_mrxcb else 0)),
                (arena + 0x3600, pack("<I", w26.CALLBACK_ADDRS["sta_rxcb_fn"] if has_srxcb else 0)),
            ])
        # QoS bit 0 alone must not be mistaken for the A-MSDU-present bit.
        p = bytearray(40)
        p[0], p[1], p[24] = 0x88, 0x02, 1
        yield case((vif, eb, 0xab, 0x12), [
            *base, (rxbuf + 44, pack("<I", 64)), (priv, pack("<I", 32)),
            (pkt, bytes(p)), (eb + 20, pack("<HH", 24, 32)),
            (ic + 509, b"\x01"),
            (w26.RET_MAP["ieee80211_decap"], pack("<I", eb)),
            (w26.RET_MAP["ieee80211_decap_amsdu"], pack("<I", eb)),
        ])
        # decap returns 0
        yield case((vif, eb, 0, 0), [
            *base, (rxbuf + 44, pack("<I", 64)), (priv, pack("<I", 32)),
            (pkt, bytes([0x08, 0x02]) + bytes(38)), (eb + 20, pack("<HH", 24, 32)),
            (w26.RET_MAP["ieee80211_decap"], pack("<I", 0)),
        ])
        # Bit 0 alone does not select the already-reordered path (mask 0x20).
        yield case((vif, eb, 0, 0), [
            *base, (rxbuf + 44, pack("<I", 40)), (priv, pack("<I", 1)),
            (pkt, bytes([0x08, 0x02]) + bytes(38)),
        ])
        # 3) Normal RX path (priv[0] == 0): short pkt, bad ver, mgmt (beacon/probe/action/auth/bip), ctl, data (reorder/dup/mcast/mesh)
        for flen, fc0, fc1, addr1_mcast, addr2_match, same_da_bssid, has_bss, mesh, scan, bip_en, bip_rc, reorder_rc, check_bss_rc, dup, seq in (
            (15, 0x80, 0x00, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # too short
            (16, 0x80, 0x00, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # exact minimum accepted frame length
            (40, 0x81, 0x00, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # bad version
            (40, 0x00, 0x40, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # mgmt protected non-deauth/disassoc/action -> drop
            (40, 0xc0, 0x40, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # deauth protected ok
            (40, 0xa0, 0x40, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # disassoc protected ok
            (40, 0x48, 0x42, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # null data protected cleared
            (40, 0x80, 0x00, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0x10),   # mesh beacon
            (40, 0x80, 0x00, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0x10),   # scan beacon
            (40, 0x50, 0x00, 0, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0, 0x10),   # scan probe resp + check_bss_queue=1
            (40, 0xd0, 0x00, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # action from other bssid
            (40, 0xd0, 0x40, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # protected vendor action
            (40, 0xb0, 0x00, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # auth frame
            (40, 0x80, 0x00, 1, 1, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0x10),   # mcast mgmt + bip pass
            (40, 0x80, 0x00, 1, 1, 0, 1, 0, 0, 1, 1, 0, 0, 0, 0x10),   # mcast mgmt + bip fail
            (20, 0x80, 0x00, 1, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # short mgmt <= 23
            (22, 0x80, 0x00, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # management lower boundary
            (23, 0x80, 0x00, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # management exact rejected boundary
            (24, 0x80, 0x00, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # management first accepted length
            (40, 0x80, 0x02, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # mgmt with s7=1
            (40, 0x80, 0x01, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # mgmt with s6!=0
            (40, 0x84, 0x00, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # ctl frame (BAR)
            (40, 0x8c, 0x00, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # reserved type 12
            (40, 0x08, 0x02, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x10),   # data with vif->bss==0 (uses bss2)
            (40, 0x08, 0x02, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # data normal + reorder=0
            (40, 0x08, 0x02, 0, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0x10),   # data + reorder=1
            (40, 0x08, 0x01, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # data bad DS
            (20, 0x08, 0x02, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # data len < hdrlen
            (24, 0x08, 0x02, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # data len == hdrlen
            (41, 0x08, 0x02, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # odd length exposes the 12-bit mask
            (40, 0x08, 0x0a, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0x10),   # duplicate data retry
            (40, 0xc8, 0x02, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # qos null data
            (40, 0x84, 0x40, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # protected ctl
            (40, 0x08, 0xc3, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # protected 4-addr HT data
            (40, 0x08, 0x42, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0x10),   # protected data + s7=1 + mesh
            (40, 0x50, 0x00, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0x10),   # mesh non-beacon probe
            (40, 0x08, 0x02, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0x10),   # scan+mesh data mismatch
            (40, 0x80, 0x00, 0, 1, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0x10),   # unicast mgmt + bip_en
            (40, 0xb0, 0x08, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0x10),   # auth retry with dup=1 (a2=0)
            (40, 0x08, 0x02, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0x10),   # non-retry with bss[246]=0
            (40, 0x08, 0x0a, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0x20),   # retry with diff seq
            (40, 0x08, 0x01, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0x10),   # ToDS bit is not the retry bit
            (40, 0x08, 0x0a, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0x10),   # retry on bss2
            (40, 0x50, 0x00, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # probe resp check_bss=0
            (40, 0x08, 0x02, 0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0x10),   # data s7=1 -> drop at 0x54c
        ):
            p = bytearray(48)
            p[0], p[1] = fc0, fc1
            p[4:10] = bytes([1 if addr1_mcast else 2, 2, 3, 4, 5, 6])
            p[10:16] = b"\x11\x22\x33\x44\x55\x66" if addr2_match else b"\x99\x88\x77\x66\x55\x44"
            p[16:22] = p[4:10] if same_da_bssid else b"\xaa\xbb\xcc\xdd\xee\xff"
            p[22:24] = pack("<H", seq)
            p[24] = 127
            p[25:28] = b"\x18\xfe\x34"
            p[32] = 127
            p[33:36] = b"\x18\xfe\x34"
            yield case((vif, eb, -50 & 0xffffffff, 6), [
                *base, (rxbuf + 44, pack("<I", flen)), (priv, pack("<I", 0)),
                (pkt, bytes(p)),
                (vif + 228, pack("<I", bss if has_bss else 0)),
                (ic + 116, pack("<I", mesh)), (ic + 516, pack("<H", bip_en)), (ic + 509, b"\x01"),
                (arena + 0x3400 + 70, bytes([scan])),
                (w26.RET_MAP["sta_bip_check"], pack("<I", bip_rc)),
                (w26.RET_MAP["ieee80211_ampdu_reorder"], pack("<I", reorder_rc)),
                (w26.RET_MAP["check_bss_queue"], pack("<I", check_bss_rc)),
                (w26.RET_MAP["mesh_cb_1"], pack("<I", 2 if addr2_match == 0 and fc0 == 0x80 else 0)),
                (bss + 246, b"\x00" if dup else b"\x01"),
                (bss + 210, pack("<H", 0x10 if dup else 0)),
                (bss + 210 + 2 * 17, pack("<H", seq if dup else 0)),
                (bss2 + 246, b"\x00" if dup else b"\x01"),
                (bss2 + 210, pack("<H", 0x10 if dup else 0)),
                (bss2 + 210 + 2 * 17, pack("<H", seq if dup else 0)),
                (bss + 246 + 17, b"\x00" if dup else b"\x01"),
            ])
        # Extra action cases: cat!=127, OUI mismatch, short vendor action
        for flen, cat, oui, tail in (
            (40, 3, b"\x18\xfe\x34", 0),
            (40, 127, b"\x00\x00\x00", 0),
            (40, 127, b"\x18\xfe\x00", 0),  # first two OUI bytes alone are insufficient
            (40, 127, b"\x18\xfe\x34", 1),  # byte after the three-byte OUI is irrelevant
            (28, 127, b"\x18\xfe\x34", 0),
            (31, 127, b"\x18\xfe\x34", 0),  # one byte below protected-body minimum
            (32, 127, b"\x18\xfe\x34", 0),  # exact protected-body minimum
        ):
            p = bytearray(48)
            p[0], p[1] = 0xd0, 0x00
            p[4:10] = b"\x02\x02\x03\x04\x05\x06"
            p[10:16] = b"\x11\x22\x33\x44\x55\x66"
            p[24] = cat
            p[25:28] = oui
            p[28] = tail
            yield case((vif, eb, -50 & 0xffffffff, 6), [
                *base, (rxbuf + 44, pack("<I", flen)), (priv, pack("<I", 0)), (pkt, bytes(p)),
            ])
        # Cover 0x356 (mesh_cb_1=0 -> fallthrough to 0x394), 0x382 (scan + non-beacon/probe), 0x38a (non-mesh mismatch)
        for fc0, mesh, scan in ((0x80, 1, 0), (0x40, 0, 1), (0x40, 0, 0)):
            p = bytearray(48)
            p[0] = fc0
            p[4:10] = b"\x02\x02\x03\x04\x05\x06"
            p[10:16] = b"\x99\x88\x77\x66\x55\x44"
            yield case((vif, eb, -50 & 0xffffffff, 6), [
                *base, (rxbuf + 44, pack("<I", 40)), (priv, pack("<I", 0)), (pkt, bytes(p)),
                (ic + 116, pack("<I", mesh)), (arena + 0x3400 + 70, bytes([scan])),
                (w26.RET_MAP["mesh_cb_1"], pack("<I", 0)),
            ])
        # A non-mesh, non-scan beacon from another BSSID must be rejected by
        # the first term of the three-way mismatch guard.
        p = bytearray(48)
        p[0] = 0x80
        p[4:10] = b"\x02\x02\x03\x04\x05\x06"
        p[10:16] = b"\x99\x88\x77\x66\x55\x44"
        yield case((vif, eb, -50 & 0xffffffff, 6), [
            *base, (rxbuf + 44, pack("<I", 40)), (priv, pack("<I", 0)), (pkt, bytes(p)),
            (ic + 116, pack("<I", 0)), (arena + 0x3400 + 70, b"\x00"),
            (w26.RET_MAP["mesh_cb_1"], pack("<I", 0)),
        ])
        # The mesh lookup accepts exactly return classes 2 and 4; class 3
        # falls through to the ordinary BSSID rejection path.
        for lookup_rc in (3, 4):
            p = bytearray(48)
            p[0] = 0x80
            p[4:10] = b"\x02\x02\x03\x04\x05\x06"
            p[10:16] = b"\x99\x88\x77\x66\x55\x44"
            yield case((vif, eb, -50 & 0xffffffff, 6), [
                *base, (rxbuf + 44, pack("<I", 40)), (priv, pack("<I", 0)), (pkt, bytes(p)),
                (ic + 116, pack("<I", 1)), (arena + 0x3400 + 70, b"\x00"),
                (w26.RET_MAP["mesh_cb_1"], pack("<I", lookup_rc)),
            ])
        # Both address comparisons are six bytes, not five.  The first case
        # differs from the BSSID only in byte 5; the second makes DA and
        # BSSID share five bytes but keeps them semantically distinct.
        for partial_addr2, partial_da_bssid in ((1, 0), (0, 1)):
            p = bytearray(48)
            p[0], p[1] = 0x08, 0x02
            p[4:10] = b"\x02\x02\x03\x04\x05\x06"
            p[10:16] = (b"\x11\x22\x33\x44\x55\x67" if partial_addr2 else
                        b"\x11\x22\x33\x44\x55\x66")
            p[16:22] = (b"\x02\x02\x03\x04\x05\x07" if partial_da_bssid else
                        b"\xaa\xbb\xcc\xdd\xee\xff")
            yield case((vif, eb, -50 & 0xffffffff, 6), [
                *base, (rxbuf + 44, pack("<I", 40)), (priv, pack("<I", 0)), (pkt, bytes(p)),
                (ic + 116, pack("<I", 0)), (ic + 509, b"\x01"),
                (w26.RET_MAP["ieee80211_ampdu_reorder"], pack("<I", 0)),
            ])
        return
    if name == "sta_recv_assoc":
        bss, vif, wh, ie_buf, wpa, mfuncs = (
            arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1900, arena + 0x1c00, arena + 0x3b00,
        )
        base = [
            *osi_base,
            (bss, pack("<I", vif)), (bss + 50, b"\x02"), (bss + 44, pack("<H", 2)),
            (ic + 436, pack("<I", wpa)), (wpa + 96, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_2"])),
            (mfuncs + 4, pack("<I", w26.CALLBACK_ADDRS["mesh_cb_1"])),
            (mfuncs + 8, pack("<I", w26.CALLBACK_ADDRS["mesh_cb_0"])),
            (mfuncs + 20, pack("<I", w26.CALLBACK_ADDRS["mesh_cb_1"])),
            (mfuncs + 24, pack("<I", w26.CALLBACK_ADDRS["mesh_apply_extra_cb"])),
            (mfuncs + 76, pack("<I", w26.CALLBACK_ADDRS["mesh_cb_1"])),
            (mfuncs + 80, pack("<I", w26.CALLBACK_ADDRS["mesh_cb_2"])),
            (mfuncs + 104, pack("<I", w26.CALLBACK_ADDRS["mesh_cb_3"])),
            (ic + 156, pack("<I", w26.CALLBACK_ADDRS["vendor_ie_cb"])),
            (ic + 200, pack("<I", w26.CALLBACK_ADDRS["vendor_ie_cb2"])),
            (ic + 204, pack("<I", 0x1234)),
            (arena + 0x890, pack("<I", 0x55667788)),
        ]
        # Status != 0: status=18, status=1, status=30 (comeback: not found, short, bad type, zero, >5000, retry>=2, retry<2)
        for st, find_ie_val, cb_ie, retries, short_efrm in (
            (18, 0, b"", 0, 0),
            (1, 0, b"", 0, 0),
            (30, 0, b"", 0, 0),
            (30, wh + 30, bytes([56, 5, 3, 100, 0, 0, 0]), 0, 1),
            (30, wh + 30, bytes([56, 5, 2, 100, 0, 0, 0]), 0, 0),
            (30, wh + 30, bytes([56, 5, 3, 0, 0, 0, 0]), 0, 0),
            (30, wh + 30, bytes([56, 5, 3, 0x88, 0x13, 0, 0]), 0, 0),
            (30, wh + 30, bytes([56, 5, 3, 0x89, 0x13, 0, 0]), 0, 0),
            (30, wh + 30, bytes([56, 5, 3, 200, 0, 0, 0]), 1, 0),
            (30, wh + 30, bytes([56, 5, 3, 200, 0, 0, 0]), 0, 0),
        ):
            frm = bytearray(30)
            frm[24:30] = pack("<HHH", 0x0401, st, 0xc001)
            efrm = (wh + 30 + 4) if short_efrm else (wh + 30 + len(cb_ie))
            yield case((bss, wh, efrm, 16, -45), [
                *base, (wh, bytes(frm) + cb_ie),
                (w26.RET_MAP["ieee80211_find_ie"], pack("<I", find_ie_val)),
                (bss + 948, bytes([retries])),
            ])
        # The timeout IE must be present through byte 6; an end pointer one
        # byte short must not let the callback consume the four-byte delay.
        timeout_ie = bytes([56, 5, 3, 100, 0, 0, 0])
        frm = bytearray(30)
        frm[24:30] = pack("<HHH", 0x0401, 30, 0xc001)
        yield case((bss, wh, wh + 30 + 6, 16, -45), [
            *base, (wh, bytes(frm) + timeout_ie),
            (w26.RET_MAP["ieee80211_find_ie"], pack("<I", wh + 30)),
            (bss + 948, b"\x00"),
        ])
        # Status == 0: rich IE stream exercising all IE branches
        ies_full = (
            bytes([1, 4, 0x82, 0x84, 0x8b, 0x96]) +
            bytes([2, 1, 0]) +
            bytes([50, 2, 0x0c, 0x12]) +
            bytes([55, 1, 0]) +
            bytes([45, 26]) + bytes(26) +
            bytes([61, 22]) + bytes(22) +
            bytes([48, 4, 1, 0, 0, 0]) +
            bytes([74, 14]) + bytes(14) +
            bytes([90, 3, 0x10, 0x00, 0x01]) +
            bytes([100, 1, 0]) +
            bytes([127, 4, 0x01, 0, 0, 0]) +
            bytes([255, 0]) +
            bytes([255, 4, 31, 1, 2, 3]) +
            bytes([255, 4, 32, 1, 2, 3]) +
            bytes([240, 1, 0]) +
            bytes([221, 2, 0, 0]) +
            bytes([221, 6, 0x00, 0x50, 0xf2, 0x02, 0x01, 0x01]) +
            bytes([221, 8, 0x18, 0xfe, 0x34, 0x07, 0x01, 0x02, 0x03, 0x04]) +
            bytes([221, 10, 0x18, 0xfe, 0x34, 0xdd, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06]) +
            bytes([221, 6, 0x00, 0x11, 0x22, 0x33, 0x44, 0x55])
        )
        frm0 = bytearray(30)
        frm0[24:30] = pack("<HHH", 0x0401, 0, 0xc001)

        def assoc_case(ies_cur, extra=()):
            """Successful-response baseline for focused IE and state boundaries."""
            return case((bss, wh, wh + 30 + len(ies_cur), 16, -40), [
                *base, (wh, bytes(frm0) + ies_cur),
                (vif + 164, pack("<I", 0)), (vif + 172, pack("<I", 1)),
                (vif + 324, pack("<I", 0)),
                (ic, pack("<I", arena + 0x2800)),
                (ic + 28, pack("<I", 0)), (ic + 116, pack("<I", 0)),
                (ic + 572, pack("<I", 0)), (ic + 680, pack("<I", 0)),
                (ic + 509, b"\x04"),
                (bss + 12, pack("<I", 0)), (bss + 44, pack("<H", 2)),
                (bss + 50, b"\x02"),
                (w26.RET_MAP["ieee80211_parse_wmeparams"], pack("<I", 0)),
                (w26.RET_MAP["sta_is_bss_max_idle_enabled"], pack("<I", 0)),
                (w26.RET_MAP["ieee80211_is_lr_only"], pack("<I", 0)),
                (w26.RET_MAP["wpa_cb_2"], pack("<I", 0)),
                (w26.RET_MAP["mesh_cb_0"], pack("<I", 0)),
                (w26.RET_MAP["mesh_cb_1"], pack("<I", 0)),
                (w26.RET_MAP["mesh_cb_2"], pack("<I", 0)),
                (w26.RET_MAP["mesh_cb_3"], pack("<I", 0)),
                *extra,
            ])

        rates2 = bytes([1, 2, 0x82, 0x84])
        # Loop-end and element-size boundaries: one trailing byte, one complete
        # zero-length extension element, and an IE header one payload byte short.
        yield assoc_case(rates2 + bytes([99]))
        yield assoc_case(rates2 + bytes([255, 0]))
        yield assoc_case(rates2 + bytes([2, 1]))

        # Supported-rate limits are 15 entries, both for the base element and
        # for the combined base/extended count.
        yield assoc_case(bytes([1, 15]) + bytes(range(15)))
        yield assoc_case(bytes([1, 16]) + bytes(range(16)))
        yield assoc_case(bytes([1, 10]) + bytes(range(10)) +
                         bytes([50, 5]) + bytes(range(5)))

        wme4 = bytes([221, 4, 0x00, 0x50, 0xf2, 0x02])
        wme3_spill = bytes([221, 3, 0x00, 0x50, 0xf2, 0x02, 0])
        # Exact and one-short vendor lengths make the >=4 guards observable;
        # owner bit 0 alone must not masquerade as WME enable bit 13.
        yield assoc_case(rates2 + wme4, [
            (vif + 164, pack("<I", 0x2000)), (bss + 12, pack("<I", 0x10)),
        ])
        yield assoc_case(rates2 + wme3_spill, [
            (vif + 164, pack("<I", 0x2000)),
        ])
        yield assoc_case(rates2 + wme4, [
            (vif + 164, pack("<I", 1)),
        ])

        lr4 = bytes([221, 4, 0x18, 0xfe, 0x34, 0x07])
        lr3_spill = bytes([221, 3, 0x18, 0xfe, 0x34, 0x07, 0])
        yield assoc_case(rates2 + lr4, [(ic + 680, pack("<I", 1))])
        yield assoc_case(rates2 + lr3_spill, [(ic + 680, pack("<I", 1))])

        ht_info_ie = bytes([61, 2, 0, 0])
        vendor_ht4 = bytes([221, 4, 0x00, 0x90, 0x4c, 0x33])
        vendor_ht3_spill = bytes([221, 3, 0x00, 0x90, 0x4c, 0x33, 0])
        real_ht_cap = bytes([45, 2, 0, 0])
        # Vendor HT recognition, its owner flag, and the existing-HT-cap guard
        # each affect the pointer passed to the later HT setup callbacks.
        yield assoc_case(rates2 + vendor_ht4 + ht_info_ie, [
            (vif + 324, pack("<I", 0x10080000)),
        ])
        yield assoc_case(rates2 + vendor_ht3_spill + ht_info_ie, [
            (vif + 324, pack("<I", 0x10080000)),
        ])
        yield assoc_case(rates2 + real_ht_cap + vendor_ht4 + ht_info_ie, [
            (vif + 324, pack("<I", 0x10080000)),
        ])
        yield assoc_case(rates2 + vendor_ht4 + ht_info_ie, [
            (vif + 324, pack("<I", 1)),
        ])
        yield assoc_case(rates2 + real_ht_cap + ht_info_ie, [
            (vif + 324, pack("<I", 1)),
        ])

        vendor4 = bytes([221, 4, 0x11, 0x22, 0x33, 0x44])
        vendor3_spill = bytes([221, 3, 0x11, 0x22, 0x33, 0x44, 0])
        vendor_oui_bit0 = bytes([221, 4, 0x19, 0xfe, 0x34, 0x01])
        yield assoc_case(rates2 + vendor4)
        yield assoc_case(rates2 + vendor3_spill)
        yield assoc_case(rates2 + vendor_oui_bit0)

        # Distinguish the third mesh classifier and grade all four arguments
        # to the final mesh-apply callback, including its required zero flag.
        yield assoc_case(rates2 + vendor4, [
            (ic + 116, pack("<I", 1)),
            (w26.RET_MAP["mesh_cb_3"], pack("<I", 1)),
        ])

        # Short-slot/ERP state accepts node modes 2 and 3 only, and tests bit
        # 1 of the capability halfword.  Seed the destination around both set
        # and clear paths so mask mutations remain visible.
        for mode, cap, ic28 in ((3, 2, 0), (1, 2, 0), (4, 2, 0),
                                (2, 1, 0), (1, 2, 0x00100001)):
            yield assoc_case(rates2, [
                (bss + 50, bytes([mode])), (bss + 44, pack("<H", cap)),
                (ic + 28, pack("<I", ic28)),
            ])

        for wme_rc, ht_en, max_idle, mesh, ic572, ic509, wpa_rc, lr_en, lr_only, bss50, bss44, vif164, vif172, vif324, cb156, cb200, m0, m1, m2, m3 in (
            (0, 1, 1, 1, 1, 15, 0, 1, 1, 2, 2, 0x2000, 0, 0x80000, 1, 1, 0, 1, 0, 0),
            (-1 & 0xffffffff, 0, 0, 0, 0, 15, -1 & 0xffffffff, 0, 0, 5, 0, 0x2000, 99, 0, 0, 0, 0, 0, 1, 0),
            (0, 1, 1, 1, 1, 15, 1, 1, 0, 2, 0, 0, 0, 0x80000, 1, 1, 0, 0, 0, 1),
            (0, 1, 0, 1, 0, 4, 0, 0, 0, 2, 2, 0x2000, 1, 0x80000, 1, 1, 0, 0, 1, 0),
            (0, 1, 0, 1, 0, 4, 0, 0, 0, 2, 2, 0x2000, 1, 0x80000, 1, 1, 0, 0, 0, 0),
            (0, 1, 0, 1, 0, 4, 0, 0, 0, 2, 2, 0x2000, 1, 0x80000, 1, 1, 1, 0, 0, 0),
        ):
            yield case((bss, wh, wh + 30 + len(ies_full), 16, -40), [
                *base, (wh, bytes(frm0) + ies_full),
                (vif + 164, pack("<I", vif164)),
                (vif + 172, pack("<I", vif172)),
                (vif + 324, pack("<I", vif324)),
                (ic + 116, pack("<I", mesh)), (ic + 572, pack("<I", ic572)),
                (ic + 680, pack("<I", lr_en)), (ic + 509, bytes([ic509])),
                (ic + 156, pack("<I", w26.CALLBACK_ADDRS["vendor_ie_cb"] if cb156 else 0)),
                (ic + 200, pack("<I", w26.CALLBACK_ADDRS["vendor_ie_cb2"] if cb200 else 0)),
                (ic, pack("<I", arena + 0x2800)),
                (bss + 50, bytes([bss50])), (bss + 44, pack("<H", bss44)),
                (w26.RET_MAP["ieee80211_parse_wmeparams"], pack("<I", wme_rc)),
                (w26.RET_MAP["sta_is_bss_max_idle_enabled"], pack("<I", max_idle)),
                (w26.RET_MAP["ieee80211_is_lr_only"], pack("<I", lr_only)),
                (w26.RET_MAP["wpa_cb_2"], pack("<I", wpa_rc)),
                (w26.RET_MAP["mesh_cb_0"], pack("<I", m0)),
                (w26.RET_MAP["mesh_cb_1"], pack("<I", m1)),
                (w26.RET_MAP["mesh_cb_2"], pack("<I", m2)),
                (w26.RET_MAP["mesh_cb_3"], pack("<I", m3)),
            ])
        # Minimal IEs (no xrates, no htcap/htinfo, no max_idle, no rsn, extcap[2]=0, vendor HT cap/info)
        ies_min = (
            bytes([1, 2, 0x82, 0x84]) +
            bytes([127, 4, 0x00, 0, 0, 0]) +
            bytes([221, 2, 0, 0]) +
            bytes([221, 6, 0x00, 0x90, 0x4c, 0x33, 0, 0]) +
            bytes([221, 6, 0x00, 0x90, 0x4c, 0x33, 0, 0]) +
            bytes([221, 6, 0x00, 0x90, 0x4c, 0x34, 0, 0]) +
            bytes([61, 22]) + bytes(22) +
            bytes([221, 6, 0x00, 0x90, 0x4c, 0x34, 0, 0]) +
            bytes([221, 6, 0x00, 0x90, 0x4c, 0x99, 0, 0])
        )
        for ies_cur in (ies_min, bytes([1, 2, 0x82, 0x84]) + bytes([45, 26]) + bytes(26), bytes([1, 2, 0x82, 0x84])):
            yield case((bss, wh, wh + 30 + len(ies_cur), 16, -40), [
                *base, (wh, bytes(frm0) + ies_cur),
                (vif + 164, pack("<I", 0x2000)), (vif + 324, pack("<I", 0x10080000)),
                (ic + 572, pack("<I", 1)), (ic + 509, b"\x0f"), (ic, pack("<I", arena + 0x2800)),
                (w26.RET_MAP["wpa_cb_2"], pack("<I", 0)),
            ])
        # Also missing rates / too many rates / truncated IE / xrates overflow
        yield case((bss, wh, wh + 30, 16, -40), [*base, (wh, bytes(frm0))])
        yield case((bss, wh, wh + 30 + 20, 16, -40), [*base, (wh, bytes(frm0) + bytes([1, 18]) + bytes(18))])
        yield case((bss, wh, wh + 30 + 20, 16, -40), [*base, (wh, bytes(frm0) + bytes([1, 10]) + bytes(10) + bytes([50, 6]) + bytes(6))])
        yield case((bss, wh, wh + 30 + 3, 16, -40), [*base, (wh, bytes(frm0) + bytes([1, 10, 0]))])
        return
    if name == "sta_recv_mgmt":
        vif, bss, bss2, eb, hdr, pkt, priv, wpa, chm, scanp, mfuncs, iav = (
            arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1c00,
            arena + 0x1d00, arena + 0x1e00, arena + 0x2000, arena + 0x2100,
            arena + 0x2200, arena + 0x2300, arena + 0x3b00, arena + 0x2400,
        )
        base = [
            *osi_base,
            (eb + 4, pack("<I", hdr)), (eb + 22, pack("<H", 32)), (eb + 44, pack("<I", priv)),
            (hdr + 4, pack("<I", pkt)),
            (vif + 228, pack("<I", bss)), (vif + 232, pack("<I", bss2)),
            (bss + 4, b"\x11\x22\x33\x44\x55\x66"), (bss2 + 4, b"\x11\x22\x33\x44\x55\x66"), (bss + 40, pack("<H", 100)),
            (ic + 16, pack("<I", vif)), (ic + 436, pack("<I", wpa)),
            (wpa + 84, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_2"])),
            (arena + 0x828, pack("<I", chm)), (chm + 80, b"\x06"),
            (arena + 0x824, pack("<I", scanp)), (scanp, pack("<I", 0x8000)),
            (mfuncs, pack("<I", w26.CALLBACK_ADDRS["mesh_cb_1"])),
            (mfuncs + 20, pack("<I", w26.CALLBACK_ADDRS["mesh_cb_2"])),
            (mfuncs + 40, pack("<I", w26.CALLBACK_ADDRS["mesh_cb_0"])),
            (arena + 0x3f40 + 4, pack("<II", 8, 8)),
            (arena + 0x3d20, b"\xff\xff\xff\xff\xff\xff"),
            (arena + 0x2600, b"\x11\x22\x33\x44\x55\x66"),
            (arena + 0x2620, pack("<II", 0, 0)),
            (arena + 0x2628, b"\x06"),
            (arena + 0x268f, b"\x7d"),
            (arena + 0x2690, bytes(range(0x41, 0x51))),
            (arena + 0x26a0, pack("<I", 0x78563412)),
            (arena + 0x26a4, b"\x00"),
            (priv + 8, b"\x06"),
        ]
        # 1) Unknown subtypes (0x00, 0x60, 0xe0)
        for sub in (0x00, 0x60, 0xe0):
            yield case((vif, eb, sub, -50, 6), base)
        # 2) Assoc/Reassoc resp (0x10, 0x30): state!=3, short len<=5, normal + wpa_cb
        for sub, st, plen, wpa_fn, ic616, assoc_rc in (
            (0x10, 2, 32, 0, 0, 0),
            (0x10, 3, 4, 0, 0, 0),
            (0x10, 3, 32, 0, 0, 0),
            (0x10, 3, 32, 1, 0, 0),
            (0x30, 3, 32, 1, 0xffff, 0),
            (0x10, 3, 32, 1, 0xffff, -1 & 0xffffffff),
        ):
            yield case((vif, eb, sub, -45, 6), [
                *base, (vif + 152, pack("<I", st)), (eb + 22, pack("<H", plen)),
                (wpa + 84, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_2"] if wpa_fn else 0)),
                (ic + 616, pack("<I", ic616)),
                (w26.RET_MAP["sta_recv_assoc"], pack("<I", assoc_rc)),
            ])
        # 3) Beacon / Probe resp (0x80, 0x50): rssi adjust, parse_beacon, connected, scan_parse_beacon, mesh, csa, pm probe
        p_bcn = bytearray(64)
        p_bcn[10:16] = b"\x11\x22\x33\x44\x55\x66"
        p_bcn[16:22] = b"\x11\x22\x33\x44\x55\x66"
        for sub, rssi, in_adj, r0, r1, ic664, scan_on, conn, pb_rc, spb_rc, mesh, root, pm148 in (
            (0x80, -20, 0, -50, -50, 1, 0, 1, 0, 0, 0, 0, 1),
            (0x80, -60, 1, -60, -60, 0, 1, 1, 0, -1 & 0xffffffff, 0, 0, 0),
            (0x50, -30, 1, -30, -25, 0, 0, 1, 0, 0, 1, 1, 1),
            (0x80, -40, 0, -40, -40, 0, 0, 0, 1, 0, 1, 0, 0),
            (0x80, -40, 0, -40, -40, 0, 0, 1, 0, 0, 1, 0, 0),
        ):
            yield case((vif, eb, sub, rssi & 0xffffffff, 6), [
                *base, (pkt, bytes(p_bcn)), (vif + 152, pack("<I", 5)), (vif + 148, bytes([pm148])),
                (vif + 550, pack("<H", 6)), (bss + 10, b"\x04"), (bss + 758, b"\x00"),
                (ic + 664, bytes([ic664])), (ic + 116, pack("<I", mesh)),
                (arena + 0x3400 + 70, bytes([scan_on])), (arena + 0x367c, bytes([root])),
                (arena + 0x36b0, bytes([in_adj])), (arena + 0x36a8, pack("<ii", r0, r1)),
                (arena + 0x36a4, b"\x00"),
                (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", pb_rc)),
                (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", conn)),
                (w26.RET_MAP["scan_parse_beacon"], pack("<I", spb_rc)),
            ])
        # Extra beacon/probe cases for remaining branches
        csa_ie = arena + 0x2640
        for (sub, has_bss, fc1, sa_ok, bssid_ok, b758, rssi, in_adj, r0, r1, chm_ch, spb_rc,
             conn, mesh, root, scan_on, scan_fl, ic487, csa_on, csa_cnt, mesh_ie_on,
             b10, b40, tsf_hi, pm148, vif_st) in (
            (0x80, 0, 0, 1, 1, 0, -40, 0, -40, -40, 6, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 4, 100, 0, 0, 5),
            (0x80, 1, 1, 0, 0, 1, -20, 1, -60, -50, 6, 0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 4, 100, 0, 0, 5),
            (0x80, 1, 0, 1, 1, 1, -40, 1, -50, -60, 1, -1 & 0xffffffff, 1, 0, 0, 1, 0, 0, 0, 0, 0, 4, 100, 9000000, 0, 5),
            (0x80, 1, 0, 1, 1, 0, -40, 0, -40, -40, 1, -1 & 0xffffffff, 1, 1, 1, 0, 0, 0, 0, 0, 1, 4, 100, 0, 0, 5),
            (0x80, 1, 0, 1, 1, 0, -40, 0, -40, -40, 1, -1 & 0xffffffff, 1, 1, 0, 1, 0x8000, 1, 0, 0, 1, 4, 100, 0, 0, 5),
            (0x80, 1, 0, 1, 1, 0, -40, 0, -40, -40, 6, -1 & 0xffffffff, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 100, 9000000, 1, 5),
            (0x80, 1, 0, 1, 1, 0, -40, 0, -40, -40, 6, -1 & 0xffffffff, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 100, 0, 0, 5),
            (0x80, 1, 0, 1, 1, 0, -40, 0, -40, -40, 6, 0, 1, 1, 1, 0, 0, 0, 1, 5, 1, 4, 10, 0, 0, 5),
            (0x80, 1, 0, 1, 1, 0, -40, 0, -40, -40, 6, 0, 1, 1, 0, 0, 0, 0, 1, 20, 1, 4, 65000, 0, 0, 5),
            (0x80, 1, 0, 1, 1, 0, -40, 0, -40, -40, 6, 0, 1, 0, 0, 0, 0, 0, 1, 20, 0, 4, 100, 0, 0, 3),
            (0x50, 1, 0, 1, 0, 0, -40, 0, -40, -40, 6, 0, 1, 0, 0, 0, 0, 0, 1, 20, 0, 4, 100, 0, 0, 5),
            (0x80, 1, 0, 1, 0, 0, -40, 0, -40, -40, 6, 0, 1, 0, 0, 0, 0, 0, 1, 20, 0, 4, 100, 0, 0, 5),
            (0x80, 1, 0, 1, 0, 0, -40, 0, -40, -40, 6, -1 & 0xffffffff, 1, 0, 0, 0, 0, 0, 0, 0, 0, 4, 100, 9000000, 0, 5),
            (0x80, 1, 0, 1, 1, 0, -40, 0, -40, -40, 6, -1 & 0xffffffff, 1, 0, 0, 0, 0, 0, 0, 0, 0, 4, 100, 1000, 0, 5),
            (0x80, 1, 0, 1, 0, 0, -40, 0, -40, -40, 6, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 4, 100, 0, 0, 5),
            (0x80, 1, 0, 1, 1, 0, -40, 0, -40, -40, 6, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1, 0, 100, 0, 0, 5),
            (0x80, 1, 0, 1, 1, 0, -40, 0, -40, -40, 6, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 100, 0, 0, 5),
            (0x80, 1, 0, 1, 1, 0, -40, 0, -40, -40, 1, 0, 1, 0, 0, 1, 0x8000, 0, 1, 20, 0, 4, 100, 0, 0, 5),
            (0x80, 1, 0, 1, 1, 0, -40, 0, -40, -40, 1, 0, 1, 1, 0, 1, 0x8000, 0, 1, 20, 1, 4, 100, 0, 0, 5),
            (0x80, 1, 0, 1, 1, 0, -40, 0, -40, -40, 6, 0, 1, 1, 1, 0, 0, 0, 1, 20, 1, 4, 100, 0, 0, 5),
        ):
            p = bytearray(64)
            p[1] = fc1
            p[10:16] = b"\x11\x22\x33\x44\x55\x66" if sa_ok else b"\x99\x88\x77\x66\x55\x44"
            p[16:22] = b"\x11\x22\x33\x44\x55\x66" if bssid_ok else b"\x99\x88\x77\x66\x55\x44"
            yield case((vif, eb, sub, rssi & 0xffffffff, 6), [
                *base, (pkt, bytes(p)), (vif + 228, pack("<I", bss if has_bss else 0)),
                (vif + 152, pack("<I", vif_st)), (vif + 148, bytes([pm148])),
                (vif + 550, pack("<H", 6)), (bss + 10, bytes([b10])), (bss + 40, pack("<H", b40)),
                (bss + 758, bytes([b758])), (bss + 32, pack("<I", 0)), (priv + 4, pack("<I", tsf_hi)),
                (chm + 80, bytes([chm_ch])), (scanp, pack("<I", scan_fl)),
                (ic + 116, pack("<I", mesh)), (ic + 487, bytes([ic487])),
                (arena + 0x3400 + 70, bytes([scan_on])), (arena + 0x367c, bytes([root])),
                (arena + 0x36b0, bytes([in_adj])), (arena + 0x36a8, pack("<ii", r0, r1)),
                (arena + 0x2600, b"\x11\x22\x33\x44\x55\x66" if bssid_ok else b"\x99\x88\x77\x66\x55\x44"),
                (arena + 0x2620, pack("<II", csa_ie if csa_on else 0, arena + 0x2650 if mesh_ie_on else 0)),
                (csa_ie, bytes([37, 3, 0, 11, csa_cnt])),
                (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
                (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", conn)),
                (w26.RET_MAP["scan_parse_beacon"], pack("<I", spb_rc)),
            ])
        # Also beacon with parsed channel = 0 (out of 1..13)
        yield case((vif, eb, 0x80, -40 & 0xffffffff, 6), [
            *base, (pkt, bytes(p_bcn)), (vif + 152, pack("<I", 5)),
            (arena + 0x2628, b"\x00"),
            (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
            (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", 1)),
            (w26.RET_MAP["scan_parse_beacon"], pack("<I", 0)),
        ])
        # 4) Auth (0xb0): state!=2, short, algo 0/1/2/3/9, retry dup SAE, mismatch
        for st, plen, algo, bss_algo, ic508, fc1, ic519, wpa_en in (
            (5, 32, 0, 0, 0, 0, 0, 0),
            (2, 4, 0, 0, 0, 0, 0, 0),
            (2, 32, 0, 0, 0, 0, 0, 1),
            (2, 32, 1, 0, 1, 0, 0, 0),
            (2, 32, 1, 1, 2, 0, 0, 0),
            (2, 32, 2, 2, 0, 0, 0, 0),
            (2, 32, 3, 3, 0, 8, 1, 0),
            (2, 32, 3, 3, 0, 8, 2, 0),
            (2, 32, 3, 3, 0, 0, 0, 0),
            (2, 32, 9, 9, 0, 0, 0, 0),
            (2, 32, 0, 2, 0, 0, 0, 0),
            (2, 32, 2, 0, 1, 0, 0, 0),
            (2, 32, 1, 0, 0, 0, 0, 0),
        ):
            p = bytearray(40)
            p[1] = fc1
            p[24:30] = pack("<HHH", algo, 1, 0)
            yield case((vif, eb, 0xb0, -50 & 0xffffffff, 6), [
                *base, (pkt, bytes(p)), (vif + 152, pack("<I", st)), (eb + 22, pack("<H", plen)),
                (bss + 946, pack("<H", bss_algo)), (ic + 508, bytes([ic508])),
                (ic + 519, bytes([ic519])), (ic + 616, pack("<I", 0x800 if wpa_en else 0)),
                (wpa + 84, pack("<I", 0 if algo == 9 else w26.CALLBACK_ADDRS["wpa_cb_2"])),
            ])
        # 5) Deauth (0xc0) & Disassoc (0xa0): unprotected/protected/mfp/sa_query/broadcast
        for sub, st, mfp, b12, fc1, da0, ccmp_rc, reason, plen, b764 in (
            (0xc0, 1, 0, 0, 0, 0xaa, 0, 3, 32, 0),
            (0xc0, 2, 0, 0, 0, 0xaa, 0, 3, 1, 0),
            (0xc0, 5, 1, 0, 0, 0xaa, 0, 3, 32, 0),
            (0xc0, 5, 1, 1, 0x40, 0xaa, 0, 3, 32, 0),
            (0xc0, 5, 1, 1, 0x40, 0xaa, 1, 3, 32, 0),
            (0xc0, 5, 1, 1, 0x00, 0xaa, 0, 6, 32, 0),
            (0xc0, 5, 1, 1, 0x00, 0xaa, 0, 6, 32, 1),
            (0xc0, 5, 1, 1, 0x00, 0xaa, 0, 6, 1, 0),
            (0xc0, 5, 1, 1, 0x00, 0xaa, 0, 1, 32, 0),
            (0xc0, 5, 1, 1, 0x00, 0xab, 0, 6, 32, 0),
            (0xa0, 1, 0, 0, 0, 0xaa, 0, 8, 32, 0),
            (0xa0, 2, 0, 0, 0, 0xaa, 0, 8, 1, 0),
            (0xa0, 5, 1, 0, 0, 0xaa, 0, 8, 32, 0),
            (0xa0, 5, 0, 0, 0x40, 0xaa, 0, 8, 32, 0),
            (0xa0, 5, 0, 0, 0, 0xff, 0, 8, 32, 0),
            (0xa0, 5, 0, 0, 0, 0x12, 0, 8, 32, 0),
            (0xa0, 5, 1, 1, 0x40, 0xaa, 0, 8, 32, 0),
            (0xa0, 5, 1, 1, 0x40, 0xaa, 1, 8, 32, 0),
            (0xa0, 5, 1, 1, 0x00, 0xaa, 0, 7, 32, 0),
            (0xa0, 5, 1, 1, 0x00, 0xaa, 0, 7, 1, 0),
            (0xa0, 5, 1, 1, 0x00, 0xff, 0, 7, 32, 0),
        ):
            p = bytearray(40)
            p[1] = fc1
            p[4:10] = bytes([da0, 0xbb, 0xcc, 0xdd, 0xee, 0x01]) if da0 != 0xff else b"\xff\xff\xff\xff\xff\xff"
            p[24:26] = pack("<H", reason)
            yield case((vif, eb, sub, -50 & 0xffffffff, 6), [
                *base, (pkt, bytes(p)), (vif + 152, pack("<I", st)), (eb + 22, pack("<H", plen)),
                (ic + 516, pack("<H", mfp)), (bss + 12, pack("<I", b12)),
                (bss + 308, b"\x00"), (bss + 764, bytes([b764])),
                (w26.RET_MAP["ieee80211_ccmp_decrypt"], pack("<I", ccmp_rc)),
            ])
        # 6) Action (0xd0): mfp, protected, espnow, offchan, parse/recv action, robust
        for mfp, fc1, iav_ok, iav185, dec_rc, off_on, off_rc, cat, act, rob, st, wpa_en, wpa_fn, wpa_rc, ic620, pa_rc, has_bss, has_bss2, bcast in (
            (1, 0x40, 1, 0, 0, 0, 0, 127, 0, 0, 5, 1, 1, 1, 0xffffffff, 0, 1, 1, 0),
            (1, 0x40, 1, 1, 0, 0, 0, 127, 0, 0, 5, 1, 1, 0, 0xffffffff, 0, 1, 1, 0),
            (1, 0x41, 1, 0, 1, 0, 0, 127, 0, 0, 5, 0, 0, 1, 0, 0, 0, 1, 0),
            (1, 0x40, 0, 0, 0, 1, 0, 4, 33, 0, 5, 1, 1, 1, 0, 0, 1, 1, 0),
            (1, 0x40, 1, 0, 1, 0, 0, 127, 0, 0, 5, 0, 1, 1, 0xffffffff, 0, 1, 1, 0),
            (0, 0x40, 0, 0, 0, 1, 1, 4, 0, 1, 5, 0, 0, 1, 0, 1, 0, 1, 0),
            (0, 0x00, 0, 0, 0, 0, 0, 126, 0, 0, 5, 0, 0, 1, 0, 0, 0, 0, 0),
            (0, 0x00, 0, 0, 0, 0, 0, 126, 0, 0, 5, 0, 0, 1, 0, 1, 0, 1, 0),
            (0, 0x00, 0, 0, 0, 0, 0, 4, 33, 0, 5, 0, 0, 1, 0, 0, 1, 1, 0),
            (0, 0x00, 0, 0, 0, 0, 0, 4, 0, 0, 5, 0, 0, 1, 0, 0, 1, 1, 0),
            (0, 0x00, 0, 0, 0, 0, 0, 3, 0, 1, 5, 0, 1, 1, 0, 0, 1, 1, 0),
            (1, 0x00, 0, 0, 0, 0, 0, 3, 0, 1, 5, 0, 0, 1, 0, 0, 1, 1, 0),
            (1, 0x00, 1, 0, 0, 0, 0, 3, 0, 1, 5, 0, 0, 1, 0, 0, 1, 1, 0),
            (1, 0x01, 1, 0, 0, 0, 0, 3, 0, 0, 5, 0, 0, 1, 0, 0, 1, 1, 0),
            (0, 0x00, 0, 0, 0, 0, 0, 126, 0, 0, 2, 0, 0, 1, 0, 0, 0, 1, 1),
            (0, 0x00, 0, 0, 0, 0, 0, 3, 0, 0, 2, 0, 0, 1, 0, 0, 1, 1, 0),
        ):
            p = bytearray(48)
            p[1] = fc1
            p[4:10] = b"\xff\xff\xff\xff\xff\xff" if bcast else b"\xaa\xbb\xcc\xdd\xee\x01"
            p[24], p[25] = cat, act
            yield case((vif, eb, 0xd0, -50 & 0xffffffff, 6), [
                *base, (pkt, bytes(p)), (vif + 152, pack("<I", st)),
                (vif + 228, pack("<I", bss if has_bss else 0)),
                (vif + 232, pack("<I", bss2 if has_bss2 else 0)),
                (ic + 516, pack("<H", mfp)), (ic + 616, pack("<I", 0x2000 if wpa_en else 0)),
                (ic + 620, pack("<I", ic620)),
                (wpa + 84, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_2"] if wpa_fn else 0)),
                (w26.RET_MAP["get_iav_key"], pack("<I", iav if iav_ok else 0)),
                (iav + 185, bytes([iav185])),
                (w26.RET_MAP["ieee80211_decrypt_espnow_pkt"], pack("<I", dec_rc)),
                (w26.RET_MAP["ieee80211_ccmp_decrypt"], pack("<I", dec_rc)),
                (w26.RET_MAP["ieee80211_is_action_category_robust"], pack("<I", rob)),
                (w26.RET_MAP["offchan_in_progress"], pack("<I", off_on)),
                (w26.RET_MAP["offchan_recv_action"], pack("<I", off_rc)),
                (w26.RET_MAP["wpa_cb_2"], pack("<I", wpa_rc)),
                (w26.RET_MAP["ieee80211_parse_action"], pack("<I", pa_rc)),
            ])

        # Exact association length and callback-mask boundaries.  The one-hot
        # masks make the callback index and all eight callback arguments observable.
        for sub, plen, mask in ((0x10, 5, 2), (0x10, 6, 2), (0x10, 7, 2),
                                (0x30, 6, 8)):
            yield case((vif, eb, sub, -37 & 0xffffffff, 6), [
                *base, (vif + 152, pack("<I", 3)), (eb + 22, pack("<H", plen)),
                (ic + 616, pack("<I", mask)),
                (w26.RET_MAP["sta_recv_assoc"], pack("<I", 0)),
                (w26.RET_MAP["wpa_cb_2"], pack("<I", 0)),
            ])

        # RSSI hysteresis edges and a sixth-byte-only source-address mismatch.
        for rssi, in_adj, r0, r1 in ((-24, 0, -50, -50), (-25, 0, -50, -50),
                                     (-45, 1, -46, -46), (-46, 1, -46, -46),
                                     (-46, 1, -45, -46), (-46, 1, -46, -45)):
            yield case((vif, eb, 0x80, rssi & 0xffffffff, 6), [
                *base, (pkt, bytes(p_bcn)), (arena + 0x36b0, bytes([in_adj])),
                (arena + 0x36a8, pack("<ii", r0, r1)),
                (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 1)),
            ])
        p = bytearray(p_bcn)
        p[10:16] = b"\x11\x22\x33\x44\x55\x67"
        yield case((vif, eb, 0x80, -40 & 0xffffffff, 6), [
            *base, (pkt, bytes(p)), (bss + 758, b"\x00"),
            (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 1)),
        ])

        # Parsed-channel endpoints and exact beacon-timeout arithmetic.
        for channel in (13, 14):
            yield case((vif, eb, 0x80, -40 & 0xffffffff, 6), [
                *base, (pkt, bytes(p_bcn)), (vif + 152, pack("<I", 5)),
                (ic + 116, pack("<I", 1)), (arena + 0x367c, b"\x01"),
                (arena + 0x2628, bytes([channel])),
                (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
                (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", 1)),
                (w26.RET_MAP["scan_parse_beacon"], pack("<I", 0)),
            ])
        for elapsed in (6000000, 6000001):
            yield case((vif, eb, 0x80, -40 & 0xffffffff, 6), [
                *base, (pkt, bytes(p_bcn)), (vif + 152, pack("<I", 5)),
                (vif + 148, b"\x00"), (vif + 550, pack("<H", 6)),
                (priv + 3, b"\xaa" + pack("<I", elapsed)),
                (bss + 31, b"\xbb\x00\x00\x00\x00"),
                (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
                (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", 1)),
                (w26.RET_MAP["scan_parse_beacon"], pack("<I", 0xffffffff)),
            ])
        yield case((vif, eb, 0x80, -40 & 0xffffffff, 6), [
            *base, (pkt, bytes(p_bcn)), (vif + 148, b"\x00"),
            (vif + 152, pack("<I", 5)), (vif + 550, pack("<H", 6)),
            (ic + 116, pack("<I", 0)), (priv + 4, pack("<I", 6000100)),
            (bss + 32, pack("<I", 100)),
            (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
            (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", 1)),
            (w26.RET_MAP["scan_parse_beacon"], pack("<I", 0xffffffff)),
        ])

        # Distinct parsed mesh fields make every byte of the synthesized mesh
        # beacon payload visible.  CSA cases straddle the root's minimum count.
        yield case((vif, eb, 0x80, -41 & 0xffffffff, 6), [
            *base, (pkt, bytes(p_bcn)), (vif + 152, pack("<I", 5)),
            (bss + 10, b"\x04"), (ic + 116, pack("<I", 1)),
            (arena + 0x2624, pack("<I", arena + 0x2650)),
            (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
            (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", 1)),
            (w26.RET_MAP["scan_parse_beacon"], pack("<I", 0)),
        ])
        for count in (14, 15):
            yield case((vif, eb, 0x80, -42 & 0xffffffff, 6), [
                *base, (pkt, bytes(p_bcn)), (vif + 152, pack("<I", 5)),
                (bss + 10, b"\x04"), (ic + 116, pack("<I", 1)),
                (arena + 0x367c, b"\x01"),
                (arena + 0x2620, pack("<I", csa_ie)),
                (arena + 0x2624, pack("<I", arena + 0x2650)),
                (csa_ie, bytes([37, 3, 0, 11, count])),
                (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
                (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", 1)),
                (w26.RET_MAP["scan_parse_beacon"], pack("<I", 0)),
            ])

        # Beacon-interval normalization accepts exactly 100..60000 TU.
        for interval in (99, 100, 60000, 60001):
            yield case((vif, eb, 0x80, -43 & 0xffffffff, 6), [
                *base, (pkt, bytes(p_bcn)), (vif + 152, pack("<I", 5)),
                (bss + 10, b"\x04"), (bss + 40, pack("<H", interval)),
                (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
                (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", 1)),
                (w26.RET_MAP["scan_parse_beacon"], pack("<I", 0)),
            ])

        # Authentication length, field offsets, retry bit, and callback mask.
        p = bytearray(40)
        p[24:30] = pack("<HHH", 0, 0x1234, 0x5678)
        for plen in (5, 6, 7):
            yield case((vif, eb, 0xb0, -44 & 0xffffffff, 0x89abcdef), [
                *base, (pkt, bytes(p)), (vif + 152, pack("<I", 2)),
                (eb + 22, pack("<H", plen)), (ic + 616, pack("<I", 0x800)),
                (w26.RET_MAP["wpa_cb_2"], pack("<I", 0)),
            ])
        p = bytearray(40)
        p[24:30] = pack("<HHH", 3, 1, 0)
        yield case((vif, eb, 0xb0, -45 & 0xffffffff, 6), [
            *base, (pkt, bytes(p)), (vif + 152, pack("<I", 2)),
            (bss + 946, pack("<H", 3)), (ic + 519, b"\x01"),
        ])

        # State/length/reason boundaries for disconnect management frames.
        for st, plen, reason in ((3, 2, 8), (4, 2, 8), (5, 2, 5),
                                 (5, 2, 6), (5, 2, 7), (5, 2, 8)):
            p = bytearray(40)
            p[4:10] = b"\xaa\xbb\xcc\xdd\xee\x01"
            p[24:26] = pack("<H", reason)
            yield case((vif, eb, 0xc0, -46 & 0xffffffff, 6), [
                *base, (pkt, bytes(p)), (vif + 152, pack("<I", st)),
                (eb + 22, pack("<H", plen)), (ic + 516, pack("<H", 1)),
                (bss + 12, pack("<I", 1)), (bss + 764, b"\x00"),
            ])
        p = bytearray(40)
        p[4:10] = b"\xaa\xbb\xcc\xdd\xee\x02"
        p[24:26] = pack("<H", 8)
        yield case((vif, eb, 0xa0, -46 & 0xffffffff, 6), [
            *base, (pkt, bytes(p)), (vif + 152, pack("<I", 5)),
        ])

        # Protected-action PN selector, one-hot management masks, and public/
        # vendor category boundaries with only the broadcast node available.
        p = bytearray(48)
        p[1], p[24], p[27] = 0x40, 127, 0x80
        yield case((vif, eb, 0xd0, -47 & 0xffffffff, 6), [
            *base, (pkt, bytes(p)), (vif + 152, pack("<I", 5)),
            (ic + 516, pack("<H", 1)),
            (w26.RET_MAP["get_iav_key"], pack("<I", iav)), (iav + 185, b"\x02"),
            (w26.RET_MAP["ieee80211_decrypt_espnow_pkt"], pack("<I", 1)),
            (w26.RET_MAP["ieee80211_ccmp_decrypt"], pack("<I", 0)),
        ])
        for type_mask, subtype_mask in ((0, 1 << 3), (1 << 13, 0),
                                        (1 << 13, 1 << 3)):
            p = bytearray(48)
            p[24] = 3
            yield case((vif, eb, 0xd0, -48 & 0xffffffff, 6), [
                *base, (pkt, bytes(p)), (vif + 152, pack("<I", 5)),
                (ic + 616, pack("<I", type_mask)),
                (ic + 620, pack("<I", subtype_mask)),
                (w26.RET_MAP["get_iav_key"], pack("<I", 0)),
                (w26.RET_MAP["ieee80211_is_action_category_robust"], pack("<I", 0)),
                (w26.RET_MAP["wpa_cb_2"], pack("<I", 1)),
                (w26.RET_MAP["ieee80211_parse_action"], pack("<I", 1)),
            ])
        for category, action in ((4, 32), (4, 33), (4, 34), (126, 0), (127, 0)):
            p = bytearray(48)
            p[24], p[25] = category, action
            yield case((vif, eb, 0xd0, -49 & 0xffffffff, 6), [
                *base, (pkt, bytes(p)), (vif + 152, pack("<I", 2)),
                (vif + 228, pack("<I", 0)), (vif + 232, pack("<I", bss2)),
                (w26.RET_MAP["get_iav_key"], pack("<I", 0)),
                (w26.RET_MAP["ieee80211_is_action_category_robust"], pack("<I", 0)),
                (w26.RET_MAP["offchan_in_progress"], pack("<I", 0)),
                (w26.RET_MAP["ieee80211_parse_action"], pack("<I", 1)),
            ])
        p = bytearray(48)
        p[4:10] = b"\xff\xff\xff\xff\xff\xfe"
        p[24] = 127
        yield case((vif, eb, 0xd0, -50 & 0xffffffff, 6), [
            *base, (pkt, bytes(p)), (vif + 152, pack("<I", 5)),
            (w26.RET_MAP["get_iav_key"], pack("<I", iav)),
            (w26.RET_MAP["ieee80211_is_action_category_robust"], pack("<I", 0)),
            (w26.RET_MAP["offchan_in_progress"], pack("<I", 0)),
            (w26.RET_MAP["ieee80211_parse_action"], pack("<I", 1)),
        ])

        # Keep randomized fixture bytes from aliasing address-index, scan-mask,
        # and six-byte-comparison mutations in the beacon path.
        for header_index in (0, 2):
            p = bytearray(p_bcn)
            p[header_index] = 1
            p[1] = 0
            yield case((vif, eb, 0x80, -51 & 0xffffffff, 6), [
                *base, (pkt, bytes(p)), (bss + 758, b"\x00"),
                (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 1)),
            ])
        p = bytearray(p_bcn)
        p[16:22] = b"\x11\x22\x33\x44\x55\x67"
        yield case((vif, eb, 0x80, -51 & 0xffffffff, 6), [
            *base, (pkt, bytes(p)), (bss + 758, b"\x00"),
            (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 1)),
        ])
        for scan_byte, scan_flags in ((1, 0), (2, 0), (1, 1)):
            yield case((vif, eb, 0x80, -52 & 0xffffffff, 6), [
                *base, (pkt, bytes(p_bcn)), (vif + 152, pack("<I", 5)),
                (ic + 116, pack("<I", 1)), (ic + 487, b"\x00"),
                (arena + 0x367c, b"\x01"), (arena + 0x2628, b"\x0d"),
                (arena + 0x3400 + 70, bytes([scan_byte])),
                (scanp, pack("<I", scan_flags)),
                (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
                (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", 1)),
                (w26.RET_MAP["scan_parse_beacon"], pack("<I", 0)),
            ])

        partial_bssid = b"\x11\x22\x33\x44\x55\x67"
        # With no mesh IE, this separates the early mesh-BSSID comparison and
        # the word at parsed-info +84 from its preceding byte.
        yield case((vif, eb, 0x80, -53 & 0xffffffff, 6), [
            *base, (pkt, bytes(p_bcn)), (vif + 152, pack("<I", 5)),
            (ic + 116, pack("<I", 1)), (arena + 0x2600, partial_bssid),
            (arena + 0x2624, pack("<I", 0)),
            (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
            (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", 1)),
            (w26.RET_MAP["scan_parse_beacon"], pack("<I", 0)),
        ])
        # Matching BSSID reaches the later no-mesh-IE guard; the sentinel at
        # +83 makes an off-by-one word load observable there.
        yield case((vif, eb, 0x80, -53 & 0xffffffff, 6), [
            *base, (pkt, bytes(p_bcn)), (vif + 152, pack("<I", 5)),
            (bss + 10, b"\x04"), (ic + 116, pack("<I", 1)),
            (arena + 0x2624, pack("<I", 0)), (arena + 0x367c, b"\x00"),
            (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
            (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", 1)),
            (w26.RET_MAP["scan_parse_beacon"], pack("<I", 0)),
        ])
        # A partial parsed BSSID reaches the mesh update before the later
        # equality guard, independently checking both six-byte comparisons.
        yield case((vif, eb, 0x80, -54 & 0xffffffff, 6), [
            *base, (pkt, bytes(p_bcn)), (vif + 152, pack("<I", 5)),
            (bss + 10, b"\x04"), (ic + 116, pack("<I", 1)),
            (arena + 0x2600, partial_bssid),
            (arena + 0x2620, pack("<I", csa_ie)),
            (arena + 0x2624, pack("<I", arena + 0x2650)),
            (csa_ie, bytes([37, 3, 0, 11, 20])),
            (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
            (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", 1)),
            (w26.RET_MAP["scan_parse_beacon"], pack("<I", 0)),
        ])
        # The scan-timeout BSSID compare and the final non-mesh BSSID compare
        # use separate cases so neither is dominated by an earlier guard.
        yield case((vif, eb, 0x80, -55 & 0xffffffff, 6), [
            *base, (pkt, bytes(p_bcn)), (vif + 148, b"\x00"),
            (vif + 152, pack("<I", 5)), (vif + 550, pack("<H", 1)),
            (ic + 116, pack("<I", 0)),
            (arena + 0x2600, partial_bssid), (priv + 4, pack("<I", 2000000)),
            (bss + 32, pack("<I", 0)),
            (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
            (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", 1)),
            (w26.RET_MAP["scan_parse_beacon"], pack("<I", 0xffffffff)),
        ])
        yield case((vif, eb, 0x80, -55 & 0xffffffff, 6), [
            *base, (pkt, bytes(p_bcn)), (vif + 148, b"\x00"),
            (vif + 152, pack("<I", 5)), (ic + 116, pack("<I", 0)),
            (bss + 10, b"\x04"), (arena + 0x2600, partial_bssid),
            (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
            (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", 1)),
            (w26.RET_MAP["scan_parse_beacon"], pack("<I", 0)),
        ])
        # A fifth-bit-only node flag distinguishes the literal 4 in the final
        # owner gate from a mistaken combined mask of 5.
        yield case((vif, eb, 0x80, -56 & 0xffffffff, 6), [
            *base, (pkt, bytes(p_bcn)), (vif + 152, pack("<I", 5)),
            (bss + 10, b"\x01"),
            (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
            (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", 1)),
            (w26.RET_MAP["scan_parse_beacon"], pack("<I", 0)),
        ])
        # The parser may leave optional result fields untouched; the caller's
        # zero-initialization is therefore part of the contract.
        yield case((vif, eb, 0x80, -56 & 0xffffffff, 6), [
            *base, (pkt, bytes(p_bcn)), (vif + 152, pack("<I", 5)),
            (bss + 10, b"\x04"), (ic + 116, pack("<I", 0)),
            (arena + 0x26a4, b"\x01"),
            (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
            (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", 1)),
            (w26.RET_MAP["scan_parse_beacon"], pack("<I", 0)),
        ])
        # The CSA transmitter differs only in its sixth byte.
        p = bytearray(p_bcn)
        p[16:22] = partial_bssid
        yield case((vif, eb, 0x80, -56 & 0xffffffff, 6), [
            *base, (pkt, bytes(p)), (vif + 152, pack("<I", 5)),
            (bss + 10, b"\x04"), (arena + 0x2620, pack("<I", csa_ie)),
            (csa_ie, bytes([37, 3, 0, 11, 20])),
            (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
            (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", 1)),
            (w26.RET_MAP["scan_parse_beacon"], pack("<I", 0)),
        ])

        # Non-PMF deauth reaches the final exact two-byte length check.
        p = bytearray(40)
        p[24:26] = pack("<H", 9)
        yield case((vif, eb, 0xc0, -57 & 0xffffffff, 6), [
            *base, (pkt, bytes(p)), (vif + 152, pack("<I", 5)),
            (eb + 22, pack("<H", 2)), (ic + 516, pack("<H", 0)),
        ])
        # SAE retry uses bit 3 alone, not an adjacent combined mask.
        p = bytearray(40)
        p[1] = 1
        p[24:30] = pack("<HHH", 3, 1, 0)
        yield case((vif, eb, 0xb0, -57 & 0xffffffff, 6), [
            *base, (pkt, bytes(p)), (vif + 152, pack("<I", 2)),
            (bss + 946, pack("<H", 3)), (ic + 519, b"\x01"),
        ])

        # Complete and partial broadcast addresses distinguish both the six-
        # byte action filter and its accidental seven-byte extension.
        for da, prefix in ((b"\xff\xff\xff\xff\xff\xff", b""),
                           (b"\xaa\xbb\xcc\xdd\xee\x02", b"\xff\xff\xff\xff\xff\xff")):
            p = bytearray(48)
            p[4:10], p[24] = da, 127
            writes = [(pkt - 4, prefix)] if prefix else []
            yield case((vif, eb, 0xd0, -58 & 0xffffffff, 6), [
                *base, *writes, (pkt, bytes(p)), (vif + 152, pack("<I", 5)),
                (w26.RET_MAP["get_iav_key"], pack("<I", iav)),
                (w26.RET_MAP["ieee80211_is_action_category_robust"], pack("<I", 0)),
                (w26.RET_MAP["offchan_in_progress"], pack("<I", 0)),
                (w26.RET_MAP["ieee80211_parse_action"], pack("<I", 1)),
            ])
        p = bytearray(40)
        p[4:10] = b"\xff\xff\xff\xff\xff\xfe"
        p[24:26] = pack("<H", 8)
        yield case((vif, eb, 0xa0, -58 & 0xffffffff, 6), [
            *base, (pkt, bytes(p)), (vif + 152, pack("<I", 5)),
        ])
        # Canonical-layout station lifecycle cases for whole-member sequence
        # testing.  Their distinct, realistic RSSIs are stable grammar selectors;
        # the fifth argument remains the ordinary channel/auth context value 6.
        lifecycle_ap = b"\x11\x22\x33\x44\x55\x66"
        lifecycle_sta = b"\xaa\xbb\xcc\xdd\xee\x01"

        # Open-system authentication response: sequence 2 succeeds and drives
        # the real sibling sta_auth_open() from AUTH to ASSOC.
        p = bytearray(40)
        p[4:10], p[10:16], p[16:22] = lifecycle_sta, lifecycle_ap, lifecycle_ap
        p[24:30] = pack("<HHH", 0, 2, 0)
        yield case((vif, eb, 0xb0, -31 & 0xffffffff, 6), [
            *base, (pkt, bytes(p)), (eb + 22, pack("<H", 6)),
            (vif + 152, pack("<I", 2)), (bss + 946, pack("<H", 0)),
            (ic + 508, b"\x01"), (ic + 616, pack("<I", 0)),
            (wpa + 84, pack("<I", 0)),
        ])

        # A non-zero open-authentication status follows the disconnect/INIT path.
        p = bytearray(40)
        p[4:10], p[10:16], p[16:22] = lifecycle_sta, lifecycle_ap, lifecycle_ap
        p[24:30] = pack("<HHH", 0, 2, 7)
        yield case((vif, eb, 0xb0, -32 & 0xffffffff, 6), [
            *base, (pkt, bytes(p)), (eb + 22, pack("<H", 6)),
            (vif + 152, pack("<I", 2)), (bss + 946, pack("<H", 0)),
            (ic + 508, b"\x01"), (ic + 616, pack("<I", 0)),
            (wpa + 84, pack("<I", 0)),
        ])

        # Minimal successful association response.  The Rates IE is required
        # when sta_recv_assoc() is a real sibling rather than the per-body stub.
        p = bytearray(40)
        p[4:10], p[10:16], p[16:22] = lifecycle_sta, lifecycle_ap, lifecycle_ap
        p[24:30] = pack("<HHH", 0x0401, 0, 0xc001)
        p[30:34] = bytes([1, 2, 0x82, 0x84])
        yield case((vif, eb, 0x10, -33 & 0xffffffff, 6), [
            *base, (pkt, bytes(p)), (eb + 22, pack("<H", 10)),
            (vif + 152, pack("<I", 3)), (ic + 616, pack("<I", 0)),
            (wpa + 84, pack("<I", 0)),
            (w26.RET_MAP["sta_recv_assoc"], pack("<I", 0)),
        ])

        # Temporary association refusal with a valid type-3 Timeout Interval IE.
        # A whole-member run arms the comeback timer and remains in ASSOC.
        p = bytearray(40)
        p[4:10], p[10:16], p[16:22] = lifecycle_sta, lifecycle_ap, lifecycle_ap
        p[24:30] = pack("<HHH", 0x0401, 30, 0xc001)
        p[30:37] = bytes([56, 5, 3, 100, 0, 0, 0])
        yield case((vif, eb, 0x10, -34 & 0xffffffff, 6), [
            *base, (pkt, bytes(p)), (eb + 22, pack("<H", 13)),
            (vif + 152, pack("<I", 3)), (bss + 948, b"\x00"),
            (ic + 616, pack("<I", 0)), (wpa + 84, pack("<I", 0)),
            (w26.RET_MAP["sta_recv_assoc"], pack("<I", 0)),
            (w26.RET_MAP["ieee80211_find_ie"], pack("<I", pkt + 30)),
        ])

        # A beacon from the joined AP while RUN reaches the interval clamp and
        # beacon-timer rearm with mesh, scan and CSA disabled.
        p = bytearray(64)
        p[0] = 0x80
        p[4:10], p[10:16], p[16:22] = lifecycle_sta, lifecycle_ap, lifecycle_ap
        yield case((vif, eb, 0x80, -35 & 0xffffffff, 6), [
            *base, (pkt, bytes(p)), (eb + 22, pack("<H", 32)),
            (vif + 148, b"\x00"), (vif + 152, pack("<I", 5)),
            (vif + 550, pack("<H", 6)), (bss + 10, b"\x04"),
            (bss + 40, pack("<H", 100)), (bss + 758, b"\x00"),
            (ic + 116, pack("<I", 0)), (ic + 664, b"\x00"),
            (arena + 0x3400 + 70, b"\x00"), (arena + 0x367c, b"\x00"),
            (arena + 0x36a4, b"\x00"),
            (arena + 0x36a8, pack("<ii", -40, -40)),
            (arena + 0x36b0, b"\x00"),
            (arena + 0x2600, lifecycle_ap),
            (arena + 0x2620, pack("<II", 0, 0)),
            (arena + 0x2628, b"\x06"), (arena + 0x26a4, b"\x00"),
            (w26.RET_MAP["ieee80211_parse_beacon"], pack("<I", 0)),
            (w26.RET_MAP["ieee80211_sta_is_connected"], pack("<I", 1)),
            (w26.RET_MAP["scan_parse_beacon"], pack("<I", 0)),
        ])

        # Ordinary unprotected deauthentication from the joined AP.  Reason 8
        # drives the real sibling state machine from RUN back to INIT.
        p = bytearray(40)
        p[0] = 0xc0
        p[4:10], p[10:16], p[16:22] = lifecycle_sta, lifecycle_ap, lifecycle_ap
        p[24:26] = pack("<H", 8)
        yield case((vif, eb, 0xc0, -36 & 0xffffffff, 6), [
            *base, (pkt, bytes(p)), (eb + 22, pack("<H", 2)),
            (vif + 152, pack("<I", 5)), (ic + 516, pack("<H", 0)),
            (ic + 616, pack("<I", 0)), (bss + 12, pack("<I", 0)),
            (bss + 764, b"\x00"), (wpa + 84, pack("<I", 0)),
        ])
        return
    if name == "ieee80211_sta_new_state":
        vif, bss, bss2, nvs_buf, misc, wpa, wapi, cnx_node = (
            arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1c00,
            arena + 0x1f00, arena + 0x2000 + 0x1000, arena + 0x3100, arena + 0x2600,
        )
        cnx_mgr = arena + 0x2000
        base = [
            *osi_base,
            (ic + 16, pack("<I", vif)), (ic + 436, pack("<I", wpa)), (ic + 628, pack("<I", wapi)),
            (vif + 228, pack("<I", bss)), (vif + 232, pack("<I", bss2)),
            (arena + 0x800, pack("<I", nvs_buf)), (arena + 0x84c, pack("<I", misc)),
            (w26.RET_MAP["wifi_nvs_get"], pack("<I", nvs_buf)),
            (wpa + 16, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_2"])),
            (wapi + 20, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_0"])),
            (wapi + 24, pack("<I", w26.CALLBACK_ADDRS["wpa_cb_3"])),
            (cnx_mgr + 0xfde, b"\x00"),
            (nvs_buf + 4, pack("<I", 4)), (nvs_buf + 8, b"testssid" + bytes(24)),
            (vif + 156, b"\x11\x22\x33\x44\x55\x66"),
            (w26.RET_MAP["mesh_sta_auth_expire_time"], pack("<I", 1500)),
            (w26.RET_MAP["ic_get_ptk_alg"], pack("<I", 3)),
        ]
        # Cover all major state transitions: ->0 (from 0/2/3/5/7), ->2 (from 0/2/3/5), ->3 (from 2/5/7), ->5 (from 2/3/0), ->8 (invalid)
        for ostate, nstate, arg, mesh, root, ic508, ic509, send_d, pend, coex_rc, vif320, cnx_cnt in (
            (0, 8, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0),
            (8, 5, 16, 0, 0, 1, 1, 1, 0, 0, 4, 0),
            (2, 5, 16, 0, 0, 1, 1, 1, 0, 0, 4, 0),
            (3, 5, 0, 0, 0, 7, 11, 1, 0, 1, 1, 0),
            (5, 0, (15 << 8), 0, 0, 3, 5, 1, 1, 1, 1, 0),
            (5, 0, (204 << 8), 0, 0, 3, 5, 1, 0, 0, 5, 1),
            (5, 0, (200 << 8), 0, 0, 1, 5, 1, 0, 0, 5, 0),
            (5, 0, (2 << 8), 0, 0, 1, 5, 1, 0, 0, 5, 0),
            (5, 0, (4 << 8), 0, 0, 1, 5, 1, 0, 0, 5, 0),
            (5, 0, (209 << 8), 0, 0, 1, 5, 1, 0, 0, 5, 0),
            (5, 0, (12 << 8), 0, 0, 1, 5, 1, 0, 0, 5, 0),
            (5, 0, (9 << 8), 0, 0, 1, 5, 1, 0, 0, 5, 0),
            (5, 0, 0, 0, 0, 1, 5, 1, 0, 0, 5, 0),
            (5, 0, (8 << 8) | 192, 0, 0, 1, 5, 1, 0, 0, 5, 0),
            (5, 0, (8 << 8) | 1, 0, 0, 1, 5, 1, 0, 0, 5, 0),
            (3, 0, (17 << 8) | 16, 0, 0, 1, 5, 1, 0, 0, 1, 0),
            (3, 0, (53 << 8) | 16, 0, 0, 1, 5, 1, 0, 0, 2, 0),
            (3, 0, (208 << 8) | 16, 0, 0, 1, 5, 1, 0, 0, 1, 0),
            (3, 0, (99 << 8) | 16, 0, 0, 1, 5, 1, 0, 0, 1, 0),
            (3, 0, (4 << 8), 0, 0, 1, 5, 1, 0, 0, 1, 0),
            (3, 0, (5 << 8), 0, 0, 1, 5, 1, 0, 0, 1, 0),
            (3, 0, (39 << 8), 0, 0, 1, 5, 1, 0, 0, 1, 0),
            (3, 0, 0, 0, 0, 1, 5, 1, 0, 0, 1, 0),
            (3, 0, (105 << 8), 1, 0, 1, 5, 1, 0, 0, 1, 0),
            (3, 0, (99 << 8), 1, 0, 1, 5, 1, 0, 0, 1, 0),
            (3, 0, (99 << 8), 0, 0, 1, 5, 1, 0, 0, 1, 0),
            (2, 0, (202 << 8), 0, 0, 1, 9, 1, 0, 0, 1, 0),
            (2, 0, (2 << 8), 0, 0, 1, 5, 1, 0, 0, 2, 0),
            (2, 0, (5 << 8), 0, 0, 1, 5, 1, 0, 0, 1, 0),
            (2, 0, 0, 0, 0, 1, 5, 1, 0, 0, 1, 0),
            (2, 0, (5 << 8), 1, 0, 1, 5, 1, 0, 0, 1, 0),
            (2, 0, (105 << 8), 1, 0, 1, 5, 1, 0, 0, 1, 0),
            (2, 0, (99 << 8), 1, 0, 1, 5, 1, 0, 0, 1, 0),
            (0, 0, 0, 0, 0, 1, 5, 1, 0, 0, 1, 0),
            (0, 2, 0, 0, 0, 6, 5, 1, 0, 1, 0, 0),
            (2, 2, 176, 1, 0, 1, 5, 0, 0, 0, 1, 0),
            (3, 2, (4 << 8) | 192, 0, 0, 1, 5, 0, 0, 0, 1, 0),
            (5, 2, 176, 0, 0, 1, 5, 0, 0, 0, 1, 0),
            (5, 2, 192, 0, 0, 1, 5, 0, 0, 0, 1, 0),
            (2, 3, 0, 1, 0, 1, 5, 0, 0, 1, 1, 0),
            (5, 3, 0, 0, 0, 1, 5, 0, 0, 0, 1, 0),
            (7, 3, 0, 0, 0, 1, 5, 0, 0, 0, 1, 0),
            # Extra branch coverage cases
            (0, 1, 0, 0, 0, 1, 5, 0, 0, 0, 0, 0),
            (4, 0, 0, 0, 0, 1, 5, 0, 0, 0, 0, 0),
            (5, 0, (15 << 8), 1, 1, 1, 5, 1, 0, 0, 1, 0),
            (5, 0, (8 << 8) | 192, 0, 0, 1, 5, 1, 0, 0, 4, 0),
            (3, 0, (99 << 8), 1, 1, 1, 5, 1, 0, 0, 1, 0),
            (2, 0, (17 << 8), 1, 1, 1, 5, 1, 0, 0, 1, 0),
            (2, 0, 0, 1, 0, 1, 5, 1, 0, 0, 1, 0),
            (2, 0, (6 << 8), 0, 0, 1, 16, 1, 0, 0, 1, 0),
            (2, 0, (6 << 8), 0, 0, 1, 5, 1, 0, 0, 1, 0),
            (3, 2, 1, 1, 1, 1, 5, 0, 0, 0, 1, 0),
            (4, 2, 1, 0, 0, 1, 5, 0, 0, 0, 1, 0),
            (5, 2, 1, 0, 0, 1, 5, 0, 0, 0, 1, 0),
            (1, 2, 0, 0, 0, 1, 5, 0, 0, 0, 1, 0),
            (3, 2, (17 << 8) | 192, 0, 0, 1, 5, 0, 0, 0, 1, 0),
            (3, 2, (1 << 8) | 192, 0, 0, 1, 5, 0, 0, 0, 1, 0),
            (0, 3, 0, 0, 0, 1, 5, 0, 0, 0, 1, 0),
            (2, 3, 0, 1, 1, 1, 5, 0, 0, 0, 1, 0),
            (6, 3, 0, 0, 0, 1, 5, 0, 0, 0, 1, 0),
            (3, 5, 0, 0, 0, 3, 12, 0, 0, 0, 1, 0),
            (3, 5, 0, 0, 0, 3, 5, 0, 0, 0, 1, 0),
        ):
            yield case((ic, nstate, arg), [
                *base, (vif + 152, pack("<I", ostate)), (vif + 320, bytes([vif320])),
                (vif + 148, b"\x01" if ostate == 5 else b"\x00"),
                (ic + 116, pack("<I", mesh)), (arena + 0x367c, bytes([root])),
                (ic + 508, bytes([ic508])), (ic + 509, bytes([ic509])),
                (ic + 516, pack("<H", 0 if (ostate == 5 and arg == ((8 << 8) | 192) and vif320 == 4) else 1)),
                (arena + 0x3650, bytes([send_d])), (nvs_buf + 1181, b"\x01"), (bss + 763, b"\x00"),
                (disc_pend, bytes([pend])), (disc_evt, bytes(range(1, 42))),
                (w26.RET_MAP["osi_coex_cb"], pack("<I", coex_rc)),
                (w26.RET_MAP["ieee80211_send_mgmt"], pack("<I", 0 if (ostate == 5 and arg == (15 << 8) and mesh == 1) else 1)),
                (cnx_mgr + 0xfde, bytes([cnx_cnt])),
                (cnx_mgr + 0xfc8, pack("<I", cnx_node)),
                (cnx_node + 964, b"\x01"),
                (misc + 8, pack("<I", 0)),
            ])
        # Focused mutation controls for ordinary STA state boundaries.
        cnx_node2 = arena + 0x2a00
        # A NULL joined BSS falls back to the broadcast node before AUTH.
        yield case((ic, 2, 0), [
            *base, (vif + 228, pack("<I", 0)), (vif + 152, pack("<I", 0)),
            (arena + 0x3650, b"\x00"), (nvs_buf + 1181, b"\x00"),
        ])
        # Starting the reconnect scan at slot one skips the first eligible BSS.
        yield case((ic, 0, 9 << 8), [
            *base, (vif + 152, pack("<I", 5)), (vif + 148, b"\x01"),
            (arena + 0x3650, b"\x00"), (disc_pend, b"\x00"),
            (ic + 116, pack("<I", 0)), (cnx_mgr + 0xfde, b"\x02"),
            (cnx_mgr + 0xfc8, pack("<II", cnx_node, cnx_node2)),
            (cnx_node + 964, b"\x00"), (cnx_node2 + 964, b"\x01"),
            (misc + 8, pack("<I", 0)),
        ])
        # Deauthentication reason mask: bits zero and sixteen are both set.
        for code in (0, 16):
            yield case((ic, 2, (code << 8) | 192), [
                *base, (vif + 152, pack("<I", 3)),
                (arena + 0x3650, b"\x00"), (misc + 8, pack("<I", 0)),
            ])
        # A received disassociation while RUN uses tag 160, not a neighbor.
        yield case((ic, 2, 160), [
            *base, (vif + 152, pack("<I", 5)), (vif + 148, b"\x01"),
            (arena + 0x3650, b"\x00"), (misc + 8, pack("<I", 0)),
        ])
        # Open/shared authentication completes directly for dot11 modes 1/2.
        yield case((ic, 5, 16), [
            *base, (vif + 152, pack("<I", 2)), (ic + 508, b"\x02"),
            (ic + 509, b"\x05"), (arena + 0x3650, b"\x00"),
        ])
        # Authentication modes beyond the two WAPI modes stop before WAPI callbacks.
        yield case((ic, 5, 0), [
            *base, (vif + 152, pack("<I", 3)), (ic + 508, b"\x03"),
            (ic + 509, b"\x0d"), (arena + 0x3650, b"\x00"),
        ])
        # Cover bss==0, misc[8]!=0, cnx_node[964]==0, nvs[1181]==0, bss[763]==1, vif[148]==0 on 5->2, wapi==0 / wapi[20]==0 / wapi[24]==0
        yield case((ic, 0, 0), [*base, (vif + 228, pack("<I", 0)), (vif + 152, pack("<I", 3))])
        yield case((ic, 0, 0), [*base, (vif + 228, pack("<I", 0)), (vif + 152, pack("<I", 2))])
        yield case((ic, 0, (8 << 8) | 192), [*base, (vif + 152, pack("<I", 5)), (misc + 8, pack("<I", 1)), (cnx_mgr + 0xfde, b"\x02"), (cnx_mgr + 0xfc8, pack("<II", cnx_node, cnx_node)), (cnx_node + 964, b"\x00")])
        yield case((ic, 0, (8 << 8) | 192), [*base, (vif + 152, pack("<I", 5)), (misc + 8, pack("<I", 1)), (cnx_mgr + 0xfde, b"\x02"), (cnx_mgr + 0xfc8, pack("<II", cnx_node, cnx_node)), (cnx_node + 964, b"\x01")])
        yield case((ic, 2, 0), [*base, (vif + 152, pack("<I", 0)), (arena + 0x3650, b"\x01"), (nvs_buf + 1181, b"\x00")])
        yield case((ic, 2, 0), [*base, (vif + 152, pack("<I", 0)), (arena + 0x3650, b"\x01"), (nvs_buf + 1181, b"\x01"), (bss + 763, b"\x01")])
        yield case((ic, 2, 192), [*base, (vif + 152, pack("<I", 5)), (vif + 148, b"\x00"), (misc + 8, pack("<I", 1))])
        yield case((ic, 5, 0), [*base, (vif + 152, pack("<I", 3)), (ic + 508, b"\x07"), (ic + 628, pack("<I", 0))])
        yield case((ic, 5, 0), [*base, (vif + 152, pack("<I", 3)), (ic + 508, b"\x07"), (wapi + 20, pack("<I", 0)), (wapi + 24, pack("<I", 0))])
        return
    return FALLTHROUGH


# Per-slot stubs (verifier-audit-02/labels). wpa_cb_2 stands in four slots of sta_rx_eapol's
# tables and mesh_cb_1 in three of sta_recv_assoc's, with different arities, so neither label
# can be compared against one callee. Every original case is kept as it was (stream identity);
# then each is repeated with the per-slot stubs stored in those slots instead.
SPLIT_SLOTS = {
    "sta_rx_eapol": ("wpa_cb_2", {0x1c00 + 20: "wpa_sta_rx_eapol_cb", 0x1d00: "wpa2_sm_rx_eapol_cb",
                                  0x1e00 + 8: "wps_sm_rx_eapol_cb", 0x1f00: "wapi_rx_eapol_cb"}),
    "sta_recv_assoc": ("mesh_cb_1", {0x3b00 + 4: "mesh_qf_monitor_parent_ie_cb",
                                     0x3b00 + 20: "mesh_qf_parse_ext_assoc_ie_cb",
                                     0x3b00 + 76: "mesh_qf_is_assoc_cb"}),
}


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    if name not in SPLIT_SLOTS:
        return (yield from _cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only))
    import wave26_callbacks as w26
    seen = []

    def recording(args, writes, *rest, **kw):
        seen.append((args, list(writes), rest, kw))
        return case(args, writes, *rest, **kw)
    result = yield from _cases(name, arena, nvs, ic, recording, params, family, base_only, mesh_base_only)
    old, slots = SPLIT_SLOTS[name]
    old_word = pack("<I", w26.CALLBACK_ADDRS[old])
    for args, writes, rest, kw in seen:
        moved = [(addr, pack("<I", w26.CALLBACK_ADDRS[slots[addr - arena]])
                  if bytes(data) == old_word and addr - arena in slots else data) for addr, data in writes]
        if moved != writes:
            yield case(args, moved, *rest, **kw)
    return result
