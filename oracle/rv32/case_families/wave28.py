# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave28', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave28_callbacks as w28
    from cases import IC as ic, NVS_PTR
    nvs = arena + 0x1000
    cnxmgr = arena + 0x2000
    scan_s = arena + 0x3200
    osi_tbl = arena + 0x3900
    base = [
        (NVS_PTR, pack("<I", nvs)),
        (arena + 0x840, pack("<I", osi_tbl)),
        (osi_tbl + 84, pack("<I", w28.CALLBACK_ADDRS["osi_lock_cb"])),
        (osi_tbl + 88, pack("<I", w28.CALLBACK_ADDRS["osi_unlock_cb"])),
        (osi_tbl + 176, pack("<I", w28.CALLBACK_ADDRS["osi_free_cb"])),
        (osi_tbl + 188, pack("<I", w28.CALLBACK_ADDRS["osi_rand16_cb"])),
        (osi_tbl + 224, pack("<I", w28.CALLBACK_ADDRS["osi_timer_arm_cb"])),
        (osi_tbl + 228, pack("<I", w28.CALLBACK_ADDRS["osi_timer_disarm_cb"])),
        (osi_tbl + 232, pack("<I", w28.CALLBACK_ADDRS["osi_timer_done_cb"])),
        (osi_tbl + 236, pack("<I", w28.CALLBACK_ADDRS["osi_timer_setfn_cb"])),
        (osi_tbl + 324, pack("<I", w28.CALLBACK_ADDRS["osi_rand32_cb"])),
        (osi_tbl + 360, pack("<I", w28.CALLBACK_ADDRS["osi_malloc_cb"])),
        (osi_tbl + 372, pack("<I", w28.CALLBACK_ADDRS["osi_zalloc_cb"])),
        (osi_tbl + 400, pack("<I", w28.CALLBACK_ADDRS["osi_coex_cb"])),
    ]
    if name == "esp_mesh_get_tsf_time":
        for v in (0, 0x12345678):
            yield case((), [(w28.RET_MAP["hal_get_tsf_time"], pack("<I", v))])
        return
    if name == "wl_is_ap_no_lr":
        for v in (0, 1, 7):
            yield case((), [(arena + 0x3404, bytes([v]))])
        return
    if name == "wl_clear_ap_no_lr":
        for v in (0, 1):
            yield case((), [(arena + 0x3404, bytes([v]))])
        return
    if name in ("cnx_connect_next_ap_timeout", "cnx_handshake_timeout", "cnx_auth_timeout",
                "cnx_assoc_timeout", "mgd_probe_send_timeout", "cnx_beacon_timeout"):
        yield case((), [])
        return
    if name == "ieee80211_get_nvs_sta_inactive_time":
        for v in (0, 300, 600):
            yield case((), [*base, (nvs + 1190, pack("<H", v))])
        return
    if name == "cnx_sta_connect_led_timer_cb":
        for v in (0, 1, 2, 3):
            yield case((), [(ic + 538, bytes([v]))])
        return
    if name == "cnx_rc_update_age":
        rc = arena + 0x1800
        for mode, cur, val in ((0, 10, 5), (1, 10, 3), (2, 10, 4)):
            yield case((rc, val, mode), [(rc + 169, bytes([cur]))])
        return
    if name == "cnx_csa_fn":
        for arg in (0, arena + 0x1800):
            yield case((arg,), [])
        return
    if name == "update_ic_params_using_bss.part.0":
        yield case((), [(ic + 508, b"\xff" * 16), (ic + 656, b"\xff\xff")])
        return
    if name == "cnx_sta_pm":
        for en, ni in ((0, arena + 0x1800), (1, arena + 0x1800)):
            yield case((en, ni), [])
        return
    if name == "cnx_connect_next_ap_timeout_process":
        # Whole-member sequences run the real cnx_do_handoff -> cnx_choose_rc chain
        # here (per-body grading stubs it). Give it the station world of
        # cnx_do_handoff's own no-candidate cases: OS table, NVS SSID, the STA VAP
        # at g_ic+16, the WPA callbacks and an empty profile password.
        vap, wpa, pwd = arena + 0x1400, arena + 0x1b00, arena + 0x1e00
        yield case((), [
            *base, (ic + 16, pack("<I", vap)), (ic + 116, pack("<I", 0)),
            (ic + 436, pack("<I", wpa)),
            (wpa + 8, pack("<I", w28.CALLBACK_ADDRS["wpa_cb_8"])),
            (wpa + 16, pack("<I", w28.CALLBACK_ADDRS["wpa_cb_16"])),
            (vap + 319, bytes(3)), (nvs + 4, pack("<I", 4) + b"SSID"),
            (pwd, bytes(4)), (w28.RET_MAP["wifi_sta_get_prof_password"], pack("<I", pwd)),
        ])
        return
    if name in ("cnx_auth_timeout_process", "cnx_assoc_timeout_process"):
        yield case((), [])
        return
    if name == "sta_get_beacon_timeout":
        vap = arena + 0x1800
        for has_v, has_bss, state in ((0, 0, 0), (1, 0, 0), (1, 1, 3), (1, 1, 5)):
            yield case((), [
                *base, (nvs + 1190, pack("<H", 600)),
                (ic + 16, pack("<I", vap if has_v else 0)),
                (vap + 228, pack("<I", arena + 0x1900 if has_bss else 0)),
                (vap + 152, pack("<I", state)),
                (vap + 550, pack("<H", 120)),
            ])
        return
    if name == "wifi_softap_staconnected_event_policy":
        for arg, cur in ((1, 0), (0, 7), (2, 4)):
            yield case((arg,), [(arena + 0x340c, bytes([cur]))])
        return
    if name == "wifi_softap_toomany_deny":
        for mode, flag in ((1, 1), (2, 0), (2, 1), (3, 1), (4, 1)):
            yield case((), [*base, (nvs, bytes([mode])), (arena + 0x340c, bytes([flag]))])
        return
    if name == "cnx_csa_cancel_pending_connect":
        for p in (0, arena + 0x1800):
            yield case((), [(arena + 0x3410, pack("<I", p))])
        return
    if name == "cnx_update_bss":
        ni, sp, wh = arena + 0x1800, arena + 0x1a00, arena + 0x1b00
        yield case((ni, sp, wh), [
            (wh + 16, b"\xaa\xbb\xcc\xdd\xee\xff"),
            (sp + 40, pack("<II", arena + 0x1c00, arena + 0x1c40)),
        ])
        return
    if name == "cnx_is_any_node_connected":
        vap = arena + 0x1800
        for has_v, max_c, s0, s1 in (
            (0, 2, 0, 0), (1, 0, 0, 0), (1, 2, 0, 0),
            (1, 2, 0, arena + 0x1c00), (1, 1, arena + 0x1c00, 0),
            (1, 2, 0, 0x01000000),
        ):
            yield case((), [
                *base, (nvs + 1014, bytes([max_c])),
                (ic + 20, pack("<I", vap if has_v else 0)),
                (vap + 240, pack("<II", s0, s1)),
            ])
        return
    if name == "cnx_check_bssid_in_blacklist":
        mac, n1, n2 = arena + 0x1800, arena + 0x1900, arena + 0x1920
        for head, target in (
            (0, b"\x11\x22\x33\x44\x55\x66"),
            (n1, b"\x11\x22\x33\x44\x55\x66"),
            (n1, b"\x11\x22\x33\x44\x55\x67"),
            (n1, b"\xaa\xbb\xcc\xdd\xee\xff"),
            (n1, b"\x99" * 6),
        ):
            yield case((mac,), [
                (mac, target), (cnxmgr + 0xfd8, pack("<I", head)),
                (n1, b"\x11\x22\x33\x44\x55\x66\x00\x00" + pack("<I", n2)),
                (n2, b"\xaa\xbb\xcc\xdd\xee\xff\x00\x00" + pack("<I", 0)),
            ])
        return
    if name == "cnx_traverse_rc_lis_done":
        cb_obj = arena + 0x1800
        for has_cb in (0, 1):
            yield case((1, arena + 0x1900), [
                (cnxmgr + 0xfdf, b"\x05"),
                (arena + 0x3400, pack("<I", cb_obj if has_cb else 0)),
                (cb_obj, pack("<I", w28.CALLBACK_ADDRS["probe_rc_cb"])),
            ])
        return
    if name == "cnx_stop_obss_scan":
        vap = arena + 0x1800
        for has_bss in (0, 1):
            yield case((), [
                *base, (ic + 16, pack("<I", vap)),
                (vap + 228, pack("<I", arena + 0x1a00 if has_bss else 0)),
            ])
        return
    if name == "cnx_sta_pm.part.0":
        ni = arena + 0x1800
        yield case((ni,), [
            (ni + 4, b"\x11\x22\x33\x44\x55\x66"),
            (ni + 24, pack("<III", 0x11111111, 0x22222222, 0x33333333)),
            (ni + 38, pack("<HH", 0xc007, 100)),
            (ni + 818, pack("<H", 50)),
        ])
        return
    if name == "cnx_is_any_node_connecting":
        vap, n1, n2 = arena + 0x1800, arena + 0x1c00, arena + 0x1c40
        for has_v, max_c, f1, f2, idx11 in (
            (0, 0, 0, 0, 0), (1, 0, 0, 0, 0), (1, 1, 0, 0, 0),
            (1, 2, 1, 0, 0), (1, 12, 1, 1, 1), (1, 12, 1, 0, 1),
        ):
            yield case((), [
                *base, (nvs + 1014, bytes([max_c])),
                (ic + 20, pack("<I", vap if has_v else 0)),
                (vap + 240, b"\x00" * 40),
                (vap + 240 + 10 * 4 + 280, b"\x00" * 16),
                (vap + 240, pack("<II", n1, n2 if not idx11 and max_c > 1 else 0)),
                (vap + 240 + 10 * 4 + 280, pack("<I", n2 if idx11 else 0)),
                (n1 + 12, pack("<I", f1)), (n2 + 12, pack("<I", f2)),
            ])
        return
    if name == "cnx_cal_rc_util":
        rc = arena + 0x1800
        for flags, r164, r165, r167, r170 in (
            (0x0, 5, 1, 3, 1), (0x2, 5, 1, 3, 1), (0x1, 5, 1, 3, 1),
            (0x3, 5, 1, 3, 1), (0x7, 5, 0, 3, 1), (0x7, 0, 1, 0, 1),
            (0xf, 5, 1, 3, 0), (0xf, 5, 1, 3, 1),
        ):
            yield case((rc,), [
                (cnxmgr + 0xfdd, bytes([flags])),
                (rc + 164, pack("<bbb", r164, r165, 0)),
                (rc + 167, pack("<b", r167)), (rc + 170, bytes([r170])),
            ])
        return
    if name == "cnx_rc_update_state_metric":
        rc, rc2 = arena + 0x1800, arena + 0x1900
        for mode, cur, val, is_cur in (
            (0, 5, -2, 0), (0, 5, 20, 1), (0, 5, 12, 0),
            (0, 5, 127, 0), (0, 5, 128, 0),
            (1, 3, -3, 0), (1, 3, -3, 1), (1, 3, 2, 0), (2, 5, 1, 0),
        ):
            yield case((rc, val, mode), [
                (rc + 167, pack("<b", cur)),
                (cnxmgr + 0xfe0, pack("<I", rc if is_cur else rc2)),
            ])
        return
    if name == "ieee80211_cnx_attach":
        yield case((), [(cnxmgr, b"\xaa" * 16)])
        return
    if name == "cnx_get_next_rc":
        rc0, rc1, ci = arena + 0x1800, arena + 0x1900, arena + 0x1a00
        for idx, cnt, ci8 in ((0, 0, 0), (0, 2, 0), (0, 2, 1), (0, 2, 0x200)):
            yield case((), [
                (cnxmgr + 0xfde, bytes([cnt, idx])),
                (cnxmgr + 0xfc8, pack("<II", rc0, rc1)),
                (rc0 + 171, b"\x06"), (rc1 + 171, b"\x0b"),
                (ci + 8, pack("<I", ci8)),
                (w28.RET_MAP["chm_get_chan_info"], pack("<I", ci)),
            ])
        return
    if name == "cnx_handshake_timeout_process":
        wpa2 = arena + 0x1800
        for ic576, has_w, has_fn in ((0, 0, 0), (1, 0, 0), (1, 1, 0), (1, 1, 1)):
            yield case((), [
                (ic + 576, pack("<I", ic576)),
                (ic + 440, pack("<I", wpa2 if has_w else 0)),
                (wpa2 + 16, pack("<I", w28.CALLBACK_ADDRS["wpa2_cb_0"] if has_fn else 0)),
            ])
        return
    if name == "cnx_rc_search":
        mac, rc0, rc1 = arena + 0x1800, arena + 0x1900, arena + 0x1a00
        for cnt, p0, p1, target in (
            (0, 0, 0, b"\x11\x22\x33\x44\x55\x66"),
            (2, 0, rc1, b"\xaa\xbb\xcc\xdd\xee\xff"),
            (2, rc0, rc1, b"\xaa\xbb\xcc\xdd\xee\xfe"),
            (2, rc0, rc1, b"\xaa\xbb\xcc\xdd\xee\xff"),
            (2, rc0, rc1, b"\x99" * 6),
        ):
            yield case((mac,), [
                (mac, target), (cnxmgr + 0xfde, bytes([cnt])),
                (cnxmgr + 0xfc8, pack("<II", p0, p1)),
                (rc0 + 4, b"\xaa\xbb\xcc\xdd\xee\xfe"),
                (rc1 + 4, b"\xaa\xbb\xcc\xdd\xee\xff"),
            ])
        return
    if name == "cnx_rc_update_rssi":
        rc = arena + 0x1800
        for mode, r164, r165, rssi in (
            (1, 0, 0, -50), (1, -60, 0, -40), (1, -60, 4, -40),
            (0, 0, 0, -55), (0, -60, 0, -45),
            (1, 10, 0, 20), (0, 10, 5, 20),
        ):
            yield case((rc, rssi & 0xff, mode), [(rc + 164, pack("<bb", r164, r165))])
        return
    if name == "_cnx_start_connect_without_scan":
        vap = arena + 0x1800
        yield case((), [
            (ic + 16, pack("<I", vap)), (vap + 164, pack("<I", 0xff)), (vap + 320, b"\x00"),
            (cnxmgr, pack("<I", 2)), (scan_s + 68, b"\x00"),
        ])
        return
    if name == "sta_reset_beacon_timeout":
        vap, bss = arena + 0x1800, arena + 0x1a00
        for has_v, has_b, st, pcnt in ((0, 0, 0, 0), (1, 0, 5, 0), (1, 1, 3, 0), (1, 1, 5, 1), (1, 1, 5, 0)):
            yield case((), [
                *base, (ic + 16, pack("<I", vap if has_v else 0)),
                (vap + 228, pack("<I", bss if has_b else 0)),
                (vap + 152, pack("<I", st)), (vap + 148, bytes([pcnt])),
                (vap + 550, pack("<H", 6)),
            ])
        return
    if name == "cnx_probe_rc_tx_cb":
        eb, tx_rc, buf, hdr, rc, nxt = arena + 0x1800, arena + 0x1900, arena + 0x1940, arena + 0x1980, arena + 0x1a00, arena + 0x1b00
        for w0, found, st19, has_nxt in (
            (0, 0, 0, 0), (1, 0, 0, 0), (0x40000, rc, 1, nxt),
            (0, rc, 0, 0), (0x40000, rc, 2, nxt),
        ):
            yield case((eb,), [
                (eb + 4, pack("<I", buf)), (eb + 44, pack("<I", tx_rc)),
                (buf + 4, pack("<I", hdr)), (tx_rc, pack("<I", w0)), (tx_rc + 19, bytes([st19])),
                (w28.RET_MAP["cnx_rc_search"], pack("<I", found)),
                (w28.RET_MAP["cnx_get_next_rc"], pack("<I", has_nxt)),
            ])
        return
    if name == "cnx_can_do_obss_scan":
        vap, bss = arena + 0x1800, arena + 0x1a00
        for ic572, has_v, st, has_b in ((0, 1, 5, 1), (1, 0, 5, 1), (1, 1, 3, 1), (1, 1, 5, 0), (1, 1, 5, 1)):
            yield case((), [
                (ic + 572, pack("<I", ic572)), (ic + 16, pack("<I", vap if has_v else 0)),
                (vap + 152, pack("<I", st)), (vap + 228, pack("<I", bss if has_b else 0)),
            ])
        return
    if name == "cnx_obss_scan_timeout":
        vap, bss = arena + 0x1800, arena + 0x1a00
        for has_v, st, has_b in ((0, 5, 1), (1, 3, 1), (1, 5, 0), (1, 5, 1)):
            yield case((), [
                (ic + 16, pack("<I", vap if has_v else 0)),
                (vap + 152, pack("<I", st)), (vap + 228, pack("<I", bss if has_b else 0)),
            ])
        return
    if name == "cnx_node_is_existing":
        vap, n0, n1, n2 = arena + 0x1800, arena + 0x1bc0, arena + 0x1c00, arena + 0x1c40
        for max_c, target, at11 in ((0, n1, 0), (2, n1, 0), (2, n2, 0), (12, n2, 1), (12, arena + 0x1d00, 1)):
            yield case((target,), [
                *base, (ic + 20, pack("<I", vap)), (nvs + 1014, bytes([max_c])),
                (vap + 236, b"\x00" * 44), (vap + 560, b"\x00" * 16),
                (vap + 240, pack("<I", n1)), (vap + 560, pack("<I", n2 if at11 else 0)),
            ])
        # The client scan includes its configured last slot, but never slot 0
        # (the SoftAP's own broadcast/BSS node).
        yield case((n2,), [
            *base, (ic + 20, pack("<I", vap)), (nvs + 1014, b"\x02"),
            (vap + 236, b"\x00" * 44), (vap + 560, b"\x00" * 16),
            (vap + 240, pack("<II", n1, n2)),
        ])
        yield case((n0,), [
            *base, (ic + 20, pack("<I", vap)), (nvs + 1014, b"\x01"),
            (vap + 236, b"\x00" * 44), (vap + 560, b"\x00" * 16),
            (vap + 236, pack("<II", n0, n1)),
        ])
        return
    if name == "cnx_probe_rc":
        rc, chp = arena + 0x1800, arena + 0x1900
        for rc_ch, cur_ch in ((6, 11), (6, 6)):
            yield case((rc,), [
                *base, (rc + 171, bytes([rc_ch])), (rc + 4, b"\x11\x22\x33\x44\x55\x66"),
                (chp, bytes([cur_ch])), (nvs + 4, pack("<I", 4) + b"TEST"),
                (w28.RET_MAP["chm_get_current_channel"], pack("<I", chp)),
            ])
        return
    if name == "cnx_start_handoff_cb":
        for a1, ho_ret, mesh in ((0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 0, 1)):
            yield case((0, a1), [
                (ic + 116, pack("<I", mesh)),
                (w28.RET_MAP["cnx_do_handoff"], pack("<I", ho_ret)),
            ])
        return
    if name == "cnx_clear_blacklist":
        n1, n2, rc1 = arena + 0x1800, arena + 0x1840, arena + 0x1900
        for has_bl, bl_cnt, rc_cnt, rc_slots in (
            (0, 0, 0, (0, rc1)), (1, 1, 2, (0, rc1)),
            (0, 0, 1, (rc1, 0)),
        ):
            yield case((), [
                *base, (cnxmgr + 0xfd8, pack("<I", n1 if has_bl else 0)),
                (cnxmgr + 0xfdc, bytes([bl_cnt])), (cnxmgr + 0xfde, bytes([rc_cnt])),
                (n1 + 8, pack("<I", n2)), (n2 + 8, pack("<I", 0)),
                (cnxmgr + 0xfc8, pack("<II", *rc_slots)), (rc1 + 964, b"\x01"),
            ])
        return
    if name == "cnx_validate_owe_bss":
        bss = arena + 0x1800
        for en, w812, h816, b973, qret in (
            (0, 0, 0, 0, 0), (1, 0, 0, 0, 0), (1, 1, 0, 0, 0),
            (1, 0, 1, 1, 0), (1, 0, 1, 1, 1),
            (1, 0, 0x100, 1, 0), (1, 0x44332211, 0x6655, 0, 0),
        ):
            yield case((bss,), [
                *base, (nvs + 1045, bytes([en])),
                (bss + 4, b"\x11\x22\x33\x44\x55\x66"),
                (bss + 812, pack("<IH", w812, h816)), (bss + 973, bytes([b973])),
                (w28.RET_MAP["check_bss_queue"], pack("<I", qret)),
            ])
        return
    if name == "cnx_add_rc":
        rc0, rc1, rc2, rcn = arena + 0x1800, arena + 0x18c0, arena + 0x1980, arena + 0x1a40
        for cnt, chs, nch in (
            (4, (1, 6, 11), 6), (0, (), 6), (1, (1,), 6),
            (2, (6, 11), 6), (2, (1, 11), 6), (3, (1, 6, 11), 6),
        ):
            writes = [(cnxmgr + 0xfde, bytes([cnt])), (rcn + 171, bytes([nch]))]
            for i, (p, ch) in enumerate(zip((rc0, rc1, rc2), chs)):
                writes.append((cnxmgr + 0xfc8 + i * 4, pack("<I", p)))
                writes.append((p + 171, bytes([ch])))
            yield case((rcn,), writes)
        return
    if name == "cnx_remove_from_blacklist":
        mac, n1, n2 = arena + 0x1800, arena + 0x1840, arena + 0x1880
        m1, m2, m3 = b"\x11\x22\x33\x44\x55\x66", b"\xaa\xbb\xcc\xdd\xee\xff", b"\x11\x22\x33\x44\x55\x67"
        for head, target in ((0, m1), (n1, m1), (n1, m2), (n1, m3)):
            yield case((mac,), [
                *base, (mac, target), (cnxmgr + 0xfd8, pack("<I", head)), (cnxmgr + 0xfdc, b"\x02"),
                (n1, m1 + b"\x00\x00" + pack("<I", n2)), (n2, m2 + b"\x00\x00" + pack("<I", 0)),
            ])
        return
    if name == "cnx_connect_next_ap":
        vap = arena + 0x1800
        for mesh, root, cnt in ((1, 0, 2), (1, 1, 0), (0, 0, 0), (0, 0, 2), (1, 1, 2)):
            yield case((), [
                *base, (ic + 16, pack("<I", vap)), (ic + 116, pack("<I", mesh)),
                (arena + 0x367c, bytes([root])), (cnxmgr + 0xfde, bytes([cnt])),
                (vap + 320, b"\x00"),
            ])
        return
    if name == "cnx_node_search":
        vap, mac, n0, n2, n11 = (
            arena + 0x1800, arena + 0x1b00, arena + 0x1c00,
            arena + 0x1c40, arena + 0x1c80,
        )
        m_bc = b"\x01\x22\x33\x44\x55\x66"
        m0 = b"\x02\x22\x33\x44\x55\x66"
        m2 = b"\x04\x33\x44\x55\x66\x77"
        m11 = b"\x04\xaa\xbb\xcc\xdd\xee"
        m_no = b"\x02\x22\x33\x44\x55\x67"
        for target, max_c in ((m_bc, 2), (m0, 2), (m11, 12), (m_no, 12)):
            yield case((mac,), [
                *base, (ic + 20, pack("<I", vap)), (nvs + 1014, bytes([max_c])),
                (mac, target), (vap + 236, b"\x00" * 44), (vap + 560, b"\x00" * 16),
                (vap + 236, pack("<I", n0)), (vap + 560, pack("<I", n11)),
                (n0 + 4, m0), (n11 + 4, m11),
            ])
        yield case((mac,), [
            *base, (ic + 20, pack("<I", vap)), (nvs + 1014, b"\x02"),
            (mac, m2), (vap + 236, b"\x00" * 44),
            (vap + 560, b"\x00" * 16),
            (vap + 244, pack("<I", n2)), (n2 + 4, m2),
        ])
        return
    if name == "cnx_do_handoff_internal":
        mac, rc = arena + 0x1800, arena + 0x1900
        for found, cret in ((0, 0), (rc, 0), (rc, 1), (rc, 2)):
            yield case((mac,), [
                (mac, b"\x11\x22\x33\x44\x55\x66"), (rc + 4, b"\xaa\xbb\xcc\xdd\xee\xff"),
                (cnxmgr, pack("<I", 0x1f)), (cnxmgr + 0xfec, pack("<I", 1)),
                (w28.RET_MAP["cnx_rc_search"], pack("<I", found)),
                (w28.RET_MAP["cnx_connect_to_bss"], pack("<I", cret)),
            ])
        return
    if name == "cnx_obss_scan":
        for can, sret in ((0, 0), (1, 0), (1, 1)):
            yield case((), [
                (w28.RET_MAP["cnx_can_do_obss_scan"], pack("<I", can)),
                (w28.RET_MAP["scan_start"], pack("<I", sret)),
            ])
        return
    if name == "cnx_remove_rc_except":
        rc0, rc1 = arena + 0x1400, arena + 0x1800
        for csa_p, ptr824 in ((0, 0), (rc0, 0), (rc1, arena + 0x1c00)):
            yield case((rc0,), [
                *base, (arena + 0x3410, pack("<I", csa_p)),
                (cnxmgr + 0xfde, b"\x02"), (cnxmgr + 0xfc8, pack("<II", rc0, rc1)),
                (rc0 + 4, b"\x11\x22\x33\x44\x55\x66"), (rc1 + 824, pack("<I", ptr824)),
            ])
        yield case((rc1,), [
            *base, (arena + 0x3410, pack("<I", rc0)),
            (cnxmgr + 0xfde, b"\x02"), (cnxmgr + 0xfc8, pack("<II", rc0, rc1)),
            (rc0 + 4, b"\x11\x22\x33\x44\x55\x66"),
            (rc1 + 4, b"\xaa\xbb\xcc\xdd\xee\xff"),
        ])
        return
    if name == "send_ap_probe":
        vap, bss = arena + 0x1800, arena + 0x1a00
        for has_b, pcnt, pret in ((0, 0, 0), (1, 1, 0), (1, 1, 1), (1, 2, 0), (1, 3, 0)):
            yield case((), [
                *base, (ic + 16, pack("<I", vap)), (vap + 228, pack("<I", bss if has_b else 0)),
                (vap + 148, bytes([pcnt])), (bss + 4, b"\xaa\xbb\xcc\xdd\xee\xff"),
                (nvs + 4, pack("<I", 4) + b"SSID"),
                (w28.RET_MAP["ieee80211_send_probereq"], pack("<I", pret)),
            ])
        return
    if name == "cnx_beacon_timeout_process":
        vap = arena + 0x1800
        for pcnt, mesh, root, mps, pm_op in (
            (1, 0, 0, 0, 0), (0, 0, 0, 0, 0), (0, 1, 1, 1, 1),
            (0, 1, 0, 0, 1), (0, 1, 0, 1, 0), (0, 1, 0, 1, 1),
        ):
            yield case((), [
                *base, (ic + 16, pack("<I", vap)), (vap + 148, bytes([pcnt])),
                (ic + 116, pack("<I", mesh)), (arena + 0x367c, bytes([root])),
                (arena + 0x3be8, pack("<I", mps)),
                (w28.RET_MAP["pm_is_open"], pack("<I", pm_op)),
            ])
        return
    if name == "cnx_remove_all_rc":
        rc0, rc1 = arena + 0x1400, arena + 0x1800
        for csa_p, cnt in ((0, 0), (rc0, 2)):
            yield case((), [
                *base, (arena + 0x3410, pack("<I", csa_p)),
                (cnxmgr + 0xfde, bytes([cnt])), (cnxmgr + 0xfc8, pack("<II", rc0, rc1)),
                (rc0 + 824, pack("<I", arena + 0x1c00)), (rc0 + 952, pack("<II", arena + 0x1c20, arena + 0x1c40)),
                (rc1 + 824, pack("<I", 0)), (rc1 + 952, pack("<II", 0, 0)),
            ])
        return
    if name == "cnx_start_obss_scan":
        vap, bss = arena + 0x1800, arena + 0x1a00
        for can, b703, b704 in ((0, 0, 0), (1, 0, 0), (1, 0x10, 0x01)):
            yield case((), [
                *base, (ic + 16, pack("<I", vap)), (vap + 228, pack("<I", bss)),
                (bss + 703, bytes([b703, b704])),
                (w28.RET_MAP["cnx_can_do_obss_scan"], pack("<I", can)),
            ])
        return
    if name == "ic_set_sta":
        ni, vap = arena + 0x1800, arena + 0x1c00
        for a0, has_ni, has_v, v312, ic486 in (
            (1, 0, 0, 0, 0), (1, 1, 0, 0, 0), (1, 1, 1, 0, 0),
            (1, 1, 1, 1, 0), (0, 1, 1, 1, 0), (0, 1, 1, 1, 3),
        ):
            yield case((a0, ni if has_ni else 0), [
                *base, (arena + 0x3608, pack("<I", arena + 0x1e00)),
                (ni, pack("<I", vap if has_v else 0)), (ni + 38, pack("<H", 0xc005)),
                (ni + 164, pack("<b", -50)), (ni + 350, b"\x02"),
                (ni + 751, b"\x01"), (ni + 755, b"\x03"),
                (vap + 312, pack("<I", v312)), (ic + 486, bytes([ic486])),
                (w28.RET_MAP["ieee80211_phy_type_get"], pack("<I", 4)),
            ])
        for rssi in (0x7f, 0x80):
            yield case((1, ni), [
                *base, (arena + 0x3608, pack("<I", arena + 0x1e00)),
                (ni, pack("<I", vap)), (ni + 38, pack("<H", 0xc005)),
                (ni + 164, bytes([rssi])), (ni + 350, b"\x02"),
                (ni + 751, b"\x01"), (ni + 755, b"\x03"),
                (vap + 312, pack("<I", 1)), (ic + 486, b"\x00"),
                (w28.RET_MAP["ieee80211_phy_type_get"], pack("<I", 4)),
            ])
        return
    if name == "cnx_add_to_blacklist":
        mac, n_new, n_old = arena + 0x1800, arena + 0x1840, arena + 0x1880
        for mret, head, in_bl in ((0, 0, 0), (n_new, 0, 0), (n_new, n_old, 0), (n_new, n_old, 1)):
            yield case((mac,), [
                *base, (mac, b"\x11\x22\x33\x44\x55\x66"),
                (cnxmgr + 0xfd8, pack("<I", head)), (cnxmgr + 0xfdc, b"\x01"),
                (w28.RET_MAP["osi_malloc_cb"], pack("<I", mret)),
                (w28.RET_MAP["cnx_check_bssid_in_blacklist"], pack("<I", in_bl)),
            ])
        return
    if name == "cnx_bss_init":
        bss, vap = arena + 0x1800, arena + 0x1c00
        for has_b, mc97, mesh, last_seq in ((0, 0, 0, 0), (1, 0, 0, 0), (1, 1, 0, 0x123), (1, 1, 1, 0xf00)):
            yield case((bss if has_b else 0, vap), [
                *base, (arena + 0x3740 + 97, bytes([mc97])), (ic + 116, pack("<I", mesh)),
                (arena + 0x340e, pack("<H", last_seq)), (nvs + 1140, b"\x07"),
                (w28.RET_MAP["osi_rand16_cb"], pack("<I", 0x12345)),
                (w28.RET_MAP["osi_rand32_cb"], pack("<I", 0x54321)),
            ])
        return
    if name == "cnx_node_alloc":
        vap, mac, node, occ = arena + 0x1400, arena + 0x1780, arena + 0x1800, arena + 0x1c00
        for max_c, fill_count, zret, has_key in (
            (0, 0, node, 0), (2, 0, 0, 0), (2, 0, node, 0),
            (2, 0, node, 1), (2, 1, node, 0), (12, 10, node, 0),
        ):
            writes = [
                *base, (ic + 20, pack("<I", vap)), (nvs + 1014, bytes([max_c])),
                (mac, b"\x11\x22\x33\x44\x55\x66"), (vap + 280, pack("<I", 1)),
                (vap + 236, b"\x00" * 44), (vap + 560, b"\x00" * 16),
                (ic + 352, pack("<I", arena + 0x1d00 if has_key else 0)),
                (ic + 392, pack("<I", 0)),
                (w28.RET_MAP["osi_zalloc_cb"], pack("<I", zret)),
            ]
            if fill_count:
                writes.append((vap + 240, pack("<I", occ) * fill_count))
            yield case((mac,), writes)
        return
    if name == "cnx_remove_rc":
        rc0, rc1, rc2 = arena + 0x1400, arena + 0x1800, arena + 0x1c00
        for target, csa_p, cnt, p_fields in (
            (rc0, 0, 0, 0), (rc0, rc0, 2, 1), (rc1, rc0, 2, 0), (rc2, 0, 2, 0),
        ):
            writes = [
                *base, (arena + 0x3410, pack("<I", csa_p)),
                (cnxmgr + 0xfde, bytes([cnt])), (cnxmgr + 0xfc8, pack("<II", rc0, rc1)),
                (target + 4, b"\x11\x22\x33\x44\x55\x66"),
                (rc0 + 824, pack("<I", arena + 0x1d00 if p_fields else 0)),
                (rc0 + 952, pack("<II", arena + 0x1d20 if p_fields else 0, arena + 0x1d40 if p_fields else 0)),
                (rc1 + 824, pack("<I", 0)), (rc1 + 952, pack("<II", 0, 0)),
            ]
            yield case((target,), writes)
        high_rc = 0x3fc01800
        yield case((rc0,), [
            *base, (arena + 0x3410, pack("<I", 0)),
            (cnxmgr + 0xfde, b"\x02"),
            (cnxmgr + 0xfc8, pack("<II", rc0, high_rc)),
            (rc0 + 4, b"\x11\x22\x33\x44\x55\x66"),
            (rc0 + 824, pack("<I", 0)), (rc0 + 952, pack("<II", 0, 0)),
        ])
        return
    if name == "cnx_csa_fn_process":
        sv, av, bss, cbss = arena + 0x1800, arena + 0x1a00, arena + 0x1c00, arena + 0x1d00
        for has_sv, has_b, has_av, av321, has_csa, cret, mesh, n0, sret, comret in (
            (0, 0, 0, 0, 0, 0, 0, 1, 0, 0),
            (1, 0, 1, 0, 1, 0, 1, 1, 0, 0),
            (1, 1, 1, 1, 1, 1, 1, 3, 1, 0),
            (1, 1, 1, 1, 0, 0, 1, 3, 0, 0),
            (1, 1, 1, 1, 0, 0, 1, 3, 0, 1),
        ):
            yield case((), [
                *base, (ic + 16, pack("<I", sv if has_sv else 0)),
                (ic + 20, pack("<I", av if has_av else 0)),
                (ic + 116, pack("<I", mesh)), (ic + 484, bytes([6, 1, 0, 1])),
                (ic + 532, bytes([0, 0])),
                (sv + 228, pack("<I", bss if has_b else 0)), (av + 321, bytes([av321, 11, 2])),
                (arena + 0x3410, pack("<I", cbss if has_csa else 0)),
                (nvs, bytes([n0])),
                (w28.RET_MAP["cnx_connect_to_bss"], pack("<I", cret)),
                (w28.RET_MAP["wifi_nvs_get"], pack("<I", nvs)),
                (w28.RET_MAP["wifi_nvs_set"], pack("<I", sret)),
                (w28.RET_MAP["wifi_nvs_commit"], pack("<I", comret)),
            ])
        return
    if name == "mgd_probe_send_timeout_process":
        vap = arena + 0x1800
        for pcnt, s70 in ((0, 0), (2, 0), (4, 0), (5, 0), (5, 1)):
            yield case((), [
                *base, (ic + 16, pack("<I", vap)), (vap + 148, bytes([pcnt])),
                (vap + 550, pack("<H", 6)), (vap + 320, b"\x02"),
                (scan_s + 70, bytes([s70])),
            ])
        return
    if name == "ieee80211_max_bandwidth_negotiation_process":
        ni, vap, vap2 = arena + 0x1800, arena + 0x1a00, arena + 0x1c00
        for ni_v, ch, n1193, n1194, v324, v40, n157, n1183, ic670, ic671 in (
            (vap2, 6, 0, 0, 0, 0, 0, 0, 0, 0),
            (vap, 6, 1, 0, 0x80000, 1, 0, 0, 0, 0),
            (vap, 6, 1, 0, 0x9080000, 0, 1, 0, 2, 0),
            (vap, 6, 1, 0, 0x80000, 0, 1, 0, 1, 0),
            (vap, 6, 1, 0, 0, 0, 0, 0, 0, 0),
            (vap, 6, 0, 0, 0, 0, 1, 0, 2, 0),
            (vap, 6, 0, 0, 0, 0, 1, 0, 0, 0),
            (vap, 14, 1, 0, 0x80000, 1, 0, 0, 0, 1),
            (vap, 15, 0, 1, 0x80000, 1, 0, 0, 1, 0),
            (vap, 36, 0, 1, 0x80000, 1, 0, 0, 0, 0),
            (vap, 36, 0, 1, 0x9080000, 0, 0, 1, 0, 2),
            (vap, 36, 0, 1, 0x80000, 0, 0, 1, 0, 1),
            (vap, 36, 0, 1, 0, 0, 0, 0, 0, 0),
            (vap, 36, 0, 0, 0, 0, 0, 0, 0, 0),
        ):
            yield case((ni,), [
                *base, (ic + 16, pack("<I", vap)), (ni, pack("<I", ni_v)),
                (ni + 171, bytes([ch])), (vap + 324, pack("<I", v324)),
                (nvs + 157, bytes([n157])), (nvs + 1183, bytes([n1183])),
                (nvs + 1193, bytes([n1193, n1194])),
                (ic + 670, bytes([ic670, ic671])),
                (w28.RET_MAP["ieee80211_is_40mhz_valid_bw"], pack("<I", v40)),
            ])
        return
    if name == "cnx_obss_scan_done_cb":
        # Value audit (hook-audit2): the getmgtframe stub stores frm = arena+0x1e00; retail stores
        # eb->desc->buf + 24 (the headroom this caller passes), so the returned eb's descriptor
        # points 24 bytes below it.
        vap, bss, eb, desc = arena + 0x1800, arena + 0x1a00, arena + 0x1d00, arena + 0x1d80
        for can, b736, b740, mret in (
            (0, 0, 0, 0), (1, 0, 0, 0), (1, 0, 1, 0),
            (1, 0x15, 0, 0), (1, 0x15, 1, eb), (1, 0x80000000, 0, eb),
        ):
            yield case((), [
                *base, (ic + 16, pack("<I", vap)), (vap + 228, pack("<I", bss)),
                (bss + 736, pack("<II", b736, b740)),
                (eb + 4, pack("<I", desc)), (desc + 4, pack("<I", arena + 0x1e00 - 24)),
                (w28.RET_MAP["cnx_can_do_obss_scan"], pack("<I", can)),
                (w28.RET_MAP["ieee80211_getmgtframe"], pack("<I", mret)),
            ])
        return
    if name == "cnx_owe_resync_data":
        bss, owe, n1, n2 = arena + 0x1400, arena + 0x1800, arena + 0x1900, arena + 0x1980
        m1, m2 = b"\x11\x22\x33\x44\x55\x66", b"\xaa\xbb\xcc\xdd\xee\xff"
        for slen, head, n2len in (
            (0, 0, 0), (4, 0, 0), (40, n1, 40), (5, n1, 6),
            (33, n1, 5), (5, n1, 33),
        ):
            yield case((bss,), [
                *base, (arena + 0x3608, pack("<I", arena + 0x1e00)),
                (w28.RET_MAP["sta_get_owe_data"], pack("<I", owe)),
                (bss + 4, b"\x01\x02\x03\x04\x05\x06"), (bss + 171, b"\x06"),
                (bss + 812, m2), (bss + 973, bytes([slen])), (bss + 974, b"A" * 34),
                (ic + 304, pack("<I", head)),
                (n1, pack("<I", n2) + m1),
                (n2, pack("<I", 0) + m2 + b"B" * 32 + bytes([n2len, 11])),
            ])
        near_m2 = m2[:5] + b"\x7e"
        yield case((bss,), [
            *base, (arena + 0x3608, pack("<I", arena + 0x1e00)),
            (w28.RET_MAP["sta_get_owe_data"], pack("<I", owe)),
            (bss + 4, b"\x01\x02\x03\x04\x05\x06"), (bss + 171, b"\x06"),
            (bss + 812, m2), (bss + 973, b"\x05"), (bss + 974, b"A" * 34),
            (ic + 304, pack("<I", n1)),
            (n1, pack("<I", n2) + near_m2 + b"C" * 32 + bytes([4, 3])),
            (n2, pack("<I", 0) + m2 + b"B" * 32 + bytes([6, 11])),
        ])
        return
    if name == "cnx_connect_op":
        bss, rcp, wapi = arena + 0x1800, arena + 0x1a00, arena + 0x1b00
        for a1, ic509, ic510, has_w, w16, has_p, p4, p8, mff0 in (
            (1, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 1, 7, 0, 0, 0, 0, 0, 0),
            (0, 1, 8, 0, 0, 1, 0, 0, 0),
            (0, 1, 2, 0, 0, 1, 1, 0, 0),
            (0, 5, 2, 0, 0, 1, 0, 1, 1),
            (0, 5, 2, 0, 0, 1, 0, 0x100, 1),
            (0, 5, 2, 1, 0, 0, 0, 0, 0),
            (0, 5, 2, 1, 1, 0, 0, 0, 0),
        ):
            yield case((bss, a1), [
                *base, (ic + 509, bytes([ic509, ic510])),
                (ic + 628, pack("<I", wapi if has_w else 0)),
                (wapi + 16, pack("<I", w28.CALLBACK_ADDRS["wapi_cb_16"] if w16 else 0)),
                (bss + 4, b"\x11\x22\x33\x44\x55\x66"), (bss + 308, b"\x04"),
                (cnxmgr + 0xfe4, pack("<I", rcp if has_p else 0)),
                (rcp + 4, pack("<IH", p4, p8)),
                (cnxmgr + 0xff0, bytes([mff0])),
            ])
        return
    if name == "cnx_sta_scan_cmd":
        vap, cfg, gscan, ssid, bssid = arena + 0x1400, arena + 0x1600, arena + 0x1700, arena + 0x1880, arena + 0x18c0
        def mk_sc(has_v=1, v320=0, has_cfg=1, has_ss=0, has_bs=0, ch=0, stype=0,
                  t0=0, t1=0, t2=0, bm16=0, bm32=0, mesh=0, coex=0, ch_val=1,
                  bm_ret=0, pref=6, n1480=0, bitmap_sentinels=0):
            writes = [
                *base, (ic + 16, pack("<I", vap if has_v else 0)), (vap + 320, bytes([v320])),
                (ic + 116, pack("<I", mesh)), (arena + 0x824, pack("<I", gscan)),
                (ssid, b"MYSSID\x00"), (bssid, b"\x11\x22\x33\x44\x55\x66"),
                (cfg, pack("<IIBBHIIIIB", ssid if has_ss else 0, bssid if has_bs else 0,
                           ch, 1, 0, stype, t0, t1, t2, 2)),
                (cfg + 32, pack("<HHI", bm16, 0, bm32)), (cfg + 40, b"\x01\x02"),
            ]
            if bitmap_sentinels:
                writes.extend(((cfg + 31, b"\x7d"), (cfg + 34, b"\x5a")))
            writes.extend((
                (nvs + 1480, pack("<I", n1480)),
                (w28.RET_MAP["osi_coex_cb"], pack("<I", coex)),
                (w28.RET_MAP["chm_check_channel_is_valid"], pack("<I", ch_val)),
                (w28.RET_MAP["scan_bitmap_to_channel_list"], pack("<I", bm_ret)),
                (w28.RET_MAP["scan_prefer_chan"], pack("<I", pref)),
                (w28.RET_MAP["ieee80211_regdomain_min_chan"], pack("<I", 1)),
            ))
            return case((cfg if has_cfg else 0, arena + 0x1900,
                         arena + 0x1940), writes)
        yield mk_sc(has_v=0)
        yield mk_sc(v320=1)
        yield mk_sc(has_cfg=0, pref=6)
        yield mk_sc(has_cfg=0, pref=0, n1480=0)
        yield mk_sc(has_cfg=0, pref=0, n1480=1)
        yield mk_sc(mesh=1, pref=6)
        yield mk_sc(has_ss=1, has_bs=1, ch=6, ch_val=1, coex=1, t0=10)
        yield mk_sc(ch=6, ch_val=0, coex=1, t0=0, t1=120)
        yield mk_sc(ch=1, ch_val=0)
        yield mk_sc(coex=1, t0=0, t1=0)
        yield mk_sc(bm16=0x10, bm_ret=0, coex=1, t0=0, t1=50)
        yield mk_sc(bm16=0x0100, bm_ret=0, bitmap_sentinels=1)
        yield mk_sc(bm32=1, bm_ret=1, stype=1, t2=0, coex=1, pref=0, n1480=1)
        yield mk_sc(stype=1, t2=360, coex=1, pref=0, n1480=0)
        yield mk_sc(stype=1, t2=200, coex=1, pref=6)
        yield mk_sc(stype=2, coex=0, pref=6)
        # Audit A-1222-full: the coex = 1 cases above (6, 7, 9, 10, 12, 13, 14) are labelled beyond domain
        # (coex status is 0 in the default Wi-Fi-only build: 12-21 compiled-out-gate ruling), and case 12
        # also returns 1 from scan_bitmap_to_channel_list, which returns only 0 or -1. Their in-domain
        # twins: coex 0, the bitmap call's real -1 for case 12, and the band-mode word 1 wherever the
        # channel check is stubbed to accept a 2.4 GHz channel (chm_check_channel_is_valid reads it).
        yield mk_sc(has_ss=1, has_bs=1, ch=6, ch_val=1, coex=0, t0=10, n1480=1)
        yield mk_sc(ch=6, ch_val=0, coex=0, t0=0, t1=120)
        yield mk_sc(coex=0, t0=0, t1=0)
        yield mk_sc(bm16=0x10, bm_ret=0, coex=0, t0=0, t1=50)
        yield mk_sc(bm32=1, bm_ret=0xffffffff, stype=1, t2=0, coex=0, pref=0, n1480=1)
        yield mk_sc(stype=1, t2=360, coex=0, pref=0, n1480=0)
        yield mk_sc(stype=1, t2=200, coex=0, pref=6)
        return
    if name == "cnx_softap_csa":
        apv, chp, bss = arena + 0x1800, arena + 0x1900, arena + 0x1a00
        for has_ap, n0, ic486, ic487, ap_ch, t_ch, mesh, n1338 in (
            (0, 2, 1, 0, 6, 11, 0, 5),
            (1, 1, 1, 0, 6, 11, 0, 5),
            (1, 2, 0, 0, 6, 11, 0, 5),
            (1, 2, 1, 1, 6, 11, 0, 5),
            (1, 2, 1, 0, 6, 6, 0, 5),
            (1, 2, 1, 0, 14, 6, 0, 5),
            (1, 2, 1, 0, 6, 14, 0, 5),
            (1, 2, 1, 0, 6, 36, 0, 5),
            (1, 2, 1, 0, 6, 11, 0, 5),
            (1, 4, 1, 0, 6, 11, 0, 5),
            (1, 2, 1, 0, 6, 11, 1, 14),
            (1, 3, 1, 0, 6, 11, 1, 5),
            (1, 2, 1, 0, 6, 11, 1, 20),
        ):
            yield case((chp, bss), [
                *base, (ic + 20, pack("<I", apv if has_ap else 0)),
                (nvs, bytes([n0])), (nvs + 1016, pack("<H", 100)), (nvs + 1338, bytes([n1338])),
                (ic + 116, pack("<I", mesh)), (ic + 486, bytes([ic486, ic487])),
                (apv + 322, bytes([ap_ch])), (chp, bytes([t_ch, 1])),
                (w28.RET_MAP["ic_get_next_bcnoffset"], pack("<I", 42)),
            ])
        return
    if name == "cnx_connect_to_bss":
        sv, av, bss, bss2, chp = arena + 0x1800, arena + 0x1980, arena + 0x1b00, arena + 0x1c80, arena + 0x1e00
        def mk_ctb(has_s0=1, cur_p=0, cur_ch=6, b_ch=6, b_2nd=0, has_av=1, ap_ch=6, ap_2nd=0,
                   mesh=0, root=0, sorg=0, csa_ret=1, lock_ret=0):
            return case((bss if has_s0 else 0,), [
                *base,
                (ic + 16, pack("<I", sv)), (ic + 20, pack("<I", av if has_av else 0)),
                (ic + 116, pack("<I", mesh)), (arena + 0x367c, bytes([root, sorg])),
                (cnxmgr + 0xfe0, pack("<I", cur_p)), (cnxmgr + 0xfec, pack("<I", 0)),
                (bss, pack("<I", sv)), (bss + 171, bytes([b_ch, b_2nd])),
                (av + 322, bytes([ap_ch, ap_2nd])), (chp, bytes([cur_ch])),
                (w28.RET_MAP["chm_get_current_channel"], pack("<I", chp)),
                (w28.RET_MAP["cnx_softap_csa"], pack("<I", csa_ret)),
                (w28.RET_MAP["chm_acquire_lock"], pack("<I", lock_ret)),
            ])
        yield mk_ctb(has_s0=0, cur_p=0)
        yield mk_ctb(cur_p=bss, mesh=1, root=0, sorg=1, csa_ret=0)
        yield mk_ctb(cur_p=bss, mesh=1, root=1, sorg=1, cur_ch=6, b_ch=6)
        yield mk_ctb(cur_p=bss, mesh=1, root=0, sorg=0, cur_ch=11, b_ch=6, has_av=0, lock_ret=1)
        yield mk_ctb(cur_p=bss2, cur_ch=6, b_ch=6, b_2nd=0, ap_ch=6, ap_2nd=1, lock_ret=0)
        # HT40 coexistence bounds: above is valid through primary 9, below
        # through primary 13.  Exercise both sides of each unsigned range.
        yield mk_ctb(cur_p=bss2, cur_ch=6, b_ch=9, b_2nd=0, ap_ch=9, ap_2nd=1, lock_ret=0)
        yield mk_ctb(cur_p=bss2, cur_ch=6, b_ch=10, b_2nd=0, ap_ch=10, ap_2nd=1, lock_ret=0)
        yield mk_ctb(cur_p=bss2, cur_ch=6, b_ch=13, b_2nd=0, ap_ch=13, ap_2nd=2, lock_ret=0)
        yield mk_ctb(cur_p=bss2, cur_ch=6, b_ch=14, b_2nd=0, ap_ch=14, ap_2nd=2, lock_ret=0)
        yield mk_ctb(cur_p=bss2, cur_ch=1, b_ch=11, b_2nd=0, ap_ch=11, ap_2nd=1, lock_ret=0)
        yield mk_ctb(cur_p=bss2, cur_ch=6, b_ch=10, b_2nd=0, ap_ch=10, ap_2nd=2, lock_ret=0)
        yield mk_ctb(cur_p=bss2, cur_ch=6, b_ch=6, b_2nd=0, ap_ch=6, ap_2nd=0, lock_ret=0)
        yield mk_ctb(cur_p=bss2, cur_ch=6, b_ch=6, b_2nd=0, ap_ch=11, ap_2nd=1, lock_ret=0)
        yield mk_ctb(cur_p=bss2, cur_ch=6, b_ch=6, b_2nd=1, ap_ch=6, ap_2nd=1, lock_ret=0)
        return
    if name == "cnx_bss_alloc":
        mac = arena + 0x1800
        m1, m2 = b"\x11\x22\x33\x44\x55\x66", b"\xaa\xbb\xcc\xdd\xee\xff"
        def mk_ba(free_idx=-1, cur_idx=-1, exp_idx=-1, n861=0, rssi=-50,
                  auth=3, n146=0, bssid_m=0, mac_values=None,
                  age_values=None, report_values=None, util_values=None,
                  auth_values=None, nvs_bssid=None):
            reports = report_values or (-60, -55, -50, -45)
            utils = util_values or (20, 15, 30, 5)
            auths = auth_values or (5, 4, 6, 2)
            writes = [
                *base, (arena + 0x890, pack("<I", 0x3000000)),
                (mac, m1), (nvs + 861, bytes([n861])),
                (nvs + 146, bytes([n146]) +
                 (nvs_bssid or (m1 if bssid_m else m2))),
                (cnxmgr + 0xfe0, pack("<I", cnxmgr + 8 + cur_idx * 1008 if cur_idx >= 0 else 0)),
            ]
            for i in range(4):
                s = cnxmgr + 8 + i * 1008
                if mac_values is not None:
                    writes.append((s + 4, mac_values[i]))
                elif i == free_idx:
                    writes.append((s + 4, b"\x00" * 6))
                elif i == 0 and free_idx == 1:
                    writes.append((s + 4, pack("<IH", 0, 1)))
                else:
                    writes.append((s + 4, pack("<IH", 1 + i, 0)))
                if age_values is not None:
                    ts = 0x3000000 - age_values[i]
                else:
                    ts = 0x1000000 if i == exp_idx else 0x2ffff00
                writes.append((s + 680, pack("<I", ts)))
                writes.append((s + 166, pack("<b", reports[i])))
                writes.append((s + 200, pack("<i", utils[i])))
                writes.append((s + 651, bytes([auths[i]])))
            return case((mac, rssi, auth), writes)
        yield mk_ba(free_idx=0)
        yield mk_ba(free_idx=1)
        yield mk_ba(cur_idx=0, exp_idx=1)
        yield mk_ba(cur_idx=0, n861=0, rssi=-30)
        yield mk_ba(cur_idx=0, n861=1, rssi=-30, auth=0)
        yield mk_ba(cur_idx=0, n861=0, rssi=-90, auth=10)
        yield mk_ba(cur_idx=0, n861=1, auth=10)
        yield mk_ba(cur_idx=0, n861=1, auth=0, n146=1, bssid_m=1)
        yield mk_ba(cur_idx=0, n861=0, rssi=-90, auth=0, n146=0)
        yield mk_ba(cur_idx=0, n861=0, rssi=-90, auth=0, n146=1, bssid_m=0)
        filled_macs = (
            m1, m2, b"\x21\x22\x23\x24\x25\x26",
            b"\x31\x32\x33\x34\x35\x36",
        )
        normal_ages = (0x100, 0x100, 0x100, 0x100)
        # A zero first word with only MAC byte five set distinguishes both
        # six-byte empty-slot checks from a halfword loaded one byte early.
        yield mk_ba(
            rssi=-90, auth=0,
            mac_values=(b"\x00\x00\x00\x00\x00\x01", *filled_macs[1:]),
            util_values=(5, 20, 30, 40), auth_values=(5, 6, 7, 8),
        )
        # Equality must retain the earliest candidate in both sort modes.
        yield mk_ba(rssi=-50, mac_values=filled_macs,
                    util_values=(10, 10, 10, 10))
        yield mk_ba(n861=1, auth=5, n146=1, bssid_m=1,
                    mac_values=filled_macs, auth_values=(5, 5, 5, 5))
        # Final replacement comparisons are strict at equal RSSI/strength.
        yield mk_ba(rssi=-60, auth=0, mac_values=filled_macs,
                    util_values=(5, 20, 30, 40))
        yield mk_ba(n861=1, rssi=-90, auth=5, mac_values=filled_macs,
                    auth_values=(5, 6, 7, 8))
        # All six requested BSSID bytes participate in the forced replace.
        yield mk_ba(rssi=-90, auth=0, n146=1,
                    nvs_bssid=b"\x11\x22\x33\x44\x55\x77",
                    mac_values=filled_macs, util_values=(5, 20, 30, 40))
        age_limit = 0x01c9c37f
        # Exercise both sides and both uses of the exact 30,000,000-tick age.
        yield mk_ba(rssi=-90, auth=0, mac_values=filled_macs,
                    age_values=(age_limit, *normal_ages[1:]),
                    util_values=(5, 20, 30, 40))
        yield mk_ba(rssi=-90, auth=0, mac_values=filled_macs,
                    age_values=(age_limit + 1, *normal_ages[1:]),
                    util_values=(5, 20, 30, 40))
        yield mk_ba(rssi=-50, auth=0, mac_values=filled_macs,
                    age_values=(age_limit, *normal_ages[1:]),
                    util_values=(20, 15, 10, 5))
        # Keeping slot zero current exposes the initial age subtraction.
        yield mk_ba(cur_idx=0, n861=1, rssi=-90, auth=0,
                    mac_values=filled_macs, age_values=normal_ages,
                    auth_values=(0, 1, 2, 3))
        yield case((mac, -90, 0), [
            *base, (arena + 0x890, pack("<I", 0x3000000)), (mac, m1),
            (nvs + 861, b"\x00"), (nvs + 146, b"\x00"), (cnxmgr + 0xfe0, pack("<I", 0)),
            *((cnxmgr + 8 + i * 1008 + 4, pack("<IH", 0 if i == 0 else 1, 1)) for i in range(4)),
            *((cnxmgr + 8 + i * 1008 + 680, pack("<I", 0x2ffff00)) for i in range(4)),
            *((cnxmgr + 8 + i * 1008 + 200, pack("<i", 10 + i)) for i in range(4)),
            *((cnxmgr + 8 + i * 1008 + 166, pack("<b", -50)) for i in range(4)),
        ])
        return
    if name == "cnx_choose_rc":
        rc0, rc1, pwd = arena + 0x1400, arena + 0x1800, arena + 0x1c00
        m1, m2 = b"\x11\x22\x33\x44\x55\x66", b"\xaa\xbb\xcc\xdd\xee\xff"
        def mk_cr(pw=b"x\x00", wpa2=0, wps=0, cnt=2, bl_cnt=0, n860=1, n861=0, n146=0,
                  mesh=0, owe_v=1, r0=(0, 10, 3, 0, 0, m1), r1=(0, 20, 4, 0, 0, m2)):
            writes = [
                *base, (pwd, pw), (w28.RET_MAP["wifi_sta_get_prof_password"], pack("<I", pwd)),
                (w28.RET_MAP["wifi_wpa2_is_started"], pack("<I", wpa2)),
                (w28.RET_MAP["wifi_wps_is_started"], pack("<I", wps)),
                (w28.RET_MAP["cnx_validate_owe_bss"], pack("<I", owe_v)),
                (cnxmgr + 0xfdc, bytes([bl_cnt, 0, cnt])),
                (cnxmgr + 0xfc8, pack("<II", rc0, rc1)),
                (ic + 116, pack("<I", mesh)),
                (nvs + 4, pack("<I", 4) + b"SSID"), (nvs + 146, bytes([n146]) + m1),
                (nvs + 860, bytes([n860, n861])),
            ]
            for p, (bl, util, auth, w812, h816, mac) in ((rc0, r0), (rc1, r1)):
                writes.extend([
                    (p + 4, mac), (p + 10, b"\x00"), (p + 171, b"\x06"),
                    (p + 200, pack("<i", util)), (p + 651, bytes([auth])),
                    (p + 760, b"\x00"), (p + 812, pack("<IH", w812, h816)),
                    (p + 964, bytes([bl])),
                ])
            return case((), writes)
        yield mk_cr(cnt=0)
        yield mk_cr(cnt=0, bl_cnt=1)
        yield mk_cr(pw=b"\x00", wpa2=0, wps=0, n861=1, r0=(0, 10, 0, 0, 0, m1), r1=(0, 20, 0, 0, 0, m2))
        yield mk_cr(bl_cnt=0, r0=(1, 10, 3, 0, 0, m1), r1=(1, 20, 4, 0, 0, m2))
        yield mk_cr(bl_cnt=1, n860=1, r0=(1, 10, 3, 0, 0, m1), r1=(1, 20, 4, 0, 0, m2))
        yield mk_cr(bl_cnt=1, n860=0, r0=(1, 10, 3, 0, 0, m1), r1=(1, 20, 4, 0, 0, m2))
        yield mk_cr(pw=b"\x00", wpa2=1, r0=(0, -2000, 0, 0, 0, m1), r1=(0, 50, 0, 1, 0, m2))
        yield mk_cr(pw=b"\x00", wpa2=0, wps=1, r0=(0, 50, 0, 0, 1, m1), r1=(0, 10, 0, 0, 0, m2))
        yield mk_cr(pw=b"\x00", wpa2=0, wps=0, owe_v=0)
        yield mk_cr(pw=b"\x00", wpa2=0, wps=0, owe_v=1, r0=(0, 10, 0, 0, 0, m1), r1=(0, 20, 9, 0, 0, m2))
        yield mk_cr(pw=b"\x00", wpa2=0, wps=0, owe_v=1, mesh=0, r0=(0, 10, 5, 0, 0, m1), r1=(0, 20, 5, 0, 0, m2))
        yield mk_cr(pw=b"\x00", wpa2=0, wps=0, owe_v=1, mesh=1, n146=0, r0=(0, 10, 5, 0, 0, m1), r1=(0, 20, 5, 0, 0, m2))
        yield mk_cr(pw=b"\x00", wpa2=0, wps=0, owe_v=1, mesh=1, n146=1, r0=(0, 10, 5, 1, 0, m1), r1=(0, 20, 5, 0, 0, m2))
        yield mk_cr(pw=b"\x00", wpa2=0, wps=0, owe_v=1, mesh=1, n146=1, r0=(0, 10, 5, 0, 0, m2), r1=(0, 20, 5, 0, 1, m1))
        yield mk_cr(n146=1, r0=(0, 10, 3, 0, 0, m2), r1=(0, 20, 3, 0, 0, m1))
        yield mk_cr(n861=1, r0=(0, 10, 2, 0, 0, m1), r1=(0, 5, 4, 0, 0, m2))
        yield mk_cr(n861=1, r0=(0, 10, 4, 0, 0, m1), r1=(0, 20, 2, 0, 0, m2))
        yield mk_cr(n861=1, r0=(0, 10, 3, 0, 0, m1), r1=(0, 20, 3, 0, 0, m2))
        yield mk_cr(cnt=1, r0=(0, -1920, 3, 0, 0, m1))
        yield mk_cr(cnt=1, r0=(0, -1919, 3, 0, 0, m1))
        yield mk_cr(r0=(0, 10, 3, 0, 0, m1),
                    r1=(0, 10, 4, 0, 0, m2))
        yield mk_cr(n861=1, r0=(0, 10, 3, 0, 0, m1),
                    r1=(0, 10, 3, 0, 0, m2))
        yield mk_cr(n146=1,
                    r0=(0, 10, 3, 0, 0, m1[:5] + b"\x67"),
                    r1=(0, 20, 4, 0, 0, m2))
        yield mk_cr(pw=b"\x00", n146=1, mesh=1,
                    r0=(0, 10, 5, 0, 0, m1[:5] + b"\x67"),
                    r1=(0, 20, 0, 0, 0, m2))
        return
    if name == "cnx_do_handoff":
        vap, rc, wpa, pwd = arena + 0x1400, arena + 0x1600, arena + 0x1b00, arena + 0x1c00
        def mk_dh(mesh=0, has_rc=0, pw=b"\x00", auth=0, v320=0, has_wpa=1, w8=0, coex=0,
                  f_bl=0, f_rs=0, f_at=0, f_ai=0, lr=1, auth_next=0,
                  rc671=0, rc672=0, rc894=1, rc895=1, cb_state=None):
            return case((), [
                *base, (ic + 16, pack("<I", vap)), (ic + 116, pack("<I", mesh)),
                (ic + 436, pack("<I", wpa if has_wpa else 0)),
                (wpa + 8, pack("<I", w28.CALLBACK_ADDRS["wpa_cb_8"])),
                (wpa + 16, pack("<I", w28.CALLBACK_ADDRS["wpa_cb_16"])),
                (vap + 319, bytes([0, v320, 0])), (pwd, pw),
                (cnxmgr, pack("<I", 0)),
                (nvs + 4, pack("<I", 4) + b"SSID"),
                (rc + 4, b"\x11\x22\x33\x44\x55\x66"),
                (rc + 650, bytes([lr, auth, auth_next])),
                (rc + 668, pack("<HBBBBBHHBB", 6, 3, 0, 0, 1, 0, 0, 1, 1, 0)),
                (rc + 671, bytes([rc671, rc672])),
                (rc + 894, bytes([rc894, rc895])),
                (arena + 0x3405, bytes([f_ai, 0, f_bl, 0, f_rs])),
                (arena + 0x3f80, bytes([f_at])),
                (arena + 0x3f81, bytes([0xff if cb_state is None else cb_state])),
                (w28.RET_MAP["cnx_choose_rc"], pack("<I", rc if has_rc else 0)),
                (w28.RET_MAP["wifi_sta_get_prof_password"], pack("<I", pwd)),
                (w28.RET_MAP["wpa_cb_8"], pack("<I", w8)),
                (w28.RET_MAP["osi_coex_cb"], pack("<I", coex)),
            ])
        yield mk_dh(has_rc=0, v320=0, f_bl=1)
        yield mk_dh(has_rc=0, v320=2, f_rs=1, coex=1)
        yield mk_dh(has_rc=0, v320=3, f_at=1, coex=0)
        yield mk_dh(has_rc=0, v320=0, f_ai=1)
        yield mk_dh(has_rc=0, v320=0)
        yield mk_dh(has_rc=1, v320=3, has_wpa=1, w8=0)
        yield mk_dh(has_rc=1, v320=1, has_wpa=1, w8=1)
        yield mk_dh(mesh=1, has_rc=0)
        yield mk_dh(mesh=1, has_rc=1, pw=b"\x00", auth=0)
        yield mk_dh(mesh=1, has_rc=1, pw=b"\x00", auth=3)
        yield mk_dh(mesh=1, has_rc=1, pw=b"\x00", auth=1, lr=0, auth_next=0)
        yield mk_dh(mesh=1, has_rc=1, pw=b"p\x00", auth=0)
        yield mk_dh(mesh=1, has_rc=1, pw=b"p\x00", auth=3)
        yield mk_dh(has_rc=1, v320=3, has_wpa=1, w8=0,
                    rc671=0x11, rc672=0x22, rc894=1, rc895=0)
        # Hook audit (evidence/c3-snowball-08/libnet80211/hook-audit/README.md, hook-audit2):
        # wpa_cb_16 (ESP-IDF's wpa_sta_disconnected_cb) is modelled as storing vap+320 between the
        # body's store at +0xd2 and its re-read at +0x192.
        # - 0 is a retail write in that window (case stays, class a): with a WPS session pending
        #   (esp_wifi_wps_enable/start), wpa_sta_disconnected_cb -> wps_sm_notify_deauth ->
        #   wps_handle_failure -> esp_wifi_disconnect -> ieee80211_ioctl, which on the Wi-Fi task
        #   runs ieee80211_ioctl_process inline -> wifi_disconnect_process -> _do_wifi_disconnect
        #   +0x70 (sb zero,320(sta vap)), reached with the STA mode bit, vap+152 == 0 and +320 != 0.
        # - 2: no retail writer of 2 in that window is shown; beyond domain until one is.
        import domain_label
        yield mk_dh(has_rc=0, v320=3, cb_state=0)
        item = mk_dh(has_rc=0, v320=3, cb_state=2)
        yield (item[0], domain_label.label(item[1], "wpa_cb_16 hook stores 2 to vap+320 between the store at +0xd2 "
                                           "and the re-read at +0x192; no retail writer of 2 in that window is shown "
                                           "(hook-audit README)"))
        return
    if name == "cnx_sta_connect_cmd":
        vap, rc = arena + 0x1800, arena + 0x1a00
        m1, m2 = b"\x11\x22\x33\x44\x55\x66", b"\xaa\xbb\xcc\xdd\xee\xff"
        def mk_scc(ch=0, mesh=0, root=0, sorg=0, s70=0, n4=4, has_rc=0, n146=0, mac_m=0,
                   n144=6, rc_ch=6, ic536=0, n0=1, cm4=0, pref=6, n1480=0):
            return case((ch,), [
                *base, (ic + 16, pack("<I", vap)), (ic + 116, pack("<I", mesh)),
                (ic + 536, bytes([ic536])), (arena + 0x367c, bytes([root, sorg])),
                (scan_s + 70, bytes([s70])), (cnxmgr + 4, pack("<I", cm4)),
                (nvs, bytes([n0])), (nvs + 4, pack("<I", n4) + b"SSID"),
                (nvs + 144, bytes([n144, 0, n146]) + (m1 if mac_m else m2)),
                (nvs + 1480, pack("<I", n1480)),
                (rc + 4, m1[:5] + (b"\x67" if mac_m == 2 else m1[5:])),
                (rc + 171, bytes([rc_ch])),
                (w28.RET_MAP["cnx_choose_rc"], pack("<I", rc if has_rc else 0)),
                (w28.RET_MAP["scan_prefer_chan"], pack("<I", pref)),
                (w28.RET_MAP["ieee80211_regdomain_min_chan"], pack("<I", 1)),
            ])
        yield mk_scc(mesh=1, root=0, sorg=1, s70=1)
        yield mk_scc(mesh=1, root=0, sorg=1, n4=0)
        yield mk_scc(mesh=1, root=0, sorg=1, has_rc=0)
        yield mk_scc(mesh=1, root=0, sorg=1, has_rc=1, n146=0)
        yield mk_scc(mesh=1, root=0, sorg=1, has_rc=1, n146=1, mac_m=0)
        yield mk_scc(mesh=1, root=0, sorg=1, has_rc=1, n146=1, mac_m=1, n144=6, rc_ch=11)
        yield mk_scc(mesh=1, root=0, sorg=1, has_rc=1, n146=1, mac_m=1, n144=6, rc_ch=6)
        yield mk_scc(mesh=1, root=0, sorg=1, has_rc=1, n146=1,
                     mac_m=2, n144=6, rc_ch=6)
        yield mk_scc(ch=6, ic536=1, n0=1, cm4=1, mesh=1, root=1)
        yield mk_scc(ch=0, ic536=1, n0=2, cm4=0, n144=6, mesh=1, root=0, sorg=0)
        yield mk_scc(ch=0, ic536=0, cm4=0, n144=0, pref=6)
        yield mk_scc(ch=0, ic536=0, cm4=0, n144=0, pref=0, n1480=0)
        yield mk_scc(ch=0, ic536=0, cm4=0, n144=0, pref=0, n1480=1)
        yield mk_scc(ch=6, cm4=0)
        return
    if name == "cnx_update_bss_more":
        bss, sp, vap = arena + 0x1400, arena + 0x1900, arena + 0x1a00
        ie_a, ie_b, ie_c, ie_d, ie_e, ie_f, ie_g = (
            arena + 0x1bc0, arena + 0x1c00, arena + 0x1c40,
            arena + 0x1c80, arena + 0x1cc0, arena + 0x2080,
            arena + 0x20c0,
        )
        old_a, old_b, old_c, new_m = arena + 0x1d00, arena + 0x1d40, arena + 0x1d80, arena + 0x1dc0
        mf = arena + 0x3b00
        def mk_ubm(a2=0, mesh=0, has_v=1, vst=5, has_vb=1, mps=0, sp10=100, b40=100, v320=0,
                   ie132=0, o824=0, ie60=0, ic509=5, ie152=0, o952=0, ie156=0, o956=0, ie52=0,
                   has_sp24=0, conn=0, m144=0, cap_diff=0, is_cur=1, wme_ok=0, sp64=None, wme_ret=0, b135=0,
                   ht_ok=0, sp72=None, v324_ok=None, ht_c=0, b172=0, vb_eq=1, obss_ok=0, sp116=None,
                   nvs_interval=100, vap164=None, cfg516=None, cfg_bytes=b"\x00\x01\x01\x00",
                   capability=0, bss_cap=None, ic572=None, ht_ptr=None, v324_word=None,
                   vb_value=None):
            if sp64 is None: sp64 = wme_ok
            if sp72 is None: sp72 = ht_ok
            if v324_ok is None: v324_ok = ht_ok
            if sp116 is None: sp116 = obss_ok
            if vap164 is None: vap164 = 0x2000 if wme_ok else 0
            if bss_cap is None: bss_cap = 0x400 if cap_diff else 0
            if ic572 is None: ic572 = 1 if obss_ok else 0
            if ht_ptr is None: ht_ptr = arena + 0x1e30 if ht_ok else 0
            if v324_word is None: v324_word = 0x80000 if v324_ok else 0
            if vb_value is None:
                vb_value = (bss if vb_eq else arena + 0x1e80) if has_vb else 0
            return case((bss, sp, a2), [
                *base,
                (ic + 16, pack("<I", vap if has_v else 0)),
                (ic + 115, b"\x00" + pack("<I", mesh) + b"\x00"),
                (ic + 508, pack("<BBBBBBH", 6, ic509, 2, 0, 1, 0, 1)), (ic + 518, b"\x01"),
                *([(ic + 515, b"\x00" + pack("<H", cfg516) + b"\x00")] if cfg516 is not None else []),
                (ic + 571, b"\x00" + pack("<I", ic572) + b"\x00"),
                (ic + 655, cfg_bytes),
                (arena + 0x3be8, pack("<I", mps)), (arena + 0x340b, b"\x00"),
                (mf + 12, pack("<I", w28.CALLBACK_ADDRS["mesh_cb_12"])),
                (mf + 116, pack("<I", w28.CALLBACK_ADDRS["mesh_cb_116"])),
                (mf + 144, pack("<I", w28.CALLBACK_ADDRS["mesh_cb_144"])),
                (nvs + 1015, b"\x00" + pack("<H", nvs_interval) + b"\x00"),
                (cnxmgr + 0xfe0, pack("<I", bss if is_cur else arena + 0x1e80)),
                (vap + 152, pack("<I", vst)), (vap + 164, pack("<I", vap164)),
                (vap + 227, b"\x00" + pack("<I", vb_value) + b"\x00"),
                (vap + 320, bytes([v320])), (vap + 324, pack("<I", v324_word)),
                (bss, pack("<I", vap)), (bss + 12, pack("<I", 0)),
                (bss + 39, b"\x00" + pack("<HH", b40, bss_cap) + b"\x00"),
                (bss + 135, bytes([b135])), (bss + 171, bytes([6, b172])),
                (bss + 824, pack("<I", o824)), (bss + 952, pack("<II", o952, o956)),
                (sp + 5, b"\x00" + pack("<HHH", capability, 0x1234, sp10) + b"\x00"),
                (sp + 24, pack("<II", arena + 0x1e00 if has_sp24 else 0, arena + 0x1e10)),
                (sp + 52, pack("<I", ie52)), (sp + 60, pack("<I", ie60)),
                (sp + 64, pack("<III", arena + 0x1e20 if sp64 else 0,
                               ht_ptr, arena + 0x1e40 if sp72 else 0)),
                (sp + 80, pack("<I", 1 if mesh else 0)),
                (sp + 116, pack("<I", arena + 0x1e50 if sp116 else 0)),
                (sp + 132, pack("<I", ie132)), (sp + 152, pack("<II", ie152, ie156)),
                (ie_a, bytes([0x30, 6]) + b"\xaa" * 6), (ie_b, bytes([0x30, 70])),
                (ie_c, bytes([0x30, 4]) + b"\xbb" * 4), (ie_d, bytes([0x30, 8]) + b"\xcc" * 8),
                (ie_e, bytes([0x30, 2]) + b"\xdd" * 2),
                (ie_f, bytes([0x30, 62]) + b"\xee" * 62),
                (ie_g, bytes([0x30, 63]) + b"\xef" * 63),
                (old_a, bytes([0x30, 4])), (old_b, bytes([0x30, 8])), (old_c, bytes([0x30, 2])),
                (w28.RET_MAP["osi_malloc_cb"], pack("<I", new_m)),
                (w28.RET_MAP["ieee80211_sta_is_connected"], pack("<I", conn)),
                (w28.RET_MAP["mesh_cb_144"], pack("<I", m144)),
                (w28.RET_MAP["ieee80211_parse_wmeparams"], pack("<I", wme_ret)),
                (w28.RET_MAP["ieee80211_is_ht_cipher"], pack("<I", ht_c)),
            ])
        yield mk_ubm(v320=5, a2=1)
        yield mk_ubm(mesh=1, sp10=100, v320=5)
        yield mk_ubm(mesh=1, sp10=500, vst=3, v320=5)
        yield mk_ubm(mesh=1, sp10=500, has_vb=0, v320=5)
        yield mk_ubm(mesh=1, sp10=500, mps=0, v320=5)
        yield mk_ubm(mesh=1, sp10=1000, mps=0, conn=1, mps_t=0) if False else mk_ubm(mesh=1, sp10=1000, mps=0, conn=1, v320=5)
        yield mk_ubm(mesh=1, sp10=300, mps=1, conn=1, m144=1, v320=5)
        yield mk_ubm(mesh=1, sp10=300, mps=1, conn=1, m144=0, v320=5)
        yield mk_ubm(ie132=0, o824=0, ie60=0, ic509=15, ie152=0, o952=0, ie156=0, o956=0, ie52=0, b135=1, b172=1, vb_eq=0)
        yield mk_ubm(ie132=0, o824=old_a, ie60=0, ic509=5, ie152=0, o952=old_b, ie156=0, o956=old_c, ie52=ie_b, has_sp24=1, b172=1, vb_eq=1)
        yield mk_ubm(ie132=ie_a, o824=0, ie60=ie_b, ie152=ie_a, o952=0, ie156=ie_a, o956=0, ie52=ie_a, cap_diff=1, is_cur=0, wme_ok=1, wme_ret=1, ht_ok=1, ht_c=1, obss_ok=1)
        yield mk_ubm(ie132=ie_a, o824=old_a, ie60=ie_a, ie152=ie_a, o952=old_a, ie156=ie_a, o956=old_c, ie52=ie_c, cap_diff=1, is_cur=1, wme_ok=1, wme_ret=1)
        yield mk_ubm(ie132=ie_c, o824=old_b, ie60=ie_c, ie152=ie_c, o952=old_b, ie156=ie_e, o956=old_b, ie52=ie_e, wme_ok=1, wme_ret=0)
        yield mk_ubm(ie60=ie_b, ic509=15, wme_ok=1, sp64=0, ht_ok=1, sp72=0, obss_ok=1, sp116=0)
        yield mk_ubm(ht_ok=1, sp72=1, v324_ok=0)
        yield mk_ubm(ie60=ie_f, ie52=ie_f)
        yield mk_ubm(ie60=ie_g, ie52=ie_g)
        yield mk_ubm(mesh=1, mps=1, sp10=299, v320=5)
        yield mk_ubm(mesh=1, mps=0, sp10=999, v320=5)
        yield mk_ubm(mesh=1, mps=1, sp10=300, nvs_interval=300, v320=5)
        yield mk_ubm(mesh=0x01000000, mps=0, sp10=1000, v320=5)
        yield mk_ubm(mesh=1, mps=0, sp10=1000, v320=5, vb_value=1)
        yield mk_ubm(mesh=1, mps=0, sp10=1000, v320=5, vb_value=0x01000000)
        yield mk_ubm(mesh=1, conn=1, b40=777, sp10=777, v320=5)
        yield mk_ubm(cfg516=1, cfg_bytes=b"\x00\x01\x00\x01")
        yield mk_ubm(vap164=1, sp64=1)
        yield mk_ubm(capability=1, bss_cap=0)
        yield mk_ubm(capability=0x401, bss_cap=0)
        yield mk_ubm(ht_ptr=1, sp72=0, v324_word=0)
        yield mk_ubm(ht_ptr=0x01000000, sp72=0, v324_word=0)
        yield mk_ubm(ht_ok=1, sp72=1, v324_word=1)
        yield mk_ubm(ic572=2, sp116=1)
        return
    if name == "cnx_node_remove":
        vap, ni, wpa = arena + 0x1400, arena + 0x1800, arena + 0x1c00
        for max_c, at11, has_w, n348, n12, n950, v556, v324, ht_ret in (
            (0, 0, 0, 0, 0, 0, 0, 0, 0),
            (2, 0, 1, 0x4000, 0x40, 0, 0, 0x1000000, 1),
            (2, 0, 0, 0, 0, 1, 0, 0, 0),
            (2, 0, 0, 0, 0, 1, 2, 0, 0),
            (12, 1, 0, 0, 0, 0, 0, 0, 0),
        ):
            yield case((ni,), [
                *base, (arena + 0x3608, pack("<I", arena + 0x1e00)),
                (ic + 20, pack("<I", vap)), (ic + 436, pack("<I", wpa if has_w else 0)),
                (wpa + 40, pack("<I", w28.CALLBACK_ADDRS["wpa_cb_40"])),
                (nvs + 1014, bytes([max_c])),
                (vap + 236, b"\x00" * 44), (vap + 560, b"\x00" * 16),
                (vap + 240, pack("<I", ni if not at11 else arena + 0x1d00)),
                (vap + 560, pack("<I", ni if at11 else 0)),
                (vap + 280, pack("<I", 0xffffffff)), (vap + 324, pack("<I", v324)),
                (vap + 556, pack("<I", v556)), (vap + 558, bytes([1 if n348 else 0])),
                (ni + 12, pack("<I", n12)), (ni + 308, b"\x08"),
                (ni + 348, pack("<H", n348)), (ni + 950, bytes([n950])),
                (w28.RET_MAP["hostap_ht_operation_update"], pack("<I", ht_ret)),
            ])
        yield case((ni,), [
            *base, (arena + 0x3608, pack("<I", arena + 0x1e00)),
            (ic + 20, pack("<I", vap)), (ic + 436, pack("<I", 0)),
            (nvs + 1014, b"\x02"),
            (vap + 236, b"\x00" * 44), (vap + 560, b"\x00" * 16),
            (vap + 244, pack("<I", ni)),
            (vap + 280, pack("<I", 0xffffffff)),
            (vap + 324, pack("<I", 0x01000000)),
            (vap + 556, pack("<I", 2)), (vap + 558, b"\x00"),
            (ni + 12, pack("<I", 0)), (ni + 308, b"\x08"),
            (ni + 348, pack("<H", 0)), (ni + 950, b"\x01"),
            (w28.RET_MAP["hostap_ht_operation_update"], pack("<I", 0)),
        ])
        return
    if name == "cnx_sta_leave":
        vap, ni, wpa, wpa2, wapi = arena + 0x1400, arena + 0x1800, arena + 0x1c00, arena + 0x1c80, arena + 0x1d00
        m1, m2 = b"\x11\x22\x33\x44\x55\x66", b"\xaa\xbb\xcc\xdd\xee\xff"
        for aid, ic509, has_w2, w2cb, has_wa, wacb, n10, mesh, root, sorg, n146, mac_m, v320, n828, ic516 in (
            (0, 20, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 5, 0, 0, 1, 0, 2, 1, 1, 1, 1, 1, 6, 0, 1),
            (1, 4, 0, 0, 1, 1, 0, 1, 0, 0, 1, 1, 6, 0, 0),
            (1, 4, 1, 0, 0, 0, 0, 1, 0, 1, 0, 1, 0, 2, 0),
            (1, 4, 1, 1, 0, 0, 0, 1, 0, 1, 1, 0, 0, 0, 0),
            (1, 4, 1, 1, 0, 0, 0, 1, 0, 1, 1, 1, 0, 0, 0),
            (0, 10, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 13, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 20, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 20, 0, 0, 0, 0, 3, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 20, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 6, 2, 0),
            (0, 20, 0, 0, 0, 0, 0, 1, 0, 1, 1, 2, 0, 0, 0),
        ):
            yield case((vap, ni), [
                *base, (arena + 0x3608, pack("<I", arena + 0x1e00)),
                (ic + 16, pack("<I", vap)), (ic + 116, pack("<I", mesh)),
                (ic + 436, pack("<III", wpa, wpa2 if has_w2 else 0, 0)),
                (ic + 509, bytes([ic509])), (ic + 516, pack("<H", ic516)),
                (ic + 628, pack("<I", wapi if has_wa else 0)),
                (wpa + 100, pack("<I", w28.CALLBACK_ADDRS["wpa_cb_100"])),
                (wpa2 + 16, pack("<I", w28.CALLBACK_ADDRS["wpa2_cb_0"] if w2cb else 0)),
                (wapi + 16, pack("<I", w28.CALLBACK_ADDRS["wapi_cb_16"] if wacb else 0)),
                (arena + 0x367c, bytes([root, sorg])),
                (nvs + 146, bytes([n146]) + (m1 if mac_m else m2)),
                (vap + 320, bytes([v320])),
                (ni + 4, m1[:5] + (b"\x67" if mac_m == 2 else m1[5:])),
                (ni + 10, bytes([n10])),
                (ni + 38, pack("<H", aid)), (ni + 828, bytes([n828])),
            ])
        return
    if name == "cnx_sta_associated":
        vap, ni, mnvs, wpa2, wps = arena + 0x1400, arena + 0x1800, arena + 0x1c00, arena + 0x1c40, arena + 0x1c80
        for m4, m8, has_wps, wps12, ic509, has_w2, w2_12, w2_ret, w2_4 in (
            (1, 2, 0, 0, 0, 0, 0, 0, 0),
            (1, 2, 1, 0, 0, 0, 0, 0, 0),
            (1, 2, 1, 1, 0, 0, 0, 0, 0),
            (1, 1, 0, 0, 20, 0, 0, 0, 0),
            (0, 0, 0, 0, 5, 0, 0, 0, 0),
            (0, 0, 0, 0, 4, 0, 0, 0, 0),
            (0, 0, 0, 0, 4, 1, 0, 0, 0),
            (0, 0, 0, 0, 4, 1, 1, 1, 0),
            (0, 0, 0, 0, 4, 1, 1, 0, 0),
            (0, 0, 0, 0, 4, 1, 1, 0, 1),
        ):
            # Node +0 is its owning VAP (as in the cnx_node_leave cases); the real
            # ic_set_sta sibling reads vap->iface through it in whole-member sequences.
            yield case((vap, ni), [
                *base, (arena + 0x84c, pack("<I", mnvs)), (ni, pack("<I", vap)),
                (mnvs + 4, pack("<II", m4, m8)), (vap + 550, pack("<H", 6)),
                (ic + 440, pack("<II", wpa2 if has_w2 else 0, wps if has_wps else 0)),
                (ic + 509, bytes([ic509])),
                (wps + 12, pack("<I", w28.CALLBACK_ADDRS["wps_cb_12"] if wps12 else 0)),
                (wpa2 + 4, pack("<I", w28.CALLBACK_ADDRS["wpa2_cb_4"] if w2_4 else 0)),
                (wpa2 + 12, pack("<I", w28.CALLBACK_ADDRS["wpa2_cb_12"] if w2_12 else 0)),
                (w28.RET_MAP["wpa2_cb_12"], pack("<I", w2_ret)),
            ])
        return
    if name == "cnx_node_leave":
        vap, ni, bss0 = arena + 0x1400, arena + 0x1800, arena + 0x1c00
        for is_self, n763, aid, mesh, n761, n944, n12 in (
            (1, 0, 0, 0, 0, 0, 0),
            (0, 0, 0, 0, 0, 0, 0),
            (0, 1, 0, 0, 0, 0, 1),
            (0, 0, 1, 1, 0, 0, 0x11),
            (0, 0, 1, 1, 1, 0, 0x1),
            (0, 0, 1, 1, 1, 5, 0x0),
            (0, 0, 1, 0, 0, 0, 0x1),
            (0, 0, 1, 0, 0, 3, 0x1),
        ):
            yield case((ni,), [
                *base, (ic + 116, pack("<I", mesh)), (ic + 428, pack("<H", 0xffff)),
                (ni, pack("<I", vap)), (ni + 4, b"\x11\x22\x33\x44\x55\x66"),
                (ni + 12, pack("<I", n12)), (ni + 38, pack("<H", aid)),
                (ni + 761, bytes([n761, 0, n763])), (ni + 944, pack("<H", n944)),
                (vap + 236, pack("<I", ni if is_self else bss0)), (bss0 + 762, b"\x00"),
            ])
        return
    if name == "cnx_node_join":
        vap, ni, bss0, wpa = arena + 0x1400, arena + 0x1800, arena + 0x1c00, arena + 0x1d00
        m_bc, m_ok = b"\xff" * 6, b"\x11\x22\x33\x44\x55\x66"
        def mk_nj(mac=m_ok, max_c=2, found=1, at11=0, b172=0, mesh=0, n761=0, n1012=1,
                  jdeny=0, v168=0, v316=0, w36=1, n12=0, found_slot=None, sta_sm=None):
            slot_writes = []
            if sta_sm == "no-sta":
                slot_writes.append((ni + 0x130, pack("<I", 0)))  # node->wpa_sm (+0x130) NULL
            elif sta_sm is not None:
                # node->wpa_sm (+0x130) -> a sta_info whose wpa_sm (+24) is STA_SM: the
                # wpa_ap_get_peer_spp_msg stub writes its outputs only when it is non-NULL.
                sta = arena + 0x1f00
                slot_writes += [(ni + 0x130, pack("<I", sta)), (sta + 24, pack("<I", sta_sm))]
            if found_slot is not None:
                slot_offset = 236 + 4 * found_slot if found_slot <= 10 else 516 + 4 * found_slot
                slot_writes.append((vap + slot_offset, pack("<I", ni)))
            return case((ni, 0x10), [
                *base, (arena + 0x3d20, m_bc),
                (ic + 115, b"\x00" + pack("<I", mesh) + b"\x00"),
                (ic + 436, pack("<I", wpa)),
                (wpa + 36, pack("<I", w28.CALLBACK_ADDRS["wpa_cb_36"])),
                (wpa + 52, pack("<I", w28.CALLBACK_ADDRS["wpa_cb_52"])),
                (nvs + 1012, bytes([n1012, 0, max_c])),
                (arena + 0x340c, bytes([jdeny])),
                (vap + 168, bytes([v168])), (vap + 236, pack("<I", bss0) + b"\x00" * 40),
                (vap + 316, pack("<I", v316)), (vap + 560, b"\x00" * 16),
                (vap + 240, pack("<I", ni if (found and not at11) else arena + 0x1e00)),
                (vap + 560, pack("<I", ni if (found and at11) else 0)),
                *slot_writes,
                (bss0 + 762, b"\x05"),
                (ni, pack("<I", vap)), (ni + 4, mac), (ni + 12, pack("<I", n12)),
                (ni + 172, bytes([b172])), (ni + 761, bytes([n761])),
                (w28.RET_MAP["wpa_cb_36"], pack("<I", w36)),
            ])
        yield mk_nj(mac=m_bc)
        yield mk_nj(max_c=0)
        yield mk_nj(found=0)
        yield mk_nj(b172=0, mesh=1, n761=0, n1012=1, jdeny=2)
        yield mk_nj(b172=1, mesh=1, n761=1, n1012=2, v168=3, v316=0, n12=0x1000000)
        yield mk_nj(b172=2, mesh=0, n1012=1, v168=0, v316=1, w36=0)
        yield mk_nj(b172=2, mesh=0, n1012=1, v168=0, v316=0)
        # node->wpa_sm was the arena fill (0xed2d8deb), which wpa_ap_get_peer_spp_msg would
        # dereference: give it a station with a state machine, as the old stub assumed.
        yield mk_nj(max_c=12, at11=1, b172=0, mesh=1, n761=0, v316=1, w36=1, sta_sm=arena + 0x1f80)
        yield mk_nj(mac=b"\xff\xff\xff\xff\xff\x00")
        yield mk_nj(max_c=2, found=0, found_slot=2)
        yield mk_nj(max_c=10, found=0, found_slot=10)
        yield mk_nj(max_c=2, found=0, found_slot=0)
        yield mk_nj(mesh=1, n761=7, n1012=1)
        yield mk_nj(mesh=0x01000000, n761=7, n1012=1)
        yield mk_nj(v168=3, n12=0x31)
        yield mk_nj(v168=0, n12=0x01000000)
        # Secured SoftAP join (hostap_priv set, wpa_ap_join succeeds) reaching the SPP query:
        # a station with a WPA state machine (outputs written) and one without (untouched,
        # so the caller's zero-initialised flags reach ieee80211_amsdu_negotiate).
        yield mk_nj(b172=2, mesh=0, n1012=1, v168=0, v316=1, w36=1, sta_sm=arena + 0x1f80)
        yield mk_nj(b172=2, mesh=0, n1012=1, v168=0, v316=1, w36=1, sta_sm=0)
        yield mk_nj(b172=2, mesh=0, n1012=1, v168=0, v316=1, w36=1, sta_sm="no-sta")
        return
    if name == "cnx_auth_done":
        vap, bss, owe, wpa, mnvs = arena + 0x1400, arena + 0x1600, arena + 0x1a00, arena + 0x1b00, arena + 0x1c00
        m1, m2 = b"\x11\x22\x33\x44\x55\x66", b"\xaa\xbb\xcc\xdd\xee\xff"
        def mk_ad(has_b=1, b12=0, n1045=0, n863=0, owe_m=0, o84=0, o85=0, sret=0,
                  b172=0, ic508=0, ic509=1, ic510=2, b651=0, ic656=0,
                  m4=0, m8=0, mm4=0, coex=0, n146=0, mesh=0, mps=0,
                  owe_bssid=None):
            return case((), [
                *base, (ic + 16, pack("<I", vap)), (ic + 116, pack("<I", mesh)),
                (ic + 436, pack("<I", wpa)), (wpa + 12, pack("<I", w28.CALLBACK_ADDRS["wpa_cb_12"])),
                (ic + 508, bytes([ic508, ic509, ic510, 0, 1])), (ic + 516, pack("<H", 1)),
                (ic + 533, b"\x00"), (ic + 656, bytes([ic656])),
                (arena + 0x84c, pack("<I", mnvs)),
                (mnvs - 4, pack("<I", mm4)), (mnvs + 4, pack("<II", m4, m8)),
                (arena + 0x3be8, pack("<I", mps)),
                (cnxmgr + 0xfe0, pack("<I", bss)),
                (vap + 156, m1), (vap + 228, pack("<I", bss if has_b else 0)),
                (bss + 4, m1), (bss + 12, pack("<I", b12)), (bss + 38, pack("<H", 0xc003)),
                (bss + 164, pack("<b", -45)), (bss + 171, bytes([6, b172])), (bss + 651, bytes([b651])),
                (nvs + 4, pack("<I", 4) + b"SSID"), (nvs + 146, bytes([n146])),
                (nvs + 863, bytes([n863])), (nvs + 1045, bytes([n1045])),
                (owe, pack("<I", 3) + b"OWE"),
                (owe + 72, owe_bssid if owe_bssid is not None else (m1 if owe_m else m2)),
                (owe + 84, bytes([o84, o85])),
                (w28.RET_MAP["sta_get_owe_data"], pack("<I", owe)),
                (w28.RET_MAP["wifi_nvs_set"], pack("<I", sret)),
                (w28.RET_MAP["osi_coex_cb"], pack("<I", coex)),
            ])
        yield mk_ad(has_b=0)
        yield mk_ad(b12=1)
        yield mk_ad(n1045=1, n863=1, b172=1)
        yield mk_ad(n1045=1, n863=0, owe_m=0, b172=2)
        yield mk_ad(n1045=1, n863=0, owe_m=1, o84=0, o85=0)
        yield mk_ad(n1045=1, n863=0, owe_bssid=m1[:5] + b"\x67",
                    o84=1, o85=1)
        yield mk_ad(n1045=1, n863=0, owe_m=1, o84=1, o85=0)
        yield mk_ad(n1045=1, n863=0, owe_m=1, o84=1, o85=1, sret=1)
        yield mk_ad(n1045=1, n863=0, owe_m=1, o84=1, o85=1, sret=0, m4=1, m8=2, n146=1, mesh=1, mps=1)
        yield mk_ad(ic510=6, ic508=6, ic656=1, m4=1, m8=1, coex=1, mesh=1, mps=0)
        yield mk_ad(m4=0, m8=2, mm4=1)
        yield mk_ad(m4=0x01000000, m8=2)
        yield mk_ad(ic510=2, ic508=6, ic656=0, ic509=0)
        for v509 in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19):
            yield mk_ad(ic509=v509, ic510=1 if v509 in (4, 5, 8, 14) else 2,
                        b651=2 if v509 in (5, 8, 14) else (16 if v509 == 4 else (14 if v509 == 10 else 5)))
        yield mk_ad(ic509=4, ic510=2, b651=5)
        yield mk_ad(ic509=4, ic510=2, b651=3)
        yield mk_ad(ic509=10, ic510=2, b651=5)
        yield mk_ad(ic509=10, ic510=2, b651=16)
        yield mk_ad(ic509=10, ic510=2, b651=1)
        yield mk_ad(ic509=5, ic510=2, b651=3)
        yield mk_ad(ic509=8, ic510=2, b651=3)
        yield mk_ad(ic509=14, ic510=2, b651=3)
        return
    return FALLTHROUGH
