# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave16', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave16_callbacks as w16
    osi = arena + 0x2000
    lock_val = 0x55aa1234
    osi_base = [
        (arena + 0x840, pack("<I", osi)),
        (arena + 0x844, pack("<I", lock_val)),
        (arena + 0x890, pack("<I", 0x12345678)),  # simulated MMIO 0x60035000
        (osi + 84, pack("<I", w16.cb_addr("osi_lock_cb"))),
        (osi + 88, pack("<I", w16.cb_addr("osi_unlock_cb"))),
        (osi + 176, pack("<I", w16.cb_addr("osi_free_cb"))),
        (osi + 188, pack("<I", w16.cb_addr("osi_random_cb"))),
        (osi + 360, pack("<I", w16.cb_addr("osi_malloc_cb"))),
        (osi + 372, pack("<I", w16.cb_addr("osi_zalloc_cb"))),
    ]
    if name == "ieee80211_public_action_recv_mesh_awake":
        frm = arena + 0x1000
        yield case((0, 0, frm, frm + 20), [(arena + 0x3b00 + 172, pack("<I", 0))])
        yield case((0, 0, frm, frm + 20), [(arena + 0x3b00 + 172, pack("<I", w16.cb_addr("mesh_recv_cb")))])
        return
    if name == "ieee80211_mesh_quick_init":
        cb = w16.cb_addr("mesh_init_arg_cb")
        buf = arena + 0x1200
        yield case((0, 0x401000, 1), osi_base)
        yield case((cb, 0, 1), osi_base)
        yield case((cb, 0x401000, 1), [*osi_base, (ic + 116, pack("<I", 1))])
        yield case((cb, 0x401000, 1), [*osi_base, (ic + 116, pack("<I", 0)), (w16.ZALLOC_RET, pack("<I", 0))])
        for ps in (0, 1):
            yield case((cb, 0x401000, 2), [
                *osi_base, (ic + 116, pack("<I", 0)),
                (w16.ZALLOC_RET, pack("<I", buf)),
                (arena + 0x3be8, pack("<I", ps)),
            ])
        return
    if name == "ieee80211_mesh_quick_deinit":
        cb = w16.cb_addr("mesh_deinit_arg_cb")
        yield case((cb,), [*osi_base, (ic + 116, pack("<I", 0))])
        yield case((0,), [*osi_base, (ic + 116, pack("<I", arena + 0x1200))])
        yield case((cb,), [*osi_base, (ic + 116, pack("<I", arena + 0x1200))])
        return
    if name == "ieee80211_vnd_mesh_update_beacon":
        yield case((0,), osi_base)
        yield case((1,), osi_base)
        return
    if name == "ieee80211_vnd_mesh_fully_associated":
        ap = arena + 0x1000
        yield case((1,), [(ic + 20, pack("<I", 0)), (nvs + 1014, bytes([2]))])
        yield case((1,), [(ic + 20, pack("<I", ap)), (nvs + 1014, bytes([0]))])
        yield case((2,), [
            (ic + 20, pack("<I", ap)), (nvs + 1014, bytes([12])),
            (ap + 240, b"\x00" * 40), (ap + 240, pack("<II", 0x402000, 0)),
            (ap + 560, pack("<II", 0, 0x402100)),
        ])
        yield case((3,), [
            (ic + 20, pack("<I", ap)), (nvs + 1014, bytes([12])),
            (ap + 240, b"\x00" * 40), (ap + 240, pack("<I", 0x402000)),
            (ap + 560, pack("<II", 0, 0)),
        ])
        return
    if name == "is_esp_mesh_assoc":
        ie = arena + 0x1000
        for topo, oui_b in ((1, b"\x18\xfe\x34\x0d"), (0, b"\x18\xfe\x34\x01")):
            # too short (len<=3)
            yield case((ie,), [(arena + 0x3be0, pack("<I", topo)), (ie, bytes([221, 3]) + oui_b)])
            # wrong OUI
            yield case((ie,), [(arena + 0x3be0, pack("<I", topo)), (ie, bytes([221, 69, 1, 2, 3, 4]))])
            # len <= 6
            yield case((ie,), [(arena + 0x3be0, pack("<I", topo)), (ie, bytes([221, 6]) + oui_b + b"\x02")])
            # wrong version
            yield case((ie,), [(arena + 0x3be0, pack("<I", topo)), (arena + 0x3be8, pack("<I", 0)), (ie, bytes([221, 69]) + oui_b + b"\x04")])
            # valid version (ps=0 -> b6>>1 == 1; ps=1 -> b6>>1 == 2), len=69 and len=68
            for ps, b6, ln in ((0, 2, 69), (1, 4, 69), (0, 2, 68)):
                yield case((ie,), [(arena + 0x3be0, pack("<I", topo)), (arena + 0x3be8, pack("<I", ps)), (ie, bytes([221, ln]) + oui_b + bytes([b6]))])
        return
    if name == "ieee80211_public_action_send_mesh_awake":
        vap, bss, eb, desc, pkt = arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1300, arena + 0x1400
        base_s = [
            (ic + 16, pack("<I", vap)),
            (vap + 228, pack("<I", bss)),
            (eb + 4, pack("<I", desc)),
            (desc, pack("<II", 0, pkt)),
            (w16.MGT_FRM_VAL, pack("<I", pkt + 24)),
            (w16.SEND_CB_RET, pack("<I", pkt + 44)),
        ]
        # send_cb == NULL
        yield case((1, 2, 3), [*base_s, (arena + 0x3b00 + 168, pack("<I", 0))])
        # bss == NULL
        yield case((1, 2, 3), [*base_s, (arena + 0x3b00 + 168, pack("<I", w16.cb_addr("mesh_send_cb"))), (vap + 228, pack("<I", 0))])
        # getmgtframe returns NULL
        yield case((1, 2, 3), [*base_s, (arena + 0x3b00 + 168, pack("<I", w16.cb_addr("mesh_send_cb"))), (w16.MGT_EB_RET, pack("<I", 0))])
        # success, home_chan=0 and home_chan=1
        for hc in (0, 1):
            yield case((1, 2, 3), [
                *base_s,
                (arena + 0x3b00 + 168, pack("<I", w16.cb_addr("mesh_send_cb"))),
                (w16.MGT_EB_RET, pack("<I", eb)),
                (w16.HOME_CHAN_RET, pack("<I", hc)),
            ])
        # Appended (cases above unchanged): a reused descriptor whose first word
        # still holds a buffer size (0x54), a stale length with bit 12 set and
        # flag bits 24 and 29, and a writer end that leaves an odd body length.
        for word, end in ((0x21001054, pkt + 45), (0x3f7ff0fc, pkt + 44)):
            yield case((1, 2, 3), [
                *base_s,
                (desc, pack("<II", word, pkt)),
                (w16.SEND_CB_RET, pack("<I", end)),
                (arena + 0x3b00 + 168, pack("<I", w16.cb_addr("mesh_send_cb"))),
                (w16.MGT_EB_RET, pack("<I", eb)),
                (w16.HOME_CHAN_RET, pack("<I", 1)),
            ])
        return
    if name == "get_iav_key":
        yield case((0,), [(arena + 0x3d00, pack("<I", w16.cb_addr("get_key_fn_cb")))])
        yield case((arena + 0x1000,), [(arena + 0x3d00, pack("<I", 0))])
        yield case((arena + 0x1000,), [(arena + 0x3d00, pack("<I", w16.cb_addr("get_key_fn_cb"))), (w16.GET_KEY_RET, pack("<I", 0x402222))])
        return
    if name in ("register_ieee80211_action_vendor_get_key_cb", "register_ieee80211_action_vendor_spec_cb"):
        yield case((0,), [])
        yield case((0x42001234,), [])
        return
    if name in ("unregister_ieee80211_action_vendor_get_key_cb", "unregister_ieee80211_action_vendor_spec_cb"):
        yield case((), [(arena + 0x3d00, pack("<I", 0x42001234)), (arena + 0x3d0c, pack("<I", 0x42005678))])
        return
    if name == "ieee80211_add_action_vendor_spec_esp":
        buf = arena + 0x1000
        # First random matches avs_tx_content -> loops once; second differs -> exits!
        yield case((buf, 0), [(arena + 0x3d04, pack("<I", 0x1234)), (w16.RAND_STATE, pack("<I", 0x1234))])
        yield case((buf, 1), [(arena + 0x3d04, pack("<I", 0x9999)), (w16.RAND_STATE, pack("<I", 0x1234))])
        return
    if name == "ieee80211_alloc_action_vendor_spec":
        eb, desc, pkt, key, ciph, data = arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1400, arena + 0x1500, arena + 0x1600
        base_al = [
            (eb + 4, pack("<I", desc)), (desc + 4, pack("<I", pkt)),
            (w16.ROUNDUP_RET, pack("<I", 128)),
            (w16.AVS_ADD_RET, pack("<I", pkt + 40)),
            (w16.ESPNOW_END_RET, pack("<I", pkt + 64)),
            (ciph + 4, pack("<I", 8)),
            (key + 160, pack("<I", ciph)),
            (key + 152, pack("<II", 0xffffffff, 0x00010002)),
            (key + 185, bytes([2])),
        ]
        # alloc_tx_buf fails
        yield case((0, 0, data, 100, 0), [*base_al, (w16.TX_BUF_RET, pack("<I", 0))])
        # key=NULL, len<=250 and len>250
        yield case((0, 0, data, 100, 0), [*base_al, (w16.TX_BUF_RET, pack("<I", eb))])
        yield case((0, 0, data, 300, 0), [*base_al, (w16.TX_BUF_RET, pack("<I", eb))])
        # key!=NULL with key[160]==NULL
        yield case((0, 0, data, 50, key), [*base_al, (key + 160, pack("<I", 0)), (w16.TX_BUF_RET, pack("<I", eb))])
        # key!=NULL with key[160]!=NULL (encrypted, exercises 64-bit PN increment carry)
        yield case((0, 0, data, 50, key), [*base_al, (w16.TX_BUF_RET, pack("<I", eb))])
        # ESP-NOW v2 payload lengths around the 250-byte IE split: exactly 250 (one IE),
        # 251 (two IEs, (251+249)/250 exact), 500 ((500+249)/250 just below 3) and 501.
        for ln in (250, 251, 500, 501):
            yield case((0, 0, data, ln, 0), [*base_al, (w16.TX_BUF_RET, pack("<I", eb))])
        # Encrypted, no carry, distinct bytes in every PN position (48-bit PN, so the
        # high word's top half stays zero) and a different key index at +185.
        yield case((0, 0, data, 251, key), [
            *base_al, (w16.TX_BUF_RET, pack("<I", eb)),
            (key + 152, pack("<II", 0x12345677, 0x00009abc)), (key + 185, bytes([1])),
        ])
        return
    if name == "ieee80211_construct_action_vendor_spec":
        vap, ap, bss, bss2, node, eb, desc, txinfo, pkt, key, ciph, out_eb, rate_cfg = (
            arena + 0x1000, arena + 0x1200, arena + 0x1400, arena + 0x1500, arena + 0x1600,
            arena + 0x1700, arena + 0x1800, arena + 0x1900, arena + 0x1a00,
            arena + 0x1c00, arena + 0x1d00, arena + 0x1e00, arena + 0x1e80,
        )
        mac_u, mac_m = arena + 0x1f00, arena + 0x1f10
        base_c = [
            *osi_base,
            (arena + 0x3d20, b"\xff\xff\xff\xff\xff\xff"),
            (mac_u, b"\x00\x11\x22\x33\x44\x55"),
            (mac_m, b"\x01\x11\x22\x33\x44\x55"),
            (ic + 16, pack("<I", vap)), (ic + 20, pack("<I", ap)),
            (ic + 116, pack("<I", 0)),
            (ic + 666, bytes([2, 2, 0, 0, 2, 1])),
            (vap + 228, pack("<I", bss)), (vap + 232, pack("<I", bss2)),
            (vap + 312, pack("<I", 0)), (vap + 340, bytes([4])),
            (ap + 236, pack("<I", bss2)), (ap + 312, pack("<I", 0)),
            (bss + 4, b"\x00\x11\x22\x33\x44\x55"), (bss + 206, pack("<H", 10)),
            (bss2 + 206, pack("<H", 20)), (node + 206, pack("<H", 30)),
            (eb + 4, pack("<I", desc)), (eb + 20, pack("<HH", 24, 32)), (eb + 44, pack("<I", txinfo)),
            (desc, pack("<II", 0, pkt)), (txinfo, pack("<I", 0)),
            (key, bytes([3])), (key + 160, pack("<I", ciph)), (ciph, pack("<I", 2)),
            (rate_cfg, pack("<II", 5, 11)),
            (w16.BAND_RET, pack("<I", 1)),
            (w16.GET_KEY_RET, pack("<I", 0)),
            (w16.ALLOC_AVS_RET, pack("<I", eb)),
            (w16.SCHED_RET, pack("<I", 0x1234)),
            (w16.RATE_RET, pack("<I", 0x0b)),
            (w16.ESPNOW_INIT_RET, pack("<I", 0)),
            (w16.OSI_RAND_RET, pack("<I", 0x4567)),
            (arena + 0x3740 + 97, bytes([0])),
        ]
        # invalid ifx=2; ifx=0 with vap=NULL; ifx=1 with ap=NULL
        yield case((2, mac_u, 0, 10, 0, 0, out_eb), base_c)
        yield case((0, mac_u, 0, 10, 0, 0, out_eb), [*base_c, (ic + 16, pack("<I", 0))])
        yield case((1, mac_u, 0, 10, 0, 0, out_eb), [*base_c, (ic + 20, pack("<I", 0))])
        # alloc fails
        yield case((0, mac_u, 0, 10, 0, 0, out_eb), [*base_c, (w16.ALLOC_AVS_RET, pack("<I", 0))])
        # ifx=0, bss matches mac_u, key!=NULL, txinfo has 0x40000, wait_ack=1, rate_cfg!=NULL (phymode=5), band=1, vap[340]=4
        yield case((0, mac_u, 0, 10, 1, rate_cfg, out_eb), [
            *base_c, (w16.GET_KEY_RET, pack("<I", key)), (txinfo, pack("<I", 0x40000)),
        ])
        # ifx=0, bss NULL -> uses bss2, mac_m (multicast), vap[340]!=4, rate_cfg phymode!=5, band=2 (ic[671]=2 so a5=1 hits 0x2c2!)
        yield case((0, mac_m, 0, 10, 0, rate_cfg, out_eb), [
            *base_c, (vap + 228, pack("<I", 0)), (vap + 340, bytes([1])),
            (rate_cfg, pack("<II", 1, 11)), (w16.BAND_RET, pack("<I", 2)), (ic + 671, bytes([2])),
        ])
        # ifx=0, bss!=NULL but mac mismatch -> uses bss2, bss2=NULL -> uses s_global_vendor_seq, menuconfig[97]=1 random seq
        yield case((0, mac_m, 0, 10, 0, 0, out_eb), [
            *base_c, (vap + 232, pack("<I", 0)),
            (arena + 0x3740 + 97, bytes([1])), (arena + 0x3d10, bytes([0])), (arena + 0x3d14, pack("<H", 7)),
        ])
        # menuconfig[97]=1 but blocked by mesh!=0, vap[312]!=0, espnow_init!=0, s_random_seq_num_set!=0
        yield case((0, mac_u, 0, 10, 0, 0, out_eb), [*base_c, (arena + 0x3740 + 97, bytes([1])), (ic + 116, pack("<I", 1))])
        yield case((0, mac_u, 0, 10, 0, 0, out_eb), [*base_c, (arena + 0x3740 + 97, bytes([1])), (vap + 312, pack("<I", 1))])
        yield case((0, mac_u, 0, 10, 0, 0, out_eb), [*base_c, (arena + 0x3740 + 97, bytes([1])), (w16.ESPNOW_INIT_RET, pack("<I", 1))])
        yield case((0, mac_u, 0, 10, 0, 0, out_eb), [*base_c, (arena + 0x3740 + 97, bytes([1])), (arena + 0x3d10, bytes([1]))])
        # ifx=1 (AP), node found (with key -> ap==s2 sets |64), band=1 and band=2; and node NULL
        yield case((1, mac_u, 0, 10, 0, rate_cfg, out_eb), [
            *base_c, (w16.NODE_SEARCH_RET, pack("<I", node)), (w16.GET_KEY_RET, pack("<I", key)), (w16.BAND_RET, pack("<I", 1)),
        ])
        yield case((1, mac_u, 0, 10, 0, rate_cfg, out_eb), [
            *base_c, (w16.NODE_SEARCH_RET, pack("<I", 0)), (w16.BAND_RET, pack("<I", 2)), (ic + 667, bytes([1])),
        ])
        # A recycled descriptor and TX-info word: buffer size 0x5a4 in the low 12 bits, a
        # stale length in bits 12-23 and bit 29 set; TX info with bit 13 (cleared here) and
        # the 0x40000 frame-offset flag either way.  An odd payload length (24 + 33) checks
        # the 12-bit length field's low bit.
        recycled = [(desc, pack("<I", 0x201235a4)), (eb + 20, pack("<HH", 24, 33))]
        for info in (0x2000, 0x42000):
            yield case((0, mac_u, 0, 10, 0, 0, out_eb), [*base_c, *recycled, (txinfo, pack("<I", info))])
        # Associated BSS whose MAC matches the destination in its first five bytes only.
        yield case((0, mac_u, 0, 10, 0, 0, out_eb), [*base_c, (bss + 4, b"\x00\x11\x22\x33\x44\x56")])
        # Key index 2 and cipher type 3 (bit 0 set), so neither the |0x40 AP bit nor the
        # 4-bit cipher mask is hidden by existing bits; the AP-side key (ap vif == vif).
        for ifx in (0, 1):
            yield case((ifx, mac_u, 0, 10, 0, 0, out_eb), [
                *base_c, (w16.GET_KEY_RET, pack("<I", key)), (key, bytes([2])), (ciph, pack("<I", 3)),
                (w16.NODE_SEARCH_RET, pack("<I", node)),
            ])
        # STA, no key: vif[340]==4 sets 0x10000 in a word whose low (key-id) byte is zero;
        # with key id 2 and rate override phymode 5 under mode_is_two, the 0x40000 set.
        yield case((0, mac_u, 0, 10, 0, 0, out_eb), base_c)
        yield case((0, mac_u, 0, 10, 0, rate_cfg, out_eb), [
            *base_c, (w16.GET_KEY_RET, pack("<I", key)), (key, bytes([2])),
        ])
        # Phy-mode table with a distinct "2" per slot so each of the four interface/band
        # offsets (666/667 AP, 670/671 STA) decides mode_is_two on its own.
        modes = [(ic + 666, bytes([2, 0, 0, 0, 0, 2]))]
        for ifx, band in ((1, 1), (1, 2), (0, 1), (0, 2)):
            yield case((ifx, mac_u, 0, 10, 0, 0, out_eb), [
                *base_c, *modes, (w16.BAND_RET, pack("<I", band)), (w16.NODE_SEARCH_RET, pack("<I", node)),
            ])
        return
    if name == "ieee80211_send_action_vendor_spec":
        yield case((0, arena + 0x1000, arena + 0x1100, 10, 0, 0), [(w16.CONSTRUCT_RET, pack("<i", 257))])
        yield case((0, arena + 0x1000, arena + 0x1100, 10, 0, 0), [
            (w16.CONSTRUCT_RET, pack("<i", 0)), (w16.CONSTRUCT_EB_VAL, pack("<I", arena + 0x1400)), (w16.POST_TX_RET, pack("<i", 0)),
        ])
        return
    if name == "ieee80211_recv_action_vendor_esp_now":
        hdr, frm, mbuf = arena + 0x1100, arena + 0x1200, arena + 0x1500
        oui = b"\x18\xfe\x34"
        good_ie = bytes([221, 9]) + oui + bytes([4, 1, 0xaa, 0xbb, 0xcc, 0xdd])
        min_ie = bytes([221, 5]) + oui + bytes([4, 2])
        bad_user_oui_ie = bytes([221, 9]) + b"\x18\xfe\x35" + bytes([4, 1, 0xaa, 0xbb, 0xcc, 0xdd])
        base_r = [
            *osi_base,
            (arena + 0x3880, oui),
            (arena + 0x3d08, b"\x01\x02\x03\x04"),
            (arena + 0x3d0c, pack("<I", w16.cb_addr("avs_rx_cb"))),
            (w16.MALLOC_RET, pack("<I", mbuf)),
            (hdr, b"\xd0\x00" + b"\x00" * 22),
        ]
        # too short (<=14)
        yield case((0, hdr, frm, frm + 14), base_r)
        # Minimum producer frame: zero payload, final-fragment flag, retry clear.
        yield case((0, hdr, frm, frm + 8 + len(min_ie)), [
            *base_r, (frm, b"\x7f" + oui + b"\x01\x02\x03\x04" + min_ie),
        ])
        # wrong OUI
        yield case((0, hdr, frm, frm + 20), [*base_r, (frm, b"\x7f\x00\x00\x00\x01\x02\x03\x04" + good_ie)])
        # Only the third byte of the outer Espressif OUI differs.
        yield case((0, hdr, frm, frm + 8 + len(good_ie)), [
            *base_r, (frm, b"\x7f\x18\xfe\x35\x05\x06\x07\x08" + good_ie),
        ])
        # retry bit set & duplicate content -> error 0x306a
        yield case((0, hdr, frm, frm + 8 + len(good_ie)), [
            *base_r, (hdr, b"\xd0\x08" + b"\x00" * 22),
            (frm, b"\x7f" + oui + b"\x01\x02\x03\x04" + good_ie),
        ])
        # Retry sequence differs from the saved content only in byte four.
        yield case((0, hdr, frm, frm + 8 + len(good_ie)), [
            *base_r, (hdr, b"\xd0\x08" + b"\x00" * 22),
            (frm, b"\x7f" + oui + b"\x01\x02\x03\x05" + good_ie),
        ])
        # retry bit set & new content -> succeeds (with 2 IEs!)
        two_ies = good_ie + bytes([221, 7]) + oui + bytes([4, 1, 0xee, 0xff])
        yield case((0, hdr, frm, frm + 8 + len(two_ies)), [
            *base_r, (hdr, b"\xd0\x08" + b"\x00" * 22),
            (frm, b"\x7f" + oui + b"\x05\x06\x07\x08" + two_ies),
        ])
        # avs_cb == NULL -> still frees
        yield case((0, hdr, frm, frm + 8 + len(good_ie)), [
            *base_r, (arena + 0x3d0c, pack("<I", 0)),
            (frm, b"\x7f" + oui + b"\x05\x06\x07\x08" + good_ie),
        ])
        # malloc fails
        yield case((0, hdr, frm, frm + 8 + len(good_ie)), [
            *base_r, (w16.MALLOC_RET, pack("<I", 0)),
            (frm, b"\x7f" + oui + b"\x05\x06\x07\x08" + good_ie),
        ])
        # Only the third byte of the configured/user OUI differs.
        yield case((0, hdr, frm, frm + 8 + len(bad_user_oui_ie)), [
            *base_r, (frm, b"\x7f" + oui + b"\x05\x06\x07\x08" + bad_user_oui_ie),
        ])
        # IE validation errors: wrong tag (!=221), truncated IE, len<=4, wrong user OUI, wrong type (!=4)
        for bad_ie in (
            bytes([220, 9]) + oui + bytes([4, 1, 2, 3, 4, 5]),
            bytes([221, 50]) + oui + bytes([4, 1, 2, 3, 4, 5]),
            bytes([221, 4]) + oui + bytes([4, 1, 2, 3, 4, 5]),
            bytes([221, 9, 1, 2, 3, 4, 1, 2, 3, 4, 5]),
            bytes([221, 9]) + oui + bytes([5, 1, 2, 3, 4, 5]),
        ):
            yield case((0, hdr, frm, frm + 8 + len(bad_ie)), [
                *base_r, (frm, b"\x7f" + oui + b"\x05\x06\x07\x08" + bad_ie),
            ])
        # Exactly 14 body bytes with a valid OUI and new content: rejected before the
        # content is saved (avs_rx_content must keep 01 02 03 04).
        yield case((0, hdr, frm, frm + 14), [
            *base_r, (frm, b"\x7f" + oui + b"\x05\x06\x07\x08" + good_ie[:6]),
        ])
        # The vendor IE is one byte short of its length: limit - ie == len + 1 (rejected).
        yield case((0, hdr, frm, frm + 8 + len(good_ie) - 1), [
            *base_r, (frm, b"\x7f" + oui + b"\x05\x06\x07\x08" + good_ie),
        ])
        # A final IE of length 4 that ends exactly at the frame end (rejected by len <= 4).
        len4_ie = bytes([221, 4]) + oui + bytes([4])
        yield case((0, hdr, frm, frm + 8 + len(good_ie) + len(len4_ie)), [
            *base_r, (frm, b"\x7f" + oui + b"\x05\x06\x07\x08" + good_ie + len4_ie),
        ])
        # One trailing byte after a valid IE: the loop runs again and rejects it.
        yield case((0, hdr, frm, frm + 8 + len(good_ie) + 1), [
            *base_r, (frm, b"\x7f" + oui + b"\x05\x06\x07\x08" + good_ie + b"\xdd"),
        ])
        return
    if name == "ieee80211_recv_action_vendor_spec":
        hdr, frm, key = arena + 0x1000, arena + 0x1100, arena + 0x1200
        base_vs = [
            (arena + 0x3d0c, pack("<I", w16.cb_addr("avs_rx_cb"))),
            (hdr, b"\xd0\x00" + b"\x00" * 8 + b"\x11\x22\x33\x44\x55\x66" + b"\x00" * 8 + b"\x01\x02\x00\x20\x03\x04\x05\x06"),
            (frm + 13, bytes([4])),
            (w16.RECV_ESPNOW_RET, pack("<i", 0)),
        ]
        # avs_cb == NULL -> returns 0
        yield case((0, hdr, frm, frm + 20), [*base_vs, (arena + 0x3d0c, pack("<I", 0))])
        # unencrypted, type==4 and type!=4
        yield case((0, hdr, frm, frm + 20), base_vs)
        yield case((0, hdr, frm, frm + 20), [*base_vs, (frm + 13, bytes([5]))])
        # encrypted (hdr[1] & 0x40): key==NULL; key!=NULL & key[160]==0; key[160]!=0 & !(hdr[27]&0x20); valid ExtIV
        enc_hdr = b"\xd0\x40" + b"\x00" * 8 + b"\x11\x22\x33\x44\x55\x66" + b"\x00" * 8 + b"\x01\x02\x00\x20\x03\x04\x05\x06"
        enc_hdr_bad = b"\xd0\x40" + b"\x00" * 8 + b"\x11\x22\x33\x44\x55\x66" + b"\x00" * 8 + b"\x01\x02\x00\x00\x03\x04\x05\x06"
        yield case((0, hdr, frm, frm + 20), [*base_vs, (hdr, enc_hdr), (w16.GET_KEY_RET, pack("<I", 0))])
        yield case((0, hdr, frm, frm + 20), [*base_vs, (hdr, enc_hdr), (w16.GET_KEY_RET, pack("<I", key)), (key + 160, pack("<I", 0))])
        yield case((0, hdr, frm, frm + 20), [*base_vs, (hdr, enc_hdr_bad), (w16.GET_KEY_RET, pack("<I", key)), (key + 160, pack("<I", 0x402000))])
        yield case((0, hdr, frm, frm + 20), [*base_vs, (hdr, enc_hdr), (w16.GET_KEY_RET, pack("<I", key)), (key + 160, pack("<I", 0x402000))])
        return
    if name == "ieee80211_action_vendor_spec_attach":
        yield case((), [(ic + 456, b"\xff" * 9)])
        return
    if name == "ieee80211_action_vendor_reset_seq_state":
        yield case((), [(arena + 0x3d10, bytes([1])), (arena + 0x3d14, pack("<H", 99))])
        return
    return
    return FALLTHROUGH
