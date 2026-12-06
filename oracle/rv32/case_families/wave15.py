# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave15', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave15_callbacks as w15
    osi = arena + 0x2000
    lock_val = 0x55aa1234
    osi_base = [
        (arena + 0x840, pack("<I", osi)),
        (arena + 0x844, pack("<I", lock_val)),
        (osi + 84, pack("<I", w15.cb_addr("osi_lock_cb"))),
        (osi + 88, pack("<I", w15.cb_addr("osi_unlock_cb"))),
        (osi + 176, pack("<I", w15.cb_addr("osi_free_cb"))),
        (osi + 360, pack("<I", w15.cb_addr("osi_malloc_cb"))),
        (osi + 372, pack("<I", w15.cb_addr("osi_zalloc_cb"))),
    ]
    if name == "ieee80211w_get_active_igtk_key_id":
        for ifx in (0, 1, 2):
            yield case((ifx,), [(arena + 0x3ef0, pack("<H", 4)), (arena + 0x3ef4, pack("<H", 5))])
        return
    if name == "ieee80211w_get_igtk_from_keyidx":
        for ifx in (0, 1, 2):
            for idx in (3, 4, 5, 6):
                yield case((ifx, idx), [])
        return
    if name == "esp_wifi_set_igtk_internal":
        igtk = arena + 0x1000
        for ifx, hdr in ((0, b"\x04\x00"), (0, b"\x05\x00"), (0, b"\x00\x04"), (0, b"\x00\x05"), (0, b"\x06\x00"),
                         (1, b"\x04\x00"), (1, b"\x05\x00"), (1, b"\x06\x00"), (2, b"\x04\x00")):
            yield case((ifx, igtk), [(igtk, hdr + bytes(range(38)))])
        return
    if name == "esp_wifi_sta_disable_wpa2_authmode_internal":
        for v in (0, 1, 2):
            yield case((), [(nvs + 1046, bytes([v])), (nvs + 8, b"MySSID\x00")])
        return
    if name in ("esp_wifi_set_wps_cb_internal", "esp_wifi_set_rssi_threshold"):
        buf = arena + 0x1400
        arg = arena + 0x1000 if name == "esp_wifi_set_wps_cb_internal" else (-75 & 0xffffffff)
        yield case((arg,), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 0))])
        yield case((arg,), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 1)), (w15.ZALLOC_RET, pack("<I", 0))])
        yield case((arg,), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 1)), (w15.ZALLOC_RET, pack("<I", buf)), (w15.IOCTL_RET, pack("<i", 0))])
        return
    if name == "esp_wifi_get_sta_key_internal":
        p_ifx, p_alg, p_addr, p_kidx, p_key = arena + 0x1000, arena + 0x1010, arena + 0x1020, arena + 0x1030, arena + 0x1040
        base_k = [(p_kidx, pack("<i", 2))]
        yield case((p_ifx, p_alg, p_addr, p_kidx, p_key, 16, 0), [*base_k, (w15.HW_KEY_IDX_RET, pack("<i", 0))])
        yield case((p_ifx, p_alg, p_addr, p_kidx, p_key, 16, 16), [*base_k, (w15.HW_KEY_IDX_RET, pack("<i", 1))])
        yield case((p_ifx, p_alg, p_addr, p_kidx, p_key, 16, 16), [*base_k, (w15.HW_KEY_IDX_RET, pack("<i", 0))])
        return
    if name == "esp_wifi_sta_get_bss_channel_internal":
        buf = arena + 0x1400
        yield case((arena + 0x1000,), [*osi_base, (ic + 16, pack("<I", 0))])
        yield case((0,), [*osi_base, (ic + 16, pack("<I", arena + 0x1100))])
        yield case((arena + 0x1000,), [*osi_base, (ic + 16, pack("<I", arena + 0x1100)), (w15.ZALLOC_RET, pack("<I", 0))])
        yield case((arena + 0x1000,), [*osi_base, (ic + 16, pack("<I", arena + 0x1100)), (w15.ZALLOC_RET, pack("<I", buf))])
        return
    if name == "esp_wifi_set_sta_key_internal":
        addr, seq, key = arena + 0x1000, arena + 0x1020, arena + 0x1040
        for flag in (16, 0, 32 | 1, 32 | 4, 32 | 8):
            yield case((3, addr, 1, 5, seq, 8, key, 16, flag), [
                (w15.HW_KEY_IDX_RET, pack("<i", 2)),
                (w15.INSTALL_KEY_RET, pack("<i", 0)),
            ])
        return
    if name == "esp_wifi_register_mgmt_frame_internal":
        buf = arena + 0x1400
        yield case((0xd0, 0x04), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 0))])
        yield case((0xd0, 0x04), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 1)), (w15.ZALLOC_RET, pack("<I", 0))])
        yield case((0xd0, 0x04), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 1)), (w15.ZALLOC_RET, pack("<I", buf)), (w15.IOCTL_RET, pack("<i", 0))])
        return
    if name == "wifi_sta_get_bss_channel_process":
        arg, out, bssid, rc = arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1400
        yield case((arg,), [(arg + 12, pack("<I", 0))])
        yield case((arg,), [(arg + 12, pack("<I", out)), (arg + 20, pack("<I", 0))])
        yield case((arg,), [(arg + 12, pack("<I", out)), (arg + 20, pack("<I", bssid)), (ic + 16, pack("<I", 0))])
        yield case((arg,), [(arg + 12, pack("<I", out)), (arg + 20, pack("<I", bssid)), (ic + 16, pack("<I", arena + 0x1800)), (w15.RC_SEARCH_RET, pack("<I", 0))])
        yield case((arg,), [(arg + 12, pack("<I", out)), (arg + 20, pack("<I", bssid)), (ic + 16, pack("<I", arena + 0x1800)), (w15.RC_SEARCH_RET, pack("<I", rc)), (rc + 170, bytes([0x99, 0x06]))])
        return
    if name == "esp_wifi_ap_deauth_internal":
        buf, mac = arena + 0x1400, arena + 0x1000
        yield case((mac, 3), [*osi_base, (ic + 116, pack("<I", 1)), (w15.MESH_DEAUTH_RET, pack("<i", 0))])
        yield case((0, 3), [*osi_base, (ic + 116, pack("<I", 0))])
        yield case((mac, 3), [*osi_base, (ic + 116, pack("<I", 0)), (w15.ZALLOC_RET, pack("<I", 0))])
        yield case((mac, 3), [*osi_base, (ic + 116, pack("<I", 0)), (w15.ZALLOC_RET, pack("<I", buf))])
        return
    if name in ("esp_wifi_sta_wpa2_ent_enable_internal", "esp_wifi_sta_wpa2_ent_disable_internal"):
        buf, param = arena + 0x1400, arena + 0x1000
        yield case((0,), osi_base)
        yield case((param,), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 0))])
        yield case((param,), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 1)), (w15.ZALLOC_RET, pack("<I", 0))])
        yield case((param,), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 1)), (w15.ZALLOC_RET, pack("<I", buf)), (w15.IOCTL_RET, pack("<i", 0))])
        return
    if name == "esp_wifi_set_appie_internal":
        buf, ie = arena + 0x1400, arena + 0x1000
        yield case((2, ie, 32, 1), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 0))])
        yield case((2, ie, 32, 1), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 1)), (w15.ZALLOC_RET, pack("<I", 0))])
        yield case((2, ie, 32, 1), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 1)), (w15.ZALLOC_RET, pack("<I", buf)), (w15.IOCTL_RET, pack("<i", 0))])
        return
    if name == "esp_wifi_get_assoc_bssid_internal":
        out, vap, bss = arena + 0x1000, arena + 0x1200, arena + 0x1400
        yield case((out,), [*osi_base, (ic + 16, pack("<I", 0))])
        yield case((out,), [*osi_base, (ic + 16, pack("<I", vap)), (vap + 152, pack("<I", 4))])
        yield case((out,), [*osi_base, (ic + 16, pack("<I", vap)), (vap + 152, pack("<I", 5)), (vap + 228, pack("<I", 0))])
        yield case((out,), [*osi_base, (ic + 16, pack("<I", vap)), (vap + 152, pack("<I", 5)), (vap + 228, pack("<I", bss)), (bss + 4, b"\x11\x22\x33\x44\x55\x66")])
        return
    if name == "esp_wifi_wpa_ptk_init_done_internal":
        node, mac = arena + 0x1000, arena + 0x1800
        for mesh in (0, 1):
            yield case((mac,), [
                (ic + 116, pack("<I", mesh)),
                (w15.NODE_SEARCH_RET, pack("<I", node)),
                (node + 4, b"\xaa\xbb\xcc\xdd\xee\xff"),
                (node + 12, pack("<I", 0x02000000)),
                (node + 36, bytes([9])),
                (node + 38, pack("<H", 3)),
                (node + 761, bytes([0x42])),
            ])
        return
    if name == "esp_wifi_sta_get_ie":
        bssid, rc = arena + 0x1000, arena + 0x1200
        yield case((bssid, 48), [(ic + 16, pack("<I", 0))])
        yield case((bssid, 48), [(ic + 16, pack("<I", arena + 0x1100)), (w15.RC_SEARCH_RET, pack("<I", 0))])
        for eid in (41, 42, 43, 48, 244, 50, 250):
            yield case((bssid, eid), [
                (ic + 16, pack("<I", arena + 0x1100)),
                (w15.RC_SEARCH_RET, pack("<I", rc)),
                (rc + 824, pack("<I", 0x402000)),
                (rc + 952, pack("<II", 0x402100, 0x402200)),
            ])
        return
    if name in ("esp_wifi_remain_on_channel", "esp_wifi_send_mgmt_frm_internal", "esp_wifi_action_tx_req"):
        req, buf = arena + 0x1000, arena + 0x1400
        yield case((req,), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 0))])
        yield case((0,), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 1))])
        yield case((req,), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 1)), (req, pack("<I", 3))])
        # ifx=1 invalid mode (mode=1) and valid mode (mode=2); ifx=0 invalid mode (mode=2) and valid mode (mode=1); ifx=2 valid
        for ifx, mode in ((1, 1), (1, 2), (0, 2), (0, 1), (2, 0)):
            req_bytes = pack("<III", ifx, 0x11223344, 16) + bytes(range(24))
            yield case((req,), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 1)), (nvs, bytes([mode])), (req, req_bytes), (w15.ZALLOC_RET, pack("<I", buf)), (w15.IOCTL_RET, pack("<i", 0))])
        # zalloc fail
        req_ok = pack("<III", 0, 0x11223344, 16) + bytes(range(24))
        yield case((req,), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 1)), (nvs, bytes([1])), (req, req_ok), (w15.ZALLOC_RET, pack("<I", 0))])
        if name == "esp_wifi_action_tx_req":
            # all-zero dest MAC at req+4..req+10
            req_z = pack("<I", 0) + b"\x00" * 8 + bytes(range(16))
            yield case((req,), [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 1)), (nvs, bytes([1])), (req, req_z)])
            ok = [*osi_base, (w15.WIFI_INIT_RET, pack("<I", 1)), (w15.ZALLOC_RET, pack("<I", buf)),
                  (w15.IOCTL_RET, pack("<i", 0))]
            # Out-of-range interface values with one nonzero byte above bit 7, each
            # rejected only if that byte is assembled into its own position (including
            # 0x80 in the top byte, which a wider shift would push out of the word).
            for ifx in (0x100, 0x200, 0x10000, 0x40000, 0x1000000, 0x80000000, 0x01000101):
                yield case((req,), [*ok, (nvs, bytes([3])),
                                    (req, pack("<I", ifx) + bytes([2, 0x11, 0x22, 0x33, 0x44, 0x55]) + bytes(range(22)))])
            # APSTA (3) and NULL (0) opmodes for the AP and STA interfaces.
            for ifx, mode in ((1, 3), (0, 3), (1, 0), (0, 0)):
                yield case((req,), [*ok, (nvs, bytes([mode])),
                                    (req, pack("<I", ifx) + bytes([2, 0x11, 0x22, 0x33, 0x44, 0x55]) + bytes(range(22)))])
            # Destination MAC zero except its last byte, and all zero followed by a
            # nonzero byte: the comparison covers exactly six bytes.
            for mac_tail in (bytes(5) + b"\x01" + b"\x00\x00", bytes(6) + b"\x5a\xa5"):
                yield case((req,), [*ok, (nvs, bytes([1])), (req, pack("<I", 0) + mac_tail + bytes(range(20)))])
        return
    if name == "ppInstallKey":
        addr, seq, key, mem = arena + 0x1000, arena + 0x1020, arena + 0x1040, arena + 0x1200
        base_p = [*osi_base, (seq, b"\x01\x02\x03\x04\x05\x06\x07\x08"), (key, bytes(range(16))), (ic + 516, pack("<H", 0)), (w15.GET_SPP_RET, pack("<I", 1))]
        # set_tx=0 (returns after ic_set_key) with hw_idx=1 (calls set_sta_gtk_index)
        yield case((3, addr, 1, 0, seq, 8, key, 16, 1), base_p)
        # set_tx=2 (skips ic_del_key/ic_set_key), malloc fails
        yield case((3, addr, 1, 2, seq, 8, key, 16, 4), [*base_p, (w15.MALLOC_RET, pack("<I", 0))])
        # set_tx=1, malloc succeeds, all algs (1=wep, 2=tkip, 3=ccmp, 4=sms4, 5=wep, 6=other, 9=gcmp, 10=oob)
        for alg in (1, 2, 3, 4, 5, 6, 9, 10):
            yield case((alg, addr, 2, 1, seq, 8, key, 16, 4), [*base_p, (w15.MALLOC_RET, pack("<I", mem))])
        return
    if name == "esp_wifi_set_ap_key_internal":
        addr_u, addr_m, key, mem = arena + 0x1000, arena + 0x1010, arena + 0x1040, arena + 0x1200
        base_a = [*osi_base, (addr_u, b"\x00\x11\x22\x33\x44\x55"), (addr_m, b"\x01\x11\x22\x33\x44\x55"),
                  (key, bytes(range(32))), (w15.GET_PTK_RET, pack("<I", 3)), (w15.GET_SPP_RET, pack("<I", 1))]
        # alg=0 (delete key), both key slot NULL and non-NULL, unicast (calls get_ptk) and multicast (calls set_gtk)
        yield case((0, addr_m, 1, key, 16), [*base_a, (ic + (2 + 80) * 4, pack("<I", 0))])
        yield case((0, addr_u, 1, key, 16), [*base_a, (ic + (3 + 80) * 4, pack("<I", arena + 0x1800))])
        # alg=1 (wep unicast -> idx+8), malloc fails
        yield case((1, addr_u, 1, key, 16), [*base_a, (w15.MALLOC_RET, pack("<I", 0))])
        # alg in (1, 2, 3, 5, 6, 9) with malloc ok
        for alg in (1, 2, 3, 5, 6, 9):
            yield case((alg, addr_u, 1, key, 32 if alg == 2 else 16), [*base_a, (w15.MALLOC_RET, pack("<I", mem))])
        return
    if name == "wifi_set_rx_policy":
        vap, ic0, bss = arena + 0x1000, arena + 0x1200, arena + 0x2400
        offchan = arena + 0x3d40  # g_offchan_ctx; verify.py places it here since 5123fbe
        # ic0 + 4096 - 32 = ic0 + 4064 points to bss
        base_rx = [
            (ic, pack("<I", ic0)),
            (ic + 16, pack("<I", vap)),
            (ic0 + 4064, pack("<I", bss)),
            (ic + 688, bytes([3])),
            (offchan + 8, bytes([1])),
        ]
        for pol in (0, 1, 2, 3, 5, 7, 8, 9, 10, 14):
            yield case((pol,), base_rx)
        # pol=4 with vap[152] != 5 and == 5 (mesh 0 and 1)
        yield case((4,), [*base_rx, (vap + 152, pack("<I", 0))])
        yield case((4,), [*base_rx, (vap + 152, pack("<I", 5)), (ic + 116, pack("<I", 0))])
        yield case((6,), [*base_rx, (ic + 116, pack("<I", 1))])
        # pol=13 with g_offchan_ctx[25] == 0 and == 1
        yield case((13,), [*base_rx, (offchan + 25, bytes([0]))])
        yield case((13,), [*base_rx, (offchan + 25, bytes([1]))])
        return
    if name == "esp_wifi_op_class_supported_internal":
        mask = arena + 0x1000
        base_op = [
            (w15.CC_WORD_VAL, pack("<I", 0x5355)),  # "US"
            (w15.REGDOMAIN_RET, pack("<I", arena + 0x1100)),
            (w15.BAND_MODE_VAL, pack("<I", 1)),
            (w15.CHAN_MAX_VAL, pack("<I", 200)),
            (w15.MAX_BW_RET, pack("<I", 40)),
            (w15.CH_BAND_RET, pack("<I", 1)),
            (mask, pack("<H", 0)),
        ]
        # Early exits: op_class 115..130 (include 130 to catch mutant 15->14); op_class 81 with band_mode=2
        yield case((115, 1, 11, 1, 0, mask), base_op)
        yield case((130, 1, 11, 1, 0, mask), base_op)
        yield case((81, 1, 11, 1, 0, mask), [*base_op, (w15.BAND_MODE_VAL, pack("<I", 2))])
        # op_class 81 with band_mode=1, bw=0 (in_range)
        yield case((81, 1, 3, 1, 0, mask), base_op)
        # bw=4 (bw-1 > 2), bw=3 (not 1 or 2), max_bw=1 (<=1)
        yield case((81, 1, 1, 1, 4, mask), base_op)
        yield case((81, 1, 1, 1, 3, mask), base_op)
        yield case((81, 1, 1, 1, 1, mask), [*base_op, (w15.MAX_BW_RET, pack("<I", 1))])
        # bw=1 across all channel ranges (1..14, 36..64 aligned & unaligned, 100..144 aligned & unaligned, 149..177 aligned & unaligned, >177)
        for sc, ec, st in ((1, 14, 1), (36, 65, 1), (100, 145, 1), (149, 178, 1), (180, 182, 1)):
            yield case((131, sc, ec, st, 1, mask), base_op)
            yield case((131, sc, ec, st, 2, mask), base_op)
        # Not in range (CHAN_MAX_VAL=0): ch_band != 1 and ch_band == 1 across all ranges
        yield case((131, 1, 2, 1, 1, mask), [*base_op, (w15.CHAN_MAX_VAL, pack("<I", 0)), (w15.CH_BAND_RET, pack("<I", 2))])
        for sc, ec, st in ((1, 14, 1), (36, 65, 1), (100, 145, 1), (149, 178, 1), (180, 182, 1)):
            yield case((131, sc, ec, st, 1, mask), [*base_op, (w15.CHAN_MAX_VAL, pack("<I", 0)), (w15.CH_BAND_RET, pack("<I", 1))])
        # 2.4 GHz classes 82 and 84 (the upper edge) are refused in 5 GHz-only
        # band mode, and accepted in dual-band mode 3; a 40 MHz request where
        # the regdomain allows exactly 2 (HT40) must still be accepted.
        for op in (82, 84):
            yield case((op, 1, 3, 1, 0, mask), [*base_op, (w15.BAND_MODE_VAL, pack("<I", 2))])
            yield case((op, 1, 3, 1, 0, mask), [*base_op, (w15.BAND_MODE_VAL, pack("<I", 3))])
        yield case((83, 1, 9, 1, 1, mask), [*base_op, (w15.MAX_BW_RET, pack("<I", 2))])
        yield case((116, 36, 48, 4, 1, mask), base_op)
        return
    return
    return FALLTHROUGH
