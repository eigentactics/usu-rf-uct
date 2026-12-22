# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave22', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave22_callbacks as w22
    scan = arena + 0x1800
    g_scan_struct = arena + 0x3200
    osi = arena + 0x1c00
    vap = arena + 0x2000
    priv = arena + 0x2400
    nested_chan_info = arena + 0x1b00
    osi_base = [
        (arena + 0x824, pack("<I", scan)),
        (arena + 0x840, pack("<I", osi)),
        (osi + 224, pack("<I", w22.cb_addr("osi_timer_arm_cb"))),
        (osi + 228, pack("<I", w22.cb_addr("osi_timer_disarm_cb"))),
        (osi + 232, pack("<I", w22.cb_addr("osi_timer_done_cb"))),
        (osi + 236, pack("<I", w22.cb_addr("osi_timer_setfn_cb"))),
        (osi + 84, pack("<I", w22.cb_addr("osi_lock_cb"))),
        (osi + 88, pack("<I", w22.cb_addr("osi_unlock_cb"))),
        (osi + 176, pack("<I", w22.cb_addr("osi_free_cb"))),
        (osi + 320, pack("<I", w22.cb_addr("osi_gettime_cb"))),
        (osi + 372, pack("<I", w22.cb_addr("osi_zalloc_cb"))),
        (osi + 264, pack("<I", w22.cb_addr("osi_get_time_us_cb"))),
        (osi + 400, pack("<I", w22.cb_addr("osi_coex_en_cb"))),
        (osi + 444, pack("<I", w22.cb_addr("osi_coex_slice_cb"))),
    ]
    # These inputs are unused while scan_next_channel is a per-body stub, but
    # whole-member sequences enter the real sibling from timeout, oper-channel
    # and scan-end callbacks.  Model one valid active channel for that nesting.
    nested_next_channel = [
        (ic + 16, pack("<I", vap)), (vap + 320, bytes([0])),
        (w22.REG_INRANGE_RET, pack("<i", 1)),
        (w22.CHM_INFO_RET, pack("<I", nested_chan_info)),
        (nested_chan_info + 8, pack("<I", 3)),
        (w22.REG_ACTIVE_RET, pack("<i", 1)),
        (w22.PM_COEX_RET, pack("<i", 0)),
    ]
    if name == "scan_check_hidden":
        element = arena + 0x1000
        for length in (0, 1, 2, 7, 32, 127, 255):
            yield case((element,), [(element, bytes([0, length]) + bytes(length))])
            for position in ({0, length // 2, length - 1} if length else set()):
                payload = bytearray(length)
                payload[position] = 0x80
                yield case((element,), [(element, bytes([0, length]) + payload)])
        return
    if name == "clear_bss_queue":
        first, second = arena + 0x1000, arena + 0x1100
        yield case((), [*osi_base, (ic + 304, pack("<II", 0, ic + 304)),
                        (arena + 0x3344, pack("<H", 7))])
        yield case((), [*osi_base, (ic + 304, pack("<II", first, second)),
                        (first, pack("<I", second) + bytes(92)),
                        (second, bytes(96)), (arena + 0x3344, pack("<H", 2))])
        return
    if name == "scan_get_apnum":
        for count in (0, 1, 2, 255, 256, 0x7fff, 0xffff):
            yield case((), [(arena + 0x3344, pack("<H", count))])
        return
    if name == "check_bss_queue":
        query, first, second = arena + 0x1000, arena + 0x1100, arena + 0x1200
        osi = arena + 0x1c00
        base = [
            (arena + 0x840, pack("<I", osi)),
            (arena + 0x844, pack("<I", arena + 0x1300)),
            (osi + 84, pack("<I", w22.cb_addr("osi_lock_cb"))),
            (osi + 88, pack("<I", w22.cb_addr("osi_unlock_cb"))),
        ]
        mac1 = b"\x10\x22\x33\x44\x55\x66"
        mac2 = b"\xaa\xbb\xcc\xdd\xee\xff"
        yield case((query,), [*base, (query, mac1), (ic + 0x130, pack("<I", 0))])
        chain = [(ic + 0x130, pack("<I", first)), (first, pack("<I", second) + mac1),
                 (second, pack("<I", 0) + mac2)]
        for mac in (mac1, mac2, b"\xff" * 6):
            yield case((query,), [*base, *chain, (query, mac)])
        return
    if name in ("scan_enter_oper_channel", "scan_inter_channel_timeout"):
        for arg in (0, arena + 0x1000, 0x12345678):
            yield case((arg,), [])
        return
    if name == "scan_remove_bssid":
        for v in (0, 1, 0xff):
            yield case((), [(arena + 0x824, pack("<I", scan)), (scan + 162, bytes([v]))])
        return
    if name == "cannel_scan_connect_state":
        for flags in (0, 0x4000, 0xffffffff, 0x12340000):
            yield case((), [(ic + 28, pack("<I", flags))])
        return
    if name == "cnx_get_authtype_strength":
        for a in list(range(20)) + [0xff, 0xffffffff]:
            yield case((a,), [])
        return
    if name == "ieee80211_cipher_name":
        for c in list(range(17)) + [31, 32, 33, 0xffffffff]:
            yield case((c,), [])
        return
    if name == "scan_enter_oper_channel_handler":
        for a0, a1 in ((0, 0), (1, 4), (2, 3), (3, 5)):
            yield case((a0, a1), [])
        return
    if name == "scan_remove_probe_ssid":
        for idx in (0, 1, 2, 3, 0xffffffff):
            writes = [(arena + 0x824, pack("<I", scan))]
            for i in range(3):
                writes.append((scan + 152 + i, bytes([1])))
                writes.append((scan + 80 + i * 36, pack("<I", 10 + i)))
            yield case((idx,), writes)
        return
    if name == "scan_set_global_scan_times":
        for a0, a4, a8, a12 in ((0, 120, 360, 30), (50, 200, 500, 60)):
            yield case((), [
                (arena + 0x824, pack("<I", scan)),
                (arena + 0x3100, pack("<IIIBxxx", a0, a4, a8, a12)),
            ])
        return
    if name == "scan_fill_wps_scan_ie":
        src, dst = arena + 0x1000, arena + 0x1200
        for seed in (0x11, 0xa5):
            buf = bytes((seed + i) & 0xff for i in range(96))
            yield case((src, dst), [(src, buf), (dst, b"\x00" * 32)])
        return
    if name == "scan_add_bssid":
        bssid = arena + 0x1000
        for mac in (b"\x10\x22\x33\x44\x55\x66", b"\xaa\xbb\xcc\xdd\xee\xff"):
            yield case((bssid,), [(arena + 0x824, pack("<I", scan)), (bssid, mac), (scan + 156, b"\x00" * 8)])
        return
    if name == "ieee80211_scan_deattach":
        yield case((), [*osi_base])
        return
    if name == "scan_enter_oper_channel_process":
        for flg, mact in ((0, 0x1111), (1, 0x22223333), (2, 0x4444), (3, 0x55556666)):
            yield case((0x42,), [*osi_base, *nested_next_channel,
                                 (scan + 70, bytes([flg])), (arena + 0x890, pack("<I", mact))])
        return
    if name == "scan_connect_state":
        argp = arena + 0x1000
        for idle, ic28 in ((0, 0x4005), (0, 0x0005), (1, 0x0005), (1, 0x4005)):
            yield case((argp,), [(argp, pack("<I", 0x77)), (ic + 28, pack("<I", ic28)), (w22.TX_IDLE_RET, pack("<i", idle))])
        return
    if name == "scan_pm_channel_op_cb":
        for flg in (0, 1, 2, 3):
            yield case((), [*osi_base, (scan + 70, bytes([flg]))])
        return
    if name == "scan_pm_offchan":
        cb = w22.cb_addr("offchan_user_cb")
        for ic116, pmr in ((1, 0), (0, 0), (0, 1), (0, 2)):
            yield case((cb,), [(ic + 116, pack("<I", ic116)), (w22.PM_OFFCHAN_RET, pack("<i", pmr))])
        return
    if name == "scan_parse_owe_opclass_chan":
        ie, op, ch = arena + 0x1000, arena + 0x1100, arena + 0x1104
        def mk_ie(elen, slen, extra=b""):
            return bytes([0xdd, elen]) + b"\x00" * 10 + bytes([slen]) + b"A" * slen + extra
        for nvs1045, ie_p, ie_b in (
            (0, ie, mk_ie(17, 4, b"\x51\x06")),
            (1, 0, b""),
            (1, ie, mk_ie(10, 0)),
            (1, ie, mk_ie(11, 0)),
            (1, ie, mk_ie(14, 4)),
            (1, ie, mk_ie(16, 4, b"\x51")),
            (1, ie, mk_ie(17, 4, b"\x51\x06")),
            (1, ie, mk_ie(15, 4)),
            (1, ie, mk_ie(18, 4, b"\x51\x06\x99")),
        ):
            writes = [(nvs + 1045, bytes([nvs1045])), (op, b"\xaa"), (ch, b"\xbb")]
            if ie_p:
                writes.append((ie_p, ie_b))
            yield case((ie_p, op, ch), writes)
        return
    if name == "scan_reset_default_app_params":
        yield case((), [(arena + 0x3100, b"\xff" * 16), (arena + 0x3114, pack("<I", 0xdeadbeef))])
        return
    if name == "owe_trans_data_del":
        owe = arena + 0x1000
        for nlen, olen, match, ic533, sret, cret in (
            (5, 4, True, 0, 0, 0),
            (5, 5, False, 0, 0, 0),
            (5, 5, True, 0, 0, 0),
            (5, 5, True, 1, 0, 7),
            (5, 5, True, 0, 258, 0),
        ):
            ssid1 = b"MyOWE"
            ssid2 = b"MyOWE" if match else b"Other"
            yield case((), [
                (w22.OWE_DATA_RET, pack("<I", owe)),
                (nvs + 4, pack("<I", nlen)), (nvs + 8, ssid1),
                (owe, b"\xaa" * 88), (owe + 36, pack("<I", olen)), (owe + 40, ssid2),
                (ic + 533, bytes([ic533])),
                (w22.NVS_SET_RET, pack("<i", sret)), (w22.NVS_COMMIT_RET, pack("<i", cret)),
            ])
        return
    if name == "scan_owe_pref_chan":
        owe = arena + 0x1000
        for ptr, c1, c2, idx0, idx1, band in (
            (0, 0, 0, 0, 0, 1),
            (owe, 0, 6, 0, 5, 1),
            (owe, 1, 6, 255, 5, 1),
            (owe, 1, 0, 0, 0, 1),
            (owe, 1, 6, 0, 255, 1),
            (owe, 1, 6, 5, 10, 1),
            (owe, 1, 36, 5, 14, 1),
            (owe, 36, 6, 14, 5, 1),
            (owe, 36, 40, 14, 15, 2),
            (owe, 1, 40, 5, 15, 2),
            (owe, 36, 6, 14, 5, 2),
            (owe, 1, 6, 5, 10, 3),
            # Last 2.4 GHz index (13, channel 14) and first 5 GHz index (14, channel 36)
            # on each side,
            # and not-found (255) channels in dual-band mode.
            (owe, 14, 1, 13, 0, 1), (owe, 1, 14, 0, 13, 1),
            (owe, 14, 36, 13, 14, 2), (owe, 36, 14, 14, 13, 2),
            (owe, 40, 36, 15, 14, 2),
            (owe, 1, 6, 255, 5, 3), (owe, 1, 6, 5, 255, 3),
        ):
            writes = [
                (w22.OWE_DATA_RET, pack("<I", ptr)),
                (w22.CHM_IDX_CNT, pack("<I", 0)),
                (w22.CHM_IDX_RET0, pack("<I", idx0)),
                (w22.CHM_IDX_RET1, pack("<I", idx1)),
                (ic + 673, bytes([band])),
            ]
            if ptr:
                writes.append((owe + 84, bytes([c1, c2])))
            yield case((), writes)
        return
    if name == "scan_add_probe_ssid":
        sb = arena + 0x1000
        for idx, sp, slen, flg in (
            (3, sb, 4, 1),
            (0, sb, 4, 0),
            (1, 0, 4, 1),
            (1, sb, 33, 1),
            (0, sb, 5, 1),
            (2, sb, 32, 1),
        ):
            yield case((idx, sp, slen, flg), [
                (arena + 0x824, pack("<I", scan)),
                (sb, b"TestSSID_0123456789abcdef0123456"),
                (scan + 80, b"\xee" * 120),
            ])
        return
    if name == "scan_parse_ht2040_coex":
        bss, ht = arena + 0x1000, arena + 0x1200
        for priv_p, v152, ht_p, ht_cap, ch in (
            (0, 5, 0, 0, 6),
            (priv, 4, 0, 0, 6),
            (priv, 5, 0, 0, 6),
            (priv, 5, 0, 0, 11),           # odd channel: intolerant-channel bit 11
            (priv, 5, ht, 0x0000, 6),
            (priv, 5, ht, 0x4000, 11),
        ):
            yield case((bss,), [
                (ic + 16, pack("<I", vap)),
                (vap + 228, pack("<I", priv_p)),
                (vap + 152, pack("<I", v152)),
                (bss + 4, bytes([ch])), (bss + 68, pack("<I", ht_p)),
                (ht + 2, pack("<H", ht_cap)),
                (priv + 736, pack("<II", 0, 0)),
            ])
        return
    if name == "wifi_sta_set_scan_default_params":
        p = arena + 0x1000
        for g70, vap_p, v320, sret in (
            (1, vap, 0, 0),
            (0, 0, 0, 0),
            (0, vap, 1, 0),
            (0, vap, 0, 0),
            (0, vap, 2, 258),
        ):
            yield case((p,), [
                (ic + 16, pack("<I", vap_p)),
                (vap + 320, bytes([v320])),
                (g_scan_struct + 70, bytes([g70])),
                (arena + 0x3100, pack("<IIIBxH", 10, 120, 360, 30, 500)),
                (w22.SET_DEF_RET, pack("<i", sret)),
            ])
        return
    if name == "scan_flush_all_tx_buf":
        eb1, eb2 = arena + 0x1000, arena + 0x1100
        for send in (0, 1):
            # Empty queue
            yield case((send,), [(ic + 420, pack("<II", 0, ic + 420))])
            # One-node queue: the tail must return to &head
            yield case((send,), [
                (ic + 420, pack("<II", eb1, eb1 + 40)),
                (eb1 + 40, pack("<I", 0)),
            ])
            # Two-node queue
            yield case((send,), [
                (ic + 420, pack("<II", eb1, eb2 + 40)),
                (eb1 + 40, pack("<I", eb2)),
                (eb2 + 40, pack("<I", 0)),
            ])
        return
    if name == "scan_set_default_params":
        p = arena + 0x1000
        for a0, a4, a8, a12, a14 in (
            (0, 0, 0, 0, 0),          # all defaults
            (0, 1501, 360, 30, 0),    # a4 > 1500
            (200, 120, 360, 30, 0),   # a0 > a4
            (50, 120, 1501, 30, 0),   # a8 > 1500
            (50, 120, 360, 29, 0),    # a12 < 30
            (50, 120, 360, 151, 0),   # a12 > 150
            (50, 120, 360, 30, 4501), # a14 > 4500
            (50, 120, 360, 60, 4500), # valid non-default
            (1500, 1500, 1500, 150, 4500), # every upper bound, min == max: valid
        ):
            yield case((p,), [(p, pack("<IIIBxH", a0, a4, a8, a12, a14)), (arena + 0x3100, b"\x00" * 16)])
        return
    if name == "scan_inter_channel_timeout_process":
        for s70, s0, s44 in (
            (0, 0, 0),
            (3, 0, 0),     # bit0 & bit1 -> armed(0,0)
            (9, 0, 0),     # bit0 & bit3 -> armed(0,0)
            (1, 0, 0),     # bit0 only, !512 -> scan_next_channel
            (1, 512, 250), # bit0 only, 512 -> arm(250,0) + scan_next_channel
            (1, 0x10f, 250), # default STA type without 512 -> no re-arm
        ):
            yield case((0x77,), [*osi_base, *nested_next_channel,
                                 (scan, pack("<I", s0)), (scan + 44, pack("<I", s44)),
                                 (scan + 70, bytes([s70]))])
        return
    if name == "scan_add_owe_channel":
        cur_ch = arena + 0x1000
        chlist = arena + 0x1100
        for ch, idx0, idx1, v152, s69, s72 in (
            (0, 0, 0, 0, 2, 14),
            (6, 5, 1, 1, 2, 14),
            (6, 255, 1, 0, 2, 14),
            (6, 3, 5, 0, 2, 14),
            (15, 14, 1, 0, 2, 14),
            (6, 5, 1, 0, 14, 14),
            (6, 5, 1, 0, 2, 14),
            (10, 9, 1, 0, 2, 6),  # ch=10 not in remaining list[3..5]
        ):
            yield case((ch,), [
                (arena + 0x824, pack("<I", scan)),
                (ic + 16, pack("<I", vap)), (vap + 152, pack("<I", v152)),
                (ic + 757, bytes([0])),
                (cur_ch, bytes([2])), (w22.CUR_CH_RET, pack("<I", cur_ch)),
                (w22.CHM_IDX_CNT, pack("<I", 0)), (w22.CHM_IDX_RET0, pack("<I", idx0)), (w22.CHM_IDX_RET1, pack("<I", idx1)),
                (scan + 69, bytes([s69])), (scan + 72, bytes([s72])),
                (scan + 76, pack("<I", chlist)),
                (chlist, bytes(range(1, 15))),
            ])
        return
    if name == "scan_owe_trans_bssid_valid":
        b1, b2 = arena + 0x1000, arena + 0x1020
        for m1, m2 in (
            (b"\x00\x00\x00\x00\x00\x00", b"\x10\x22\x33\x44\x55\x66"),
            (b"\x00\x01\x00\x00\x00\x00", b"\x10\x22\x33\x44\x55\x66"),
            (b"\x00\x00\x01\x00\x00\x00", b"\x10\x22\x33\x44\x55\x66"),
            (b"\x00\x00\x00\x01\x00\x00", b"\x10\x22\x33\x44\x55\x66"),
            (b"\x00\x00\x00\x00\x01\x00", b"\x10\x22\x33\x44\x55\x66"),
            (b"\x00\x00\x00\x00\x00\x01", b"\x10\x22\x33\x44\x55\x66"),
            (b"\x01\x22\x33\x44\x55\x66", b"\x10\x22\x33\x44\x55\x66"), # multicast
            (b"\x10\x22\x33\x44\x55\x66", b"\x10\x22\x33\x44\x55\x66"), # same as b2
            (b"\x10\x22\x33\x44\x55\x66", b"\x20\x22\x33\x44\x55\x66"), # valid distinct
        ):
            yield case((b1, b2), [(b1, m1), (b2, m2)])
        return
    if name == "scan_cancel":
        for s70, ic116, s60 in (
            (0, 0, 0),
            (0, 1, 0),
            (0, 1, 0x1234),
            (1, 0, 0),
            (1, 1, 0),
            (1, 1, 0x1234),
        ):
            yield case((), [
                *osi_base,
                (scan + 70, bytes([s70, 5])), (scan + 60, pack("<I", s60)),
                (ic + 116, pack("<I", ic116)), (ic + 758, bytes([1])),
            ])
        return
    if name == "ieee80211_scan_attach":
        ic_arg = arena + 0x2800
        yield case((ic_arg,), [*osi_base, (scan, b"\x00" * 284)])
        return
    if name == "scan_op_start":
        ch_arg, cinfo = arena + 0x1000, arena + 0x1020
        for ic757, s0, ci8, reg_act in (
            (0, 0x4000, 0, 1),    # passive flag in scan[0]
            (2, 0x2000, 512, 1),  # bit1 in ic757, bit9 in ci[8]
            (0, 0, 0, 0),         # regdomain passive
            (0, 0, 0, 1),         # active -> scan_send_probe
        ):
            yield case((ch_arg, 0x99), [
                *osi_base,
                (ch_arg, bytes([6, 0])),
                (cinfo + 8, pack("<I", ci8)),
                (w22.CHM_INFO_RET, pack("<I", cinfo)),
                (w22.REG_ACTIVE_RET, pack("<i", reg_act)),
                (ic + 757, bytes([ic757])),
                (scan, pack("<I", s0)), (scan + 70, bytes([9])),
            ])
        return
    if name == "scan_build_chan_list":
        chlist, owe = arena + 0x1100, arena + 0x1200
        for flags, pref, ic757, owe85, idx0 in (
            (0, 6, 0, 0, 0),           # no 0x20000 flag
            (0x20000, 15, 0, 0, 0),    # pref > 14
            (0x20000, 1, 0, 0, 0),     # pref == 1
            (0x20000, 6, 0, 0, 0),     # pref == 6, no owe
            (0x20000, 6, 1, 6, 5),     # owe == pref
            (0x20000, 6, 1, 15, 5),    # owe > 14
            (0x20000, 6, 1, 11, 255),  # idx == 255
            (0x20000, 6, 1, 11, 10),   # owe > pref
            (0x20000, 6, 1, 3, 2),     # owe < pref
            (0x20000, 6, 1, 2, 0),     # owe idx==0 -> a0=1 -> loop exits immediately
            (0x20000, 14, 0, 0, 0),    # pref == 14 boundary (<= 14 taken)
            (0x20000, 13, 0, 0, 0),    # pref == 13
            (0x20000, 6, 1, 14, 13),   # owe == 14 boundary (<= 14 taken), owe > pref
            (0x20000, 14, 1, 3, 2),    # pref == 14 with owe < pref
            (0x20000, 6, 3, 9, 8),     # ic757 bit 0 with other bits set
            (0x20000, 6, 2, 9, 8),     # ic757 bit 0 clear, bit 1 set -> no owe
        ):
            yield case((flags, pref), [
                (arena + 0x824, pack("<I", scan)),
                (scan + 76, pack("<I", chlist)),
                (ic + 757, bytes([ic757])),
                (owe + 85, bytes([owe85])),
                (w22.OWE_DATA_RET, pack("<I", owe)),
                (w22.CHM_IDX_CNT, pack("<I", 0)), (w22.CHM_IDX_RET0, pack("<I", idx0)),
            ])
        return
    if name == "scan_start":
        lifecycle_cnx = arena + 0x1000
        lifecycle_chan = arena + 0x1020
        for v320, s70, lret, pmret in (
            (0, 0, 3, 0),   # lock busy -> -1
            (1, 0, 0, 0),   # v320==1, s70==0
            (1, 1, 0, 0),   # v320==1, s70==1 -> sets connect_scan_flag
            (0, 0, 0, -1),  # scan_pm_offchan fails -> scan_done(0, 1)
        ):
            yield case((0x1234, 3, 0x5555, 0x6666), [
                *osi_base,
                (ic + 16, pack("<I", vap)), (vap + 320, bytes([v320])),
                (scan + 70, bytes([s70])),
                (w22.CHM_LOCK_RET, pack("<i", lret)),
                (w22.PM_OFFCHAN_RET, pack("<i", pmret)),
                (arena + 0x3330, bytes([0])), (arena + 0x3338, b"\xff" * 8),
            ])
        # Lifecycle case for whole-member sequence testing: completion is
        # delivered through the normal event path rather than an invalid raw
        # callback address retained by the focused per-body cases above.
        yield case((0x100, 3, 0, 0), [
            *osi_base,
            (ic + 16, pack("<I", vap)), (vap + 320, bytes([0])),
            (scan + 70, bytes([0])),
            (w22.CHM_LOCK_RET, pack("<i", 0)),
            (w22.PM_OFFCHAN_RET, pack("<i", 0)),
            # scan_pm_offchan immediately enters scan_start_handler.  Give that
            # real sibling a connected state and a valid first channel so the
            # lifecycle reaches chm_start_op instead of leaving the fixture.
            (ic, pack("<I", lifecycle_cnx)),
            (lifecycle_cnx, pack("<I", 2)),
            (w22.REG_INRANGE_RET, pack("<i", 1)),
            (w22.CHM_INFO_RET, pack("<I", lifecycle_chan)),
            (lifecycle_chan + 8, pack("<I", 3)),
            (w22.REG_ACTIVE_RET, pack("<i", 1)),
            (w22.PM_COEX_RET, pack("<i", 0)),
            (arena + 0x3330, bytes([0])), (arena + 0x3338, b"\xff" * 8),
        ])
        return
    if name == "scan_start_handler":
        ic0 = arena + 0x1000
        for a1, s70, s0, ic0_val in (
            (4, 1, 0, 2),        # a1==4 -> log
            (0, 0, 0, 2),        # !(s70&1) -> log
            (0, 1, 0x1000, 2),   # s0 & 0x1000 -> skip s69
            (0, 1, 0x40000, 2),  # s0 & 0x40100 -> s69=0
            (0, 1, 0, 2),        # else -> chm_get_channel_index
            (0, 1, 0x1000, 0),   # !(ic0 & 2) -> log error
            (0, 1, 0x10f, 2),    # default STA type: 0x100 without 0x1000 -> s69=0
            (0, 1, 0x100, 2),    # 0x100 alone -> s69=0
            (0, 1, 0x0f, 2),     # low type bits only -> chm_get_channel_index
            (0, 1, 0x1000, 1),   # ic0 bit0 only -> log error
        ):
            yield case((0, a1), [
                *osi_base,
                (ic, pack("<I", ic0)), (ic0, pack("<I", ic0_val)),
                (scan, pack("<I", s0)), (scan + 70, bytes([s70])), (scan + 155, bytes([6])),
                (arena + 0x890, pack("<I", 0x11223344)),
                (w22.CHM_IDX_CNT, pack("<I", 0)), (w22.CHM_IDX_RET0, pack("<I", 5)),
            ])
        return
    if name == "scan_send_probe":
        bss_node = arena + 0x2600
        for s154, f0, f1, len0, bssid_f, ic680, mac_ret, probe0, probe1 in (
            (2, 0, 0, 0, 0, 0, 0x101, 0x201, 0x301),  # s154 > 1 immediately
            (0, 0, 0, 0, 0, 0, 0x102, 0x202, 0x302),  # both flags 0
            (0, 2, 0, 0, 0, 0, 0x103, 0x203, 0x303),  # flag==2 broadcast, one probe
            (0, 2, 0, 0, 1, 1, 0x104, 0x204, 0x304),  # flag==2 unicast, two probes
            (0, 1, 0, 0, 0, 0, 0x105, 0x205, 0x305),  # flag==1, len==0
            (0, 1, 0, 5, 0, 0, 0x106, 0x206, 0x306),  # flag==1, one probe
            (0, 1, 0, 5, 1, 1, 0x107, 0x207, 0x307),  # flag==1, two probes
            (0, 3, 0, 0, 0, 0, 0x108, 0x208, 0x308),  # flag==3 (neither 1 nor 2)
        ):
            yield case((), [
                (arena + 0x824, pack("<I", scan)),
                (arena + 0x3d20, b"\xff" * 6),
                (ic + 16, pack("<I", vap)), (vap + 232, pack("<I", bss_node)),
                (ic + 680, pack("<I", ic680)),
                (scan + 80, pack("<I", len0)), (scan + 84, b"MyAP1\x00"),
                (scan + 152, bytes([f0, f1, s154])),
                (scan + 156, b"\x10\x22\x33\x44\x55\x66" + bytes([bssid_f])),
                (w22.SCAN_PROBE_RET_TAG, pack("<IIIII", w22.SCAN_PROBE_RET_MAGIC,
                                             mac_ret, probe0, probe1, 0)),
            ])
        return
    if name == "scan_update_scan_history":
        ssid_p = arena + 0x1000
        for sp, s70, slen, cnt, existing, ages in (
            (0, 1, 4, 0, [], []),                          # NULL ssid
            (ssid_p, 0, 4, 0, [], []),                     # not scanning
            (ssid_p, 1, 32, 0, [], []),                    # slen > 31
            (ssid_p, 1, 4, 0, [], []),                     # add new (cnt=0)
            (ssid_p, 1, 4, 2, [b"AAAA", b"Test"], [2, 1]), # match existing (2nd)
            (ssid_p, 1, 4, 2, [b"Test", b"AAAA"], [1, 2]), # match existing (1st) -> hits 0x170 a3!=0
            (ssid_p, 1, 4, 3, [b"AAAA", b"BBBB", b"CCCC"], [1, 5, 3]), # full -> evict oldest (idx 1)
        ):
            writes = [
                (arena + 0x824, pack("<I", scan)),
                (scan + 70, bytes([s70])), (scan + 272, bytes([cnt])),
                (ssid_p, b"Test\x00"),
            ]
            for i, (es, ag) in enumerate(zip(existing, ages)):
                writes.append((scan + 164 + i * 36, es.ljust(32, b"\x00")))
                writes.append((scan + 197 + i * 36, bytes([ag])))
            yield case((sp, 6, slen, 1), writes)
        # Boundary and tie-break cases: (input ssid, length, count, entries, ages, entry[32] bytes).
        a31 = b"A" * 31
        for ssid_in, slen, cnt, existing, ages, tails in (
            (a31 + b"\x00", 31, 0, [], [], []),                         # length == 31 accepted; NUL lands at entry[32]
            (a31 + b"\x00", 31, 1, [b"Q" * 32], [0], [b"Z"]),           # length 31 add, stale bytes around the NUL
            (b"Test\x00", 30, 0, [], [], []),                           # length 30 copies past the string's NUL
            (b"Test\x00", 0, 0, [], [], []),                            # length 0: only the late NUL
            (b"Test\x00", 4, 3, [b"AAAA", b"BBBB", b"CCCC"], [255, 255, 255], []),  # ages wrap to 0 -> slot 0 kept
            (b"Test\x00", 4, 3, [b"AAAA", b"BBBB", b"CCCC"], [255, 0, 255], []),    # only slot 1 ages to 1 -> evict 1
            (b"Test\x00", 4, 3, [b"AAAA", b"BBBB", b"CCCC"], [4, 4, 4], []),        # tie -> first oldest (0)
            (b"Test\x00", 4, 3, [b"AAAA", b"BBBB", b"CCCC"], [2, 7, 7], []),        # tie at 1 and 2 -> 1
            (a31 + b"B\x00", 4, 1, [a31 + b"C"], [3], []),              # differ at byte 31 -> no match
            (b"A" * 32 + b"\x00", 4, 1, [b"A" * 32], [3], [b"X"]),     # equal in 32 bytes, entry[32] differs -> match
            (b"Test\x00", 4, 3, [b"AAAA", b"Test", b"CCCC"], [9, 1, 2], []),        # match in middle; later ages still bump
            (b"Test\x00", 4, 2, [b"AAAA", b"BBBB"], [5, 1], []),        # count 2, not full -> append at 2
        ):
            writes = [
                (arena + 0x824, pack("<I", scan)),
                (scan + 70, bytes([1])), (scan + 272, bytes([cnt])),
                (ssid_p, ssid_in.ljust(40, b"\x5a")),
            ]
            for i, (es, ag) in enumerate(zip(existing, ages)):
                writes.append((scan + 164 + i * 36, es.ljust(32, b"\x00")))
                writes.append((scan + 197 + i * 36, bytes([ag, 0x77, 0x66])))
            for i, t in enumerate(tails):
                writes.append((scan + 164 + i * 36 + 32, t))
            yield case((ssid_p, 9, slen, 0xa5), writes)
        return
    if name == "scan_bitmap_to_channel_list":
        chlist = arena + 0x1100
        for band, b2, b5 in (
            (1, 0, 0),          # 2G band, b2==0 -> -1
            (1, 0x0002, 0x0002),# 2G band, b5!=0 -> warn+clear b5
            (1, 0x8002, 0),     # invalid 2G bit
            (1, 0x0042, 0),     # valid 2G ch 1, 6
            (1, 0x0043, 0),     # 2G band, bypass bit0 with valid channels -> rejected
            (2, 0, 0),          # 5G band, b5==0 -> -1
            (2, 0x0002, 0x0002),# 5G band, b2!=0 -> warn+clear b2
            (2, 0, 0x20000002), # invalid 5G bit
            (2, 0, 0x00000003), # 5G band, bypass bit0 with a valid channel -> rejected
            (2, 0, (1 << 1) | (1 << 9) | (1 << 21) | (1 << 28)), # all 3 5G ranges + last bit
            (3, 0, 0),          # dual band, both 0 -> default all
            (3, 1, 0),          # dual band, b2==1 (bit0) -> clear b2
            (3, 0, 1),          # dual band, b5==1 (bit0) -> clear b5
            (3, 1, 1),          # dual band, both bit0 -> both cleared -> empty list!
            (3, 0x0002, 0x0002),# dual band, both valid
            (3, 0, 0x0002),     # dual band, 5G only
            (3, 0x0002, 0),     # dual band, 2G only
            (3, 1, 0x0002),     # dual band, b2=1 cleared, b5 valid
            (3, 0x0002, 1),     # dual band, b2 valid, b5=1 cleared
        ):
            yield case((b2, b5), [
                (arena + 0x824, pack("<I", scan)),
                (scan + 76, pack("<I", chlist)),
                (ic + 673, bytes([band])),
            ])
        return
    if name == "scan_done":
        cb = w22.cb_addr("scan_done_cb")
        arg_ic = ic + 304
        for vap_p, pmw, ic116, s60, s64, a1, cflag, sid in (
            (0, 0, 0, 0, 0, 0, 0, 5),            # vap NULL -> log & return
            (vap, 0, 0, 0, 0, 0, 0, 5),          # s60 NULL -> restore_random_mac + wifi_event_post
            (vap, 1, 1, cb, arg_ic, 0, 1, 5),    # pmw=1, ic116=1, s64==&g_ic[304], a1=0, cflag=1 -> clears cflag
            (vap, 0, 0, cb, arg_ic, 1, 1, 5),    # s64==&g_ic[304], a1=1, cflag=1 -> keeps cflag
            (vap, 0, 0, cb, arena + 0x1000, 0, 0, 5), # s64!=&g_ic[304], cflag=0
            (vap, 0, 0, 0, 0, 0, 0, 0x40),       # scan_id with bit 0 clear: only bit 7 is set
        ):
            yield case((0x10, a1), [
                *osi_base,
                (arena + 0x844, pack("<I", 0x99887766)),
                (arena + 0x890, pack("<I", 0x55443322)),
                (ic + 16, pack("<I", vap_p)), (ic + 116, pack("<I", ic116)),
                (arg_ic, pack("<I", 0xabcdef01)),
                (scan + 60, pack("<II", s60, s64)),
                (scan + 70, bytes([7, 1])), (scan + 276, pack("<I", sid)),
                (w22.PM_WAIT_RET, pack("<i", pmw)),
                (arena + 0x3330, bytes([cflag])),
                (arena + 0x3344, pack("<H", 42)),
            ])
        return
    if name == "scan_next_channel":
        chlist, cinfo, hch = arena + 0x1100, arena + 0x1200, arena + 0x1240
        for s155, s69, s72, s0, inr, ci8, hval, vap_p, reg_act, v320, s48, s56, coex in (
            (255, 1, 1, 0, 1, 3, 6, vap, 1, 0, 120, 360, 0),     # s69>=s72 -> s1=255 -> scan_done
            (6, 0, 1, 0, 0, 3, 6, vap, 1, 0, 120, 360, 0),       # !in_range -> skip -> scan_done
            (6, 0, 1, 0, 1, 1, 6, vap, 1, 0, 120, 360, 0),       # (ci8&3)!=3 -> skip
            (6, 0, 1, 0x800, 1, 3, 6, vap, 1, 0, 120, 360, 0),   # 0x800 & home==ch -> skip
            (6, 0, 1, 0x800, 1, 3, 1, vap, 1, 0, 120, 360, 0),   # 0x800 & home!=ch -> proceed
            (6, 0, 1, 0x8000, 1, 3, 1, vap, 1, 0, 120, 360, 0),  # 0x8000 & s1==s155 -> proceed
            (11, 0, 1, 0x8000, 1, 3, 1, vap, 1, 0, 120, 360, 0), # 0x8000 & s1!=s155 -> skip
            (6, 0, 1, 0x10000, 1, 515, 1, vap, 1, 0, 120, 360, 0), # 0x10000 & ci8&512 -> skip
            (6, 0, 1, 0x10000, 1, 3, 1, vap, 1, 0, 120, 360, 0),   # 0x10000 & !(ci8&512) -> proceed
            (6, 0, 1, 0, 1, 3, 1, 0, 1, 0, 120, 360, 0),         # vap==NULL -> log & return
            (6, 0, 1, 0x4000, 1, 3, 1, vap, 1, 5, 120, 360, 0),  # passive flag 0x4000, v320==5, s48<s56 -> clamp 120
            (6, 0, 1, 0x4000, 1, 3, 1, vap, 1, 5, 400, 360, 0),  # passive flag 0x4000, v320==5, s48>=s56
            (6, 0, 1, 0, 1, 3, 1, vap, 0, 5, 120, 360, 0),       # !reg_active -> passive
            (6, 0, 1, 0, 1, 3, 1, vap, 1, 5, 120, 360, 1),       # active, v320==5, s56!=s1, coex=1, s1<=120
            (6, 0, 1, 0, 1, 3, 1, vap, 1, 0, 240, 360, 1),       # active, coex=1, s1>120 -> divu
        ):
            yield case((), [
                *osi_base,
                (ic + 16, pack("<I", vap_p)), (vap + 320, bytes([v320])),
                (scan, pack("<I", s0)),
                (scan + 48, pack("<III", s48, 30, s56)),
                (scan + 69, bytes([s69, 1, 0, s72])),
                (scan + 76, pack("<I", chlist)), (scan + 155, bytes([s155])),
                (chlist, bytes([6])),
                (cinfo + 8, pack("<I", ci8)), (hch, bytes([hval])),
                (w22.REG_INRANGE_RET, pack("<i", inr)),
                (w22.CHM_INFO_RET, pack("<I", cinfo)),
                (w22.HOME_CH_RET, pack("<I", hch)),
                (w22.REG_ACTIVE_RET, pack("<i", reg_act)),
                (w22.PM_COEX_RET, pack("<i", coex)),
                (arena + 0x3340, b"\x00\x00"), (arena + 0x3110, pack("<I", 0)),
            ])

        # Strengthened cases. Each sets every input the original loop sets,
        # plus a channel list (cl) and a preset s_ch (sch) of its own.
        def next_case(s155=6, s0=0, ci8=3, hval=1, v320=0, s48=120, s56=360,
                      coex=0, reg_act=1, cl=b"\x06", sch=b"\x00\x00"):
            return case((), [
                *osi_base,
                (ic + 16, pack("<I", vap)), (vap + 320, bytes([v320])),
                (scan, pack("<I", s0)),
                (scan + 48, pack("<III", s48, 30, s56)),
                (scan + 69, bytes([0, 1, 0, len(cl)])),
                (scan + 76, pack("<I", chlist)), (scan + 155, bytes([s155])),
                (chlist, cl),
                (cinfo + 8, pack("<I", ci8)), (hch, bytes([hval])),
                (w22.REG_INRANGE_RET, pack("<i", 1)),
                (w22.CHM_INFO_RET, pack("<I", cinfo)),
                (w22.HOME_CH_RET, pack("<I", hch)),
                (w22.REG_ACTIVE_RET, pack("<i", reg_act)),
                (w22.PM_COEX_RET, pack("<i", coex)),
                (arena + 0x3340, sch), (arena + 0x3110, pack("<I", 0)),
            ])

        # des_chan 255 means "none": with DES_CHAN set, preferred becomes 0,
        # so only a channel-0 entry passes; channel 1 or 255 entries skip.
        for cl in (b"\x00", b"\x01", b"\xff", b"\x01\x00"):
            yield next_case(s155=255, s0=0x8000, cl=cl)
        # DES_CHAN clear: a channel other than des_chan is still scanned.
        yield next_case(s155=11, s0=0)
        yield next_case(s155=11, s0=0x10000)
        # type bit 0 alone does not select the home-channel skip (0x800 only).
        yield next_case(s0=1, hval=6)
        yield next_case(s0=0x801, hval=6, cl=b"\x06\x07")
        # chan-info bit 0x200 only skips with type 0x10000 set.
        yield next_case(s0=0, ci8=0x203)
        yield next_case(s0=1, ci8=0x203)
        yield next_case(s0=0x10001, ci8=0x203, cl=b"\x06\x07")
        # connected passive reduction needs active_max strictly below passive.
        yield next_case(s0=0x4000, v320=5, s48=360, s56=360)
        yield next_case(s0=0x4000, v320=5, s48=359, s56=360)
        yield next_case(s0=0, reg_act=0, v320=5, s48=360, s56=360)
        # s_ch[1] is always rewritten from channel_arg[1] (0).
        yield next_case(sch=b"\x55\x77")
        yield next_case(s0=0x4000, sch=b"\xaa\xbb")
        # coex scaling: max 121 scales the slice (150 * 121 / 120), 120 does not.
        yield next_case(coex=1, s48=121)
        yield next_case(coex=1, s48=119)
        yield next_case(coex=1, s48=120)
        yield next_case(coex=1, s0=0x4000, s56=121)
        return
    if name == "scan_prefer_chan":
        hch, ssid_p, owe = arena + 0x1000, arena + 0x1040, arena + 0x1080
        for sp, vap_p, priv_p, nvs_ssid, hist_cnt, hist_s, nvs_cnt, nvs_len, nvs_s, nvs1045, s153, owe_p, owe_s, owe_pref in (
            (0, vap, priv, b"X", 0, b"", 0, 0, b"", 0, 0, 0, b"", 0),                      # NULL ssid -> home chan
            (ssid_p, 0, 0, b"X", 0, b"", 0, 0, b"", 0, 0, 0, b"", 0),                      # vap==0 -> fallback 1
            (ssid_p, vap, 0, b"X", 0, b"", 0, 0, b"", 0, 0, 0, b"", 0),                    # priv==0 -> fallback 1
            (ssid_p, vap, priv, b"MyAP\x00", 0, b"", 0, 0, b"", 0, 0, 0, b"", 0),          # nvs match -> priv[171]
            (ssid_p, vap, priv, b"Other\x00", 1, b"MyAP\x00", 0, 0, b"", 0, 0, 0, b"", 0), # hist match
            (ssid_p, vap, priv, b"Other\x00", 1, b"NoMatch\x00", 1, 0, b"No\x00", 0, 0, 0, b"", 0), # nvs len<=0 -> no copy -> mismatch
            (ssid_p, vap, priv, b"Other\x00", 0, b"", 1, 4, b"NoMatch\x00", 0, 0, 0, b"", 0), # nvs mismatch
            (ssid_p, vap, priv, b"Other\x00", 0, b"", 1, 4, b"MyAP\x00", 0, 0, 0, b"", 0),    # nvs match, nvs1045=0
            (ssid_p, vap, priv, b"Other\x00", 0, b"", 1, 4, b"MyAP\x00", 1, 1, 0, b"", 0),    # nvs1045=1, s153!=0
            (ssid_p, vap, priv, b"Other\x00", 0, b"", 1, 4, b"MyAP\x00", 1, 0, 0, b"", 0),    # owe==NULL
            (ssid_p, vap, priv, b"Other\x00", 0, b"", 1, 4, b"MyAP\x00", 1, 0, owe, b"Longer\x00", 1), # len mismatch
            (ssid_p, vap, priv, b"Other\x00", 0, b"", 1, 4, b"MyAP\x00", 1, 0, owe, b"Diff\x00", 1),   # content mismatch
            (ssid_p, vap, priv, b"Other\x00", 0, b"", 1, 4, b"MyAP\x00", 1, 0, owe, b"MyAP\x00", 0),   # owe_pref==0
            (ssid_p, vap, priv, b"Other\x00", 0, b"", 1, 4, b"MyAP\x00", 1, 0, owe, b"MyAP\x00", 1),   # owe_pref==1 -> owe[84]!
        ):
            yield case((sp,), [
                (arena + 0x824, pack("<I", scan)),
                (ic + 16, pack("<I", vap_p)), (vap + 228, pack("<I", priv_p)), (priv + 171, bytes([11])),
                (ic + 757, bytes([0])),
                (hch, bytes([6])), (w22.HOME_CH_RET, pack("<I", hch)),
                (ssid_p, b"MyAP\x00"),
                (nvs + 8, nvs_ssid.ljust(32, b"\x00")),
                (nvs + 158, bytes([nvs_cnt])),
                (nvs + 160, pack("<I", nvs_len)), (nvs + 164, nvs_s.ljust(32, b"\x00")),
                (nvs + 160 + 139, bytes([9])),
                (nvs + 1045, bytes([nvs1045])),
                (scan + 153, bytes([s153])), (scan + 272, bytes([hist_cnt])),
                (scan + 164, hist_s.ljust(32, b"\x00")), (scan + 198, bytes([3])),
                (w22.OWE_DATA_RET, pack("<I", owe_p)),
                (owe + 40, owe_s.ljust(32, b"\x00")), (owe + 84, bytes([13])),
                (w22.OWE_PREF_RET, pack("<i", owe_pref)),
            ])

        # Strengthened cases: 32-byte SSID boundaries on every compare/copy,
        # history and NVS lists longer than one entry (entry stride), the NVS
        # "kind" word boundaries (0, 1, -1, 2), and OWE flag OR-in.
        def pref_case(arg, sta=(vap, priv), sta_ssid=b"X", sta_tail=b"\x00",
                      hist=(), nvs_ent=(), sta_owe=0, s153=0, owe_p=0,
                      owe_s=b"", owe_tail=b"\x00", owe_pref=0, ic757=0):
            vap_p, priv_p = sta
            w = [
                (arena + 0x824, pack("<I", scan)),
                (ic + 16, pack("<I", vap_p)), (vap + 228, pack("<I", priv_p)), (priv + 171, bytes([11])),
                (ic + 757, bytes([ic757])),
                (hch, bytes([6])), (w22.HOME_CH_RET, pack("<I", hch)),
                (ssid_p, arg.ljust(0x40, b"\x00")),
                (nvs + 8, sta_ssid.ljust(32, b"\x00")[:32] + sta_tail),
                (nvs + 158, bytes([len(nvs_ent)])),
                (nvs + 1045, bytes([sta_owe])),
                (scan + 153, bytes([s153])), (scan + 272, bytes([len(hist)])),
                (w22.OWE_DATA_RET, pack("<I", owe_p)),
                (owe + 40, owe_s.ljust(32, b"\x00")[:32] + owe_tail), (owe + 84, bytes([13])),
                (w22.OWE_PREF_RET, pack("<i", owe_pref)),
            ]
            for i, (hs, hc) in enumerate(hist):
                w.append((scan + 164 + i * 36, hs.ljust(34, b"\x00")[:34] + bytes([hc])))
            for i, (kind, es, tail, ch) in enumerate(nvs_ent):
                e = nvs + 160 + i * 140
                w.append((e, pack("<I", kind & 0xffffffff) + es.ljust(32, b"\x00")[:32] + tail))
                w.append((e + 139, bytes([ch])))
            return case((ssid_p,), w)

        B31, C32 = b"B" * 31, b"C" * 32
        # joined-AP compare is strncmp(.., 32): differs at byte 31 / equal through 32
        yield pref_case(B31 + b"X", sta_ssid=B31 + b"Y")
        yield pref_case(B31 + b"Y" + b"Z", sta_ssid=B31 + b"Y", sta_tail=b"Q")
        yield pref_case(b"MyAP", sta=(vap, 0), sta_ssid=b"MyAP")            # bss NULL -> skip eap match
        # history: match at index 1 and 2 (stride and channel offset)
        yield pref_case(b"MyAP", hist=((b"Zzz", 3), (b"MyAP", 7)))
        yield pref_case(b"MyAP", hist=((b"Zzz", 3), (b"Yyy", 4), (b"MyAP", 8)))
        yield pref_case(b"MyAP", hist=((b"Zzz", 3), (b"Yyy", 4)))          # no history match, falls to 1
        yield pref_case(C32[:31] + b"E", hist=((C32, 5),))                  # 32-byte history ssid mismatch
        yield pref_case(C32, hist=((C32, 5),))                              # 32-byte history ssid match
        # NVS kind word: copied only when kind is neither 0 nor -1
        for kind in (0, 1, 2, -1, -2, 0x7fffffff):
            yield pref_case(b"MyAP", nvs_ent=((kind, b"NoMatch", b"\x00", 9),))
        # NVS list: match at index 1 and 2
        yield pref_case(b"MyAP", nvs_ent=((4, b"Zzz", b"\x00", 9), (4, b"MyAP", b"\x00", 10)))
        yield pref_case(b"MyAP", nvs_ent=((4, b"Zzz", b"\x00", 9), (4, b"Yyy", b"\x00", 2),
                                         (4, b"MyAP", b"\x00", 12)))
        yield pref_case(b"MyAP", nvs_ent=((4, b"Zzz", b"\x00", 9), (4, b"Yyy", b"\x00", 2)))
        # history wins over NVS
        yield pref_case(b"MyAP", hist=((b"MyAP", 7),), nvs_ent=((4, b"MyAP", b"\x00", 10),))
        # NVS 32-byte ssid: copy is exactly 32 bytes (byte 36 of the entry is not copied)
        yield pref_case(C32[:31] + b"E", nvs_ent=((4, C32, b"D", 9),))
        yield pref_case(C32, nvs_ent=((4, C32, b"D", 9),))
        # OWE transition with 32-byte SSIDs: owe copy is exactly 32 bytes, buffer NUL-terminated
        for owe_s, owe_tail in ((C32, b"D"), (C32[:31], b"\x00"), (C32, b"\x00")):
            yield pref_case(C32, nvs_ent=((4, C32, b"D", 9),), sta_owe=1, owe_p=owe,
                            owe_s=owe_s, owe_tail=owe_tail, owe_pref=1, ic757=0x84)
        # OWE flag is OR-ed in; other probe modes and sta_owe values
        yield pref_case(b"MyAP", nvs_ent=((4, b"MyAP", b"\x00", 9),), sta_owe=1, owe_p=owe,
                        owe_s=b"MyAP", owe_pref=1, ic757=0xf2)
        yield pref_case(b"MyAP", nvs_ent=((4, b"MyAP", b"\x00", 9),), sta_owe=1, owe_p=owe,
                        owe_s=b"MyAP", owe_pref=-1, ic757=0x01)
        yield pref_case(b"MyAP", nvs_ent=((4, b"MyAP", b"\x00", 9),), sta_owe=2, s153=2, owe_p=owe,
                        owe_s=b"MyAP", owe_pref=1)
        yield pref_case(b"MyAP", nvs_ent=((4, b"MyAP", b"\x00", 9),), sta_owe=0x80, owe_p=owe,
                        owe_s=b"MyAP", owe_pref=1)
        # OWE ssid shorter / prefix of saved ssid
        yield pref_case(b"MyAPx", nvs_ent=((4, b"MyAPx", b"\x00", 9),), sta_owe=1, owe_p=owe,
                        owe_s=b"MyAP", owe_pref=1)
        return
    if name == "scan_op_end":
        owe = arena + 0x1000
        for pm_op, coex, s70, nvs860, s71, nvs1045, nvs863, owe_p, ic757, cbss, crc, ic758, a1, s0, force, ic20, vap_p, priv_p, s281, s48, s56, cur_d in (
            (0, 1, 8, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, vap, priv, 0, 120, 360, 0),       # coex=1,pm=0,s70&8,a1!=0 -> scan_done(0,1)
            (1, 0, 2, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, vap, priv, 0, 120, 360, 0),       # s70&2, s71!=0, s0=0 -> .L978 disarm + scan_done(0,0)
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 512, 0, 0, vap, priv, 0, 120, 360, 0),     # s70=0, owe=0, s0=512 -> skip disarm
            (0, 0, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, vap, priv, 0, 120, 360, 0),       # s70&4, nvs1045=0 -> s7=1 -> .L975
            (0, 0, 4, 0, 0, 1, 0, owe, 4, 1, 1, 0, 0, 0, 0, 0, vap, priv, 0, 120, 360, 0),     # nvs863=0, owe+cbss+crc -> .L976
            (0, 0, 4, 0, 0, 1, 9, owe, 4, 1, 0, 0, 0, 0, 0, 0, vap, priv, 0, 120, 360, 0),     # nvs863=9, crc=0, ic758=0, s70&4 -> .L976
            (0, 0, 4, 0, 0, 1, 5, owe, 4, 0, 0, 1, 0, 0, 0, 0, vap, priv, 0, 120, 360, 0),     # nvs863=5, cbss=0, ic758=1, s7=1 -> .L975
            (0, 0, 0, 0, 0, 0, 0, owe, 0, 0, 0, 0, 0, 0x100, 0, 0, 0, 0, 0, 120, 360, 0),      # ic757=0, s0&0x100, vap=0 -> .L985
            (0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x100, 0, 0, vap, priv, 0, 120, 360, 0),   # coex=1, force=0, s281=0 -> .L985
            (0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x100, 0, 0, vap, priv, 1, 30, 360, 200),  # s281=1, s48<=30 -> .L985
            (0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x100, 0, 0, vap, 0, 1, 120, 360, 200),    # priv=0 -> .L985
            (0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x4100, 0, 1, vap, priv, 0, 120, 360, 0),  # ic20!=0, 0x4000, s3=0 -> .L985
            (1, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x100, 1, 0, vap, priv, 0, 120, 360, 0),   # force=1, pm_op=1, coex=1 -> customized_slice
            (1, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x100, 0, 0, vap, priv, 1, 120, 360, 200), # force=0, s281=1 -> update_state
            (1, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x100, 0, 1, vap, priv, 0, 120, 360, 200), # force=0, s281=0, ic20=1 -> update_state
            (1, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x100, 0, 0, vap, priv, 0, 120, 360, 200), # force=0, s281=0, ic20=0 -> skip update
            (0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x100, 1, 1, vap, priv, 0, 120, 360, 200), # pm_op=0, coex=1 -> skip coex slice
            (1, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x100, 1, 1, vap, priv, 0, 120, 360, 200), # coex=0 at 0x26a -> .L989
            # force calls at 0x1ca, 0x232, 0x27e return 1, 1, 0; s281=0, ic20=0 -> 0x30a taken (no time-slice update)
            (1, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x100, 0x010202, 0, vap, priv, 0, 120, 360, 200),
            # owe queue path alone (not matched, ic758=1): cnx_rc_search result decides the finish
            (0, 0, 0, 0, 0, 0, 0, owe, 4, 1, 1, 1, 0, 0x100, 0, 0, vap, priv, 0, 120, 360, 0),
            (0, 0, 0, 0, 0, 0, 0, owe, 4, 1, 0, 1, 0, 0x100, 0, 0, vap, priv, 0, 120, 360, 0),
            (0, 0, 0, 0, 0, 0, 0, owe, 4, 0, 1, 1, 0, 0x100, 0, 0, vap, priv, 0, 120, 360, 0),
            # reserved_2f5[0] bits other than 4 do not enable the owe queue path
            (0, 0, 0, 0, 0, 0, 0, owe, 1, 1, 1, 1, 0, 0x100, 0, 0, vap, priv, 0, 120, 360, 0),
            (0, 0, 0, 0, 0, 0, 0, owe, 0xfb, 1, 1, 1, 0, 0x100, 0, 0, vap, priv, 0, 120, 360, 0),
            # matched, sta.owe=1, owe data NULL: minauth 0/9 keep scanning, others finish
            *[(0, 0, 4, 0, 0, 1, ma, 0, 0, 0, 0, 0, 0, 0x100, 0, 0, vap, priv, 0, 120, 360, 0)
              for ma in (0, 9, 1, 5, 8, 10)],
            # status!=0 with other ss_state bits: only MATCHED is cleared
            (0, 0, 0x15, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0x100, 0, 0, vap, priv, 0, 120, 360, 0),
            (0, 0, 0x1e, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0x100, 0, 0, vap, priv, 0, 120, 360, 0),
            (0, 0, 0xf3, 1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0x100, 0, 0, vap, priv, 0, 120, 360, 0),
            # type bits: bit 0 alone is a hint scan (disarm), 0x201 skips disarm, 0x40000 continues
            (0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, vap, priv, 0, 120, 360, 0),
            (0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x201, 0, 0, vap, priv, 0, 120, 360, 0),
            (0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x40000, 0, 1, vap, priv, 0, 120, 360, 200),
            # scan duration boundary: 50 + 70 == max 120 returns home, 50 + 69 does not
            (0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x100, 0, 1, vap, priv, 0, 120, 360, 70),
            (0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x100, 0, 1, vap, priv, 0, 120, 360, 69),
            # dwell boundary: active_max/passive 31 returns home, 30 does not
            (0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x100, 0, 1, vap, priv, 0, 31, 360, 200),
            (0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x4100, 0, 1, vap, priv, 0, 120, 31, 200),
            (0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x4100, 0, 1, vap, priv, 0, 120, 30, 200),
        ):
            yield case((0x11, a1), [
                *osi_base, *nested_next_channel,
                (ic + 16, pack("<II", vap_p, ic20)), (vap + 228, pack("<I", priv_p)),
                (ic + 757, bytes([ic757, ic758])),
                (nvs + 860, bytes([nvs860])), (nvs + 863, bytes([nvs863])), (nvs + 1045, bytes([nvs1045])),
                (scan, pack("<I", s0)), (scan + 48, pack("<III", s48, 30, s56)),
                (scan + 70, bytes([s70, s71])), (scan + 280, bytes([30, s281])),
                (arena + 0x3110, pack("<I", 50)), (arena + 0x3118, pack("<I", cur_d)), (arena + 0x311c, pack("<I", 120)),
                (w22.PM_OPEN_RET, pack("<i", pm_op)),
                (w22.PM_COEX_RET, pack("<i", coex)),
                (w22.OWE_DATA_RET, pack("<I", owe_p)),
                (w22.CHECK_BSS_RET, pack("<i", cbss)),
                (w22.CNX_RC_RET, pack("<I", crc)),
                (w22.PM_FORCE_RET, pack("<i", force if force < 2 else 0)),
                *([(w22.PM_FORCE_SEQ_TAG, pack("<II", w22.PM_FORCE_SEQ_MAGIC, force))] if force >= 2 else []),
            ])
        return
    if name == "scan_profile_check":
        wh, bss, ssid_ie, owe_ie, rsn_ie, wpa_ie, wapi_ie, rsnx_ie, rsn_ovr, rsnx_ovr, rates_ie = (
            arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1240,
            arena + 0x1280, arena + 0x12c0, arena + 0x1300, arena + 0x1340,
            arena + 0x1380, arena + 0x13c0, arena + 0x1400,
        )
        owe_d, misc_nvs, wpa_fn, wep_buf, pwd_nonempty, pwd_empty, cname = (
            arena + 0x1440, arena + 0x14c0, arena + 0x1500, arena + 0x1580,
            arena + 0x15c0, arena + 0x15e0, arena + 0x1600,
        )
        def mk_prof(**kw):
            ic24 = kw.get("ic24", 0)
            nvs865 = kw.get("nvs865", 0)
            ic659 = kw.get("ic659", 0)
            nvs1045 = kw.get("nvs1045", 0)
            ic665 = kw.get("ic665", 0)
            cap = kw.get("cap", 0)
            owe_ie_p = kw.get("owe_ie_p", 0)
            owe_len = kw.get("owe_len", 0)
            owe_match = kw.get("owe_match", False)
            opcl_r = kw.get("opcl_r", 0)
            hid_r = kw.get("hid_r", 1)
            ssid_len = kw.get("ssid_len", 4)
            ssid_s = kw.get("ssid_s", b"MyAP")
            bssid_set = kw.get("bssid_set", 0)
            a3 = kw.get("a3", 0)
            bssid_match = kw.get("bssid_match", True)
            v320 = kw.get("v320", 0)
            v152 = kw.get("v152", 0)
            rsn_p = kw.get("rsn_p", 0)
            wpa_p = kw.get("wpa_p", 0)
            wapi_p = kw.get("wapi_p", 0)
            rsn_ovr_p = kw.get("rsn_ovr_p", 0)
            rsnx_p = kw.get("rsnx_p", 0)
            rsnx_ovr_p = kw.get("rsnx_ovr_p", 0)
            rates_p = kw.get("rates_p", 0)
            rates_b = kw.get("rates_b", b"\x01\x02\x82\x84")
            nvs1192 = kw.get("nvs1192", 0)
            nvs864 = kw.get("nvs864", 0)
            nvs868 = kw.get("nvs868", 0)
            prsn_r = kw.get("prsn_r", 1)
            pwpa_r = kw.get("pwpa_r", 1)
            wpa_fn_p = kw.get("wpa_fn_p", wpa_fn)
            wep_cb = kw.get("wep_cb", w22.cb_addr("wpa_wep_cb"))
            rext_cb = kw.get("rext_cb", w22.cb_addr("wpa_rsn_ext_cb"))
            rext_r = kw.get("rext_r", 0)
            rext_b32 = kw.get("rext_b32", 0)
            wep_ret = kw.get("wep_ret", wep_buf)
            wep_len = kw.get("wep_len", 5)
            ic440 = kw.get("ic440", 0)
            ic509 = kw.get("ic509", 0)
            ic510 = kw.get("ic510", 3)
            ic656 = kw.get("ic656", 0)
            ic657 = kw.get("ic657", 0)
            ic658 = kw.get("ic658", 0)
            ic756 = kw.get("ic756", 0)
            nvs1047 = kw.get("nvs1047", 0)
            nvs1048 = kw.get("nvs1048", 0)
            nvs863 = kw.get("nvs863", 0)
            nvs862 = kw.get("nvs862", -100)
            b124 = kw.get("b124", 0)
            b140 = kw.get("b140", 0)
            b144 = kw.get("b144", -50)
            pwd_p = kw.get("pwd_p", pwd_nonempty)
            m4 = kw.get("m4", 0)
            m8 = kw.get("m8", 0)
            astr0 = kw.get("astr0", 5)
            astr1 = kw.get("astr1", 3)
            bl_r = kw.get("bl_r", 0)
            # Additive knobs (defaults keep the original cases' streams unchanged).
            noise = kw.get("noise", False)        # nonzero filler around every profile field
            nvs_ssid = kw.get("nvs_ssid", b"MyAP")
            frame_bssid = kw.get("frame_bssid", None)
            v164 = kw.get("v164", 0)
            b136 = kw.get("b136", 0)
            extra = kw.get("extra", ())
            bss_fill = (bytes(((i * 37 + 0x5b) & 0xff) or 1 for i in range(168)) if noise
                        else b"\x00" * 168)
            bssid_bytes = (frame_bssid if frame_bssid is not None else
                           b"\xaa\xbb\xcc\xdd\xee\xff" if bssid_match else b"\x11\x11\x11\x11\x11\x11")
            return case((wh, bss, 0, a3), [
                *osi_base,
                (arena + 0x84c, pack("<I", misc_nvs)),
                (arena + 0x3f80, b"\x00" * 16),
                (wh, b"\x00" * 10 + b"\x10\x22\x33\x44\x55\x66" + bssid_bytes),
                (ic + 16, pack("<I", vap)), (ic + 24, bytes([ic24])),
                (ic + 436, pack("<II", wpa_fn_p, ic440)),
                (ic + 509, bytes([ic509, ic510, 0, 3])),
                (ic + 656, bytes([ic656, ic657, ic658, ic659])),
                (ic + 665, bytes([ic665])), (ic + 756, bytes([ic756])),
                (vap + 152, pack("<I", v152)), (vap + 164, pack("<I", v164)), (vap + 320, bytes([v320])),
                (wpa_fn + 56, pack("<II", wep_cb, rext_cb)),
                (misc_nvs + 4, pack("<II", m4, m8)),
                (nvs + 4, pack("<I", len(nvs_ssid))), (nvs + 8, nvs_ssid + b"\x00"),
                (nvs + 47, b"12345\x00"),
                (nvs + 146, bytes([bssid_set]) + b"\xaa\xbb\xcc\xdd\xee\xff"),
                (nvs + 862, pack("<b", nvs862) + bytes([nvs863, nvs864, nvs865, 0, 0, nvs868])),
                (nvs + 1045, bytes([nvs1045, 0, nvs1047, nvs1048])),
                (nvs + 1192, bytes([nvs1192])),
                (bss, bss_fill),
                (bss + 6, pack("<H", cap)),
                (bss + 36, pack("<I", ssid_ie)), (bss + 44, pack("<I", rates_p)),
                (bss + 52, pack("<III", wpa_p, wapi_p, rsn_p)),
                (bss + 124, bytes([b124])),
                (bss + 128, pack("<II", owe_ie_p, rsnx_p)),
                (bss + 136, bytes([b136])), (bss + 140, pack("<Ii", b140, b144)),
                (bss + 152, pack("<II", rsn_ovr_p, rsnx_ovr_p)),
                (ssid_ie, bytes([0, ssid_len]) + ssid_s),
                (rates_ie, rates_b),
                (rsnx_ie, b"\xf4\x02\x20\x00"), (rsnx_ovr, b"\xdd\x02\x20\x00"),
                (owe_d, pack("<I", owe_len) + (b"MyAP" if owe_match else b"Diff")),
                (wep_buf, b"0123456789abc"), (pwd_nonempty, b"secret\x00"), (pwd_empty, b"\x00"), (cname, b"CCMP\x00"),
                (w22.OWE_DATA_RET, pack("<I", owe_d)),
                (w22.OWE_OPCL_RET, pack("<i", opcl_r)),
                (w22.CHECK_HID_RET, pack("<i", hid_r)),
                (w22.PARSE_RSN_RET, pack("<i", prsn_r)),
                (w22.PARSE_WPA_RET, pack("<i", pwpa_r)),
                (w22.PARSE_WAPI_RET, pack("<i", 1)),
                (w22.CIPHER_NAME_RET, pack("<I", cname)),
                (w22.STA_PWD_RET, pack("<I", pwd_p)),
                (w22.AUTH_STR_CNT, pack("<I", 0)),
                (w22.AUTH_STR_RET, pack("<i", astr0)),
                (w22.AUTH_STR_RET1, pack("<i", astr1)),
                (w22.CNX_BL_RET, pack("<i", bl_r)),
                (w22.WEP_KEY_RET, pack("<I", wep_ret)),
                (w22.WEP_LEN_OUT, pack("<I", wep_len)),
                (w22.RSN_EXT_RET, pack("<i", rext_r)),
                (w22.RSN_EXT_B32, pack("<I", rext_b32)),
                (w22.PARSE_RSN_B124, pack("<I", b124)),
                *extra,
            ])
        # 1. Early exits: ic24==2, nvs865!=0, OWE checks, hidden/ssid/bssid/cap/vap state
        yield mk_prof(ic24=2, nvs865=1)
        yield mk_prof(nvs1045=1, ic665=1, cap=0, owe_ie_p=0)             # OWE threshold fail
        yield mk_prof(nvs1045=1, ic665=1, cap=16, owe_len=4, owe_match=True) # OWE ssid match -> fail
        yield mk_prof(nvs1045=1, ic665=1, cap=0, owe_ie_p=owe_ie, owe_len=5, opcl_r=1) # OWE opcl=1 -> add_owe_ch
        yield mk_prof(nvs1045=1, ic665=0, owe_len=4, owe_match=False, opcl_r=0)
        yield mk_prof(hid_r=0, ssid_len=5)                              # ssid len mismatch
        yield mk_prof(hid_r=0, ssid_len=4, ssid_s=b"Diff")              # ssid content mismatch
        yield mk_prof(hid_r=0, ssid_len=4, ssid_s=b"MyAP", bssid_set=1, a3=0, bssid_match=False) # bssid mismatch
        yield mk_prof(bssid_set=1, a3=1, cap=2)                         # cap&2 -> incompatible
        yield mk_prof(bssid_set=1, a3=0, bssid_match=True, v320=5)      # v320==5 -> return 1
        yield mk_prof(v152=2)                                           # v152 in {2,3} -> return 0
        yield mk_prof(v152=5)                                           # v152==5 -> return 0
        # 2. RSN override + RSN + RSNX + WPA + WAPI + WEP + Open
        yield mk_prof(rsn_ovr_p=rsn_ovr, nvs1192=1)                     # override blocked by nvs1192
        yield mk_prof(rsn_ovr_p=rsn_ovr, nvs864=0)                      # override blocked by nvs864==0
        yield mk_prof(rsn_ovr_p=rsn_ovr, nvs864=1, prsn_r=0)            # override parse_rsn=0
        yield mk_prof(rsn_ovr_p=rsn_ovr, nvs864=1, prsn_r=1, rsnx_ovr_p=0) # override ok, no rsnx_ovr
        yield mk_prof(rsn_ovr_p=rsn_ovr, nvs864=1, prsn_r=1, rsnx_ovr_p=rsnx_ovr, wpa_fn_p=0) # wpa_fn NULL
        yield mk_prof(rsn_ovr_p=rsn_ovr, nvs864=1, prsn_r=1, rsnx_ovr_p=rsnx_ovr, rext_cb=0)  # rext_cb NULL
        yield mk_prof(rsn_ovr_p=rsn_ovr, nvs864=1, prsn_r=1, rsnx_ovr_p=rsnx_ovr, rext_r=1)   # rext_r!=0
        yield mk_prof(rsn_ovr_p=rsn_ovr, nvs864=1, prsn_r=1, rsnx_ovr_p=rsnx_ovr, rext_r=0, rsn_p=rsn_ie, wpa_p=wpa_ie) # s5!=0 skips rsn & wpa
        yield mk_prof(rsn_p=rsn_ie, prsn_r=0, wpa_p=wpa_ie, nvs868=1)   # rsn=0, nvs868=1 -> .L613
        yield mk_prof(rsn_p=rsn_ie, prsn_r=0, rsnx_p=rsnx_ie, wpa_p=wpa_ie) # rsn=0, rsnx!=0 -> 0x1de s2==0
        yield mk_prof(rsn_p=rsn_ie, prsn_r=1, rsnx_p=rsnx_ie, wpa_fn_p=0) # rsn=1, rsnx wpa_fn NULL
        yield mk_prof(rsn_p=rsn_ie, prsn_r=1, rsnx_p=rsnx_ie, rext_cb=0)  # rsn=1, rsnx rext_cb NULL
        yield mk_prof(rsn_p=rsn_ie, prsn_r=1, rsnx_p=rsnx_ie, rext_r=1)   # rsn=1, rsnx fail -> .L799
        yield mk_prof(rsn_p=rsn_ie, prsn_r=1, rsnx_p=rsnx_ie, rext_r=0, wpa_p=wpa_ie, pwpa_r=0) # rsn=1, wpa=0
        yield mk_prof(rsn_p=rsn_ie, prsn_r=1, wpa_p=wpa_ie, pwpa_r=1, b124=7) # wpa=1, b124=7
        yield mk_prof(rsn_p=rsn_ie, prsn_r=1, wpa_p=wpa_ie, pwpa_r=1, ic440=1) # wpa=1, ic440!=0
        yield mk_prof(rsn_p=rsn_ie, prsn_r=1, wpa_p=wpa_ie, pwpa_r=1, ic510=1) # wpa=1, ic510==1 -> b124=2
        yield mk_prof(rsn_p=rsn_ie, prsn_r=1, wpa_p=wpa_ie, pwpa_r=1, ic510=3) # wpa=1, ic510!=1 -> b124=4
        yield mk_prof(wpa_p=wpa_ie, pwpa_r=0)                           # wpa-only parse fail -> return 0
        yield mk_prof(wpa_p=wpa_ie, pwpa_r=1)                           # wpa-only parse ok
        yield mk_prof(wpa_p=wpa_ie, ic659=1)                            # s6!=0 -> .L613 incompatible
        yield mk_prof(wapi_p=wapi_ie)                                   # WAPI
        yield mk_prof(cap=16, wpa_fn_p=0)                               # WEP wpa_fn NULL
        yield mk_prof(cap=16, wep_cb=0)                                 # WEP cb NULL
        yield mk_prof(cap=16, wep_ret=0)                                # WEP key parse NULL
        yield mk_prof(cap=16, wep_len=7)                                # WEP bad len
        yield mk_prof(cap=16, wep_len=5)                                # WEP-40 ok
        yield mk_prof(cap=16, wep_len=13)                               # WEP-104 ok
        yield mk_prof(cap=16, wep_len=12)                               # WEP len 12 (12 & -9 == 4? wait 5&~8=5, 13&~8=5, 21&~8=21!) -> test 5 & 13
        # 3. Rates loop + RSNX H2E/PMF + SAE/WPA3/OWE/password/authmode/RSSI/blacklist
        yield mk_prof(rsn_p=rsn_ie, rates_p=rates_ie, rates_b=b"\x01\x03\x82\xfb\x84", nvs1047=1, b124=6) # 0xfb&0x7f==123, nvs1047!=0
        yield mk_prof(rsn_p=rsn_ie, rates_p=rates_ie, rates_b=b"\x01\x03\x82\xfb\x84", nvs1047=0, b124=5) # b124!=6
        yield mk_prof(rsn_p=rsn_ie, rates_p=rates_ie, rates_b=b"\x01\x03\x82\xfb\x84", nvs1047=0, b124=6) # SAE H2E required -> fail
        yield mk_prof(rsn_p=rsn_ie, rsnx_p=rsnx_ie, nvs1047=1, nvs1048=0, rext_b32=0x60)    # H2E+PK bits set
        yield mk_prof(rsn_p=rsn_ie, rsnx_p=rsnx_ie, nvs1047=1, nvs1048=0, rext_b32=0x00)    # nvs1047=1, bit32 clear -> 0x51e
        yield mk_prof(rsn_p=rsn_ie, rsnx_p=rsnx_ie, nvs1047=3, nvs1048=2, rext_b32=0x00)    # nvs1047=3, nvs1048=2
        yield mk_prof(nvs1048=1, ic657=0)                               # PK required -> fail
        yield mk_prof(nvs1048=1, ic657=1)                               # PK required -> pass (0x55a)
        yield mk_prof(nvs1048=0, ic658=1, ic657=0)                      # ic658=1, ic657=0 -> fail
        yield mk_prof(nvs1047=1, ic656=0)                               # H2E required -> fail
        # ic509 == 16 (SAE/WPA3 downgrade logic)
        yield mk_prof(rsn_p=rsn_ie, rsnx_p=rsnx_ie, ic509=16, nvs1047=1, rext_b32=0x20, ic656=1) # h2e ok, nvs1047=1
        yield mk_prof(rsn_p=rsn_ie, rsnx_p=rsnx_ie, ic509=16, nvs1047=3, rext_b32=0x20, b140=512, b124=6) # 512, b124=6, s5!=0 -> ic509=9
        yield mk_prof(rsn_p=rsn_ie, rsnx_p=rsnx_ie, ic509=16, nvs1047=0, rext_b32=0x00, b140=512, b124=7) # 512, b124=7, s5==0 -> ic509=9
        yield mk_prof(rsn_p=rsn_ie, rsnx_p=rsnx_ie, ic509=16, nvs1047=3, rext_b32=0x20, b140=512, b124=3) # 512, b124=3 -> .L642 s5!=0, s2>1 -> .L801
        yield mk_prof(rsn_p=rsn_ie, rsnx_p=rsnx_ie, ic509=16, nvs1047=0, rext_b32=0x20, b140=512, b124=3) # 512, b124=3 -> .L642 s5!=0, s2=255 -> .L801
        yield mk_prof(rsn_p=rsn_ie, rsnx_p=rsnx_ie, ic509=16, nvs1047=0, rext_b32=0x00, b140=512, b124=3) # 512, b124=3 -> .L642 s5==0 -> .L795
        yield mk_prof(rsn_p=rsn_ie, rsnx_p=rsnx_ie, ic509=16, nvs1047=3, rext_b32=0x20, b140=256, b124=7) # !512, b124=7, 256, s5!=0 -> ic509=8
        yield mk_prof(rsn_p=rsn_ie, rsnx_p=rsnx_ie, ic509=16, nvs1047=0, rext_b32=0x00, b140=256, b124=7) # !512, b124=7, 256, s5==0 -> ic509=8
        yield mk_prof(rsn_p=rsn_ie, rsnx_p=rsnx_ie, ic509=16, nvs1047=3, rext_b32=0x20, b140=0, b124=7)   # !512, b124=7, !256, s5!=0 -> ic509=5
        yield mk_prof(rsn_p=rsn_ie, rsnx_p=rsnx_ie, ic509=16, nvs1047=0, rext_b32=0x00, b140=0, b124=7)   # !512, b124=7, !256, s5==0 -> ic509=5
        yield mk_prof(rsn_p=rsn_ie, rsnx_p=rsnx_ie, ic509=16, nvs1047=3, rext_b32=0x20, b140=0, b124=4)   # !512, b124!=7 -> .L642
        # b124 == 9 (OWE)
        yield mk_prof(rsn_p=rsn_ie, b124=9, nvs863=9, nvs1045=0)                      # OWE disabled -> .L799
        yield mk_prof(rsn_p=rsn_ie, b124=9, nvs863=9, nvs1045=1, pwd_p=pwd_nonempty)  # OWE with password -> .L804
        yield mk_prof(rsn_p=rsn_ie, b124=9, nvs863=0, pwd_p=pwd_empty)                # OWE with empty password
        # Password / enterprise / WPS / DPP / authmode / RSSI / blacklist
        yield mk_prof(rsn_p=rsn_ie, pwd_p=pwd_empty, m4=1, m8=0, ic440=0, ic756=0, b124=3)  # empty pwd, non-open -> fail
        yield mk_prof(pwd_p=pwd_empty, m4=1, m8=0, ic440=0, ic756=0, b124=0)                # empty pwd, m8==0, open -> hits 0x8fa!
        yield mk_prof(pwd_p=pwd_empty, m4=1, m8=3, ic440=0, ic756=0, b124=0)                # empty pwd, open -> ok
        yield mk_prof(rsn_p=rsn_ie, pwd_p=pwd_empty, m4=1, m8=1, ic440=0, ic756=0, b124=3)  # m8!=0 && m8!=3 -> ok
        yield mk_prof(rsn_p=rsn_ie, pwd_p=pwd_empty, m4=0, ic440=1, b124=16)                # ic440!=0, b124==16 -> ok
        yield mk_prof(rsn_p=rsn_ie, pwd_p=pwd_empty, m4=0, ic440=1, b124=5)                 # ic440!=0, b124 in mask -> ok
        yield mk_prof(rsn_p=rsn_ie, pwd_p=pwd_empty, m4=0, ic440=1, b124=3)                 # ic440!=0, b124<5 -> fail
        yield mk_prof(rsn_p=rsn_ie, pwd_p=pwd_empty, m4=0, ic440=1, b124=8)                 # ic440!=0, b124 not in mask -> fail
        yield mk_prof(rsn_p=rsn_ie, pwd_p=pwd_empty, ic756=1, b124=3)                       # ic756=1, b124 in 2..4 -> fail
        yield mk_prof(rsn_p=rsn_ie, pwd_p=pwd_empty, ic756=1, b124=6)                       # ic756=1, b124 in 6..7 -> fail
        yield mk_prof(rsn_p=rsn_ie, pwd_p=pwd_empty, ic756=1, b124=13)                      # ic756=1, b124=13 -> ok
        yield mk_prof(ic509=15, pwd_p=pwd_nonempty)                           # ic509=15 with pwd -> fail
        yield mk_prof(ic509=15, pwd_p=pwd_empty)                              # ic509=15 empty pwd -> ok
        yield mk_prof(rsn_p=rsn_ie, b124=13, ic756=0)                         # b124=13, ic756=0 -> fail
        yield mk_prof(rsn_p=rsn_ie, b124=18)                                  # b124 > 17 -> auth threshold fail
        yield mk_prof(rsn_p=rsn_ie, b124=3, astr0=2, astr1=5)                 # astr0 < astr1 -> auth threshold fail
        yield mk_prof(rsn_p=rsn_ie, b124=3, b144=-90, nvs862=-70)             # RSSI < threshold -> fail
        yield mk_prof(rsn_p=rsn_ie, b124=3, bl_r=1)                           # blacklisted -> fail
        yield mk_prof(rsn_p=rsn_ie, b124=3, bl_r=0)                           # FULL PASS -> return 1!
        # 4. Kill cases (round 2 cluster r2netmisc). P is the full-pass profile.
        P = dict(rsn_p=rsn_ie, b124=3)
        R = dict(rsn_p=rsn_ie, prsn_r=1, rsnx_p=rsnx_ie, b124=3)
        yield mk_prof(hid_r=0, **P)                                     # non-hidden SSID match -> full pass
        yield mk_prof(nvs865=1, wpa_p=wpa_ie, pwpa_r=1)                 # nvs865 rejects WPA (PMF required)
        yield mk_prof(nvs1045=1, ic665=1, cap=1, owe_ie_p=0, **P)       # OWE: cap bit 0 only is legacy open
        yield mk_prof(nvs1045=1, ic665=1, cap=0, owe_ie_p=0, rsnx_p=rsnx_ie, **P)  # OWE: 128 zero, 132 not
        yield mk_prof(nvs1045=1, owe_len=0, nvs_ssid=b"", **P)          # OWE length 0, empty sta SSID
        yield mk_prof(nvs1045=1, owe_len=1, owe_match=True, nvs_ssid=b"M", **P)  # OWE length 1 match -> 0
        yield mk_prof(bssid_set=0, bssid_match=False, **P)              # BSSID unset: mismatch ignored
        yield mk_prof(bssid_set=1, frame_bssid=b"\xaa\xbb\xcc\xdd\xee\x00", **P)  # last BSSID byte differs
        yield mk_prof(bssid_set=1, bssid_match=False, extra=[(nvs + 145, b"\x00")], **P)
        yield mk_prof(cap=1, **P)                                       # cap bit 0 with RSN
        yield mk_prof(cap=1)                                            # cap bit 0, open
        for v in (1, 3, 4):
            yield mk_prof(v152=v, **P)                                  # vap state around {2,3}
        yield mk_prof(noise=True, **P)
        yield mk_prof(noise=True)
        yield mk_prof(noise=True, wpa_p=wpa_ie, pwpa_r=1)
        yield mk_prof(noise=True, wpa_p=wpa_ie, pwpa_r=0)
        yield mk_prof(noise=True, wapi_p=wapi_ie)
        yield mk_prof(noise=True, nvs1045=1, ic665=1, cap=0, owe_ie_p=0)
        yield mk_prof(v164=0xa5a5a5a5, **P)                             # privacy flag keeps other bits
        yield mk_prof(v164=0xa5a5a5a5)
        yield mk_prof(wapi_p=wapi_ie, b124=3)                           # WAPI must clear profile[124]
        yield mk_prof(wapi_p=0x01000000)                                # WAPI pointer, top byte only
        yield mk_prof(wapi_p=0x000000ff)                                # WAPI pointer, low byte only
        yield mk_prof(rsn_p=rsn_ie, prsn_r=1, wapi_p=0x5a, b124=3)      # RSN with WAPI low byte, no WPA
        yield mk_prof(rsn_p=rsn_ie, prsn_r=1, wpa_p=wpa_ie, pwpa_r=1, ic440=0x01000000)
        yield mk_prof(rsn_p=rsn_ie, pwd_p=pwd_empty, ic440=0x01000000, b124=5)
        yield mk_prof(rsn_p=rsn_ie, ic440=0x01000000, b124=3)
        for rb in (b"\x01\x03\x82\x84\xfb", b"\x01\x02\x82\x84\xfb", b"\x01\x02\xfb\x84",
                   b"\x01\x01\x82\xfb", b"\x01\x02\x82\x84", b"\x01\x7b"):
            yield mk_prof(rsn_p=rsn_ie, rates_p=rates_ie, rates_b=rb, nvs1047=0, b124=6)
        yield mk_prof(**R, rext_b32=0x01, nvs1047=1)
        yield mk_prof(**R, rext_b32=0x40, nvs1048=2)
        yield mk_prof(**R, rext_b32=0x01, nvs1048=0)
        yield mk_prof(**{**R, "b124": 7}, ic509=16, rext_b32=0x01, nvs1047=0, b140=0)
        yield mk_prof(**{**R, "b124": 7}, ic509=16, rext_b32=0x20, nvs1047=2, b140=0, ic656=1)
        yield mk_prof(**{**R, "b124": 6}, ic509=16, b140=1)
        yield mk_prof(**{**R, "b124": 7}, ic509=16, b140=1)
        yield mk_prof(rsn_p=rsn_ie, b124=3, m4=0, ic756=1)              # password set, DPP configured
        for v in (1, 2, 4, 5, 7, 8):
            yield mk_prof(rsn_p=rsn_ie, pwd_p=pwd_empty, ic756=1, b124=v)
        yield mk_prof(rsn_p=rsn_ie, pwd_p=pwd_empty, ic756=1, b124=3,
                      extra=[(ic + 755, b"\x00"), (ic + 757, b"\x00")])
        for v in (10, 11, 14, 15, 16):
            yield mk_prof(rsn_p=rsn_ie, ic440=1, b124=v)                # enterprise AKM list
        yield mk_prof(rsn_p=rsn_ie, ic440=1, ic756=1, b124=13)
        yield mk_prof(rsn_p=rsn_ie, b124=9, pwd_p=pwd_empty, ic440=1, nvs863=0)
        yield mk_prof(rsn_p=rsn_ie, b124=17)                            # auth == 17 limit
        yield mk_prof(rsn_p=rsn_ie, b124=3, astr0=4, astr1=4)           # equal strength passes
        yield mk_prof(rsn_p=rsn_ie, b124=3, b144=-70, nvs862=-70)       # RSSI equal to threshold passes
        for kw2 in (dict(rsnx_p=rsnx_ie), dict(rsnx_ovr_p=rsnx_ovr), dict(owe_ie_p=0x01000000),
                    dict(rsnx_p=0x000000ff), dict(rsnx_ovr_p=0x01000000), dict(rsnx_ovr_p=0x000000ff)):
            yield mk_prof(wpa_fn_p=0, **kw2)                            # RSNX pointer test, null parser table
        for r in (1, 0):
            yield mk_prof(wpa_p=wpa_ie, pwpa_r=r, rsnx_p=0x01000000)    # WPA-only: profile[135] nonzero
        yield mk_prof(rsn_p=rsn_ie, pwd_p=pwd_empty, ic440=0x01000000, b124=3)  # enterprise, PSK AKM
        yield mk_prof(rsn_p=rsn_ie, rates_p=rates_ie, rates_b=b"\x01\x7b" + b"\x00" * 123,
                      nvs1047=0, b124=6)                                # rate count 0x7b, no H2E rate
        # n80-refresh (2026-12-21): case 3 again, with OWE transition element bytes on which the
        # retail scan_parse_owe_opclass_chan agrees with the wave22 stub (tools/hook_value_check.py):
        # length 17, SSID length 4, so two bytes remain; it returns 1 and writes (0, 6) to the two
        # zeroed stack bytes, as the stub does (return 1, *a2 = 6, *a1 left 0). Case 3 is labelled
        # beyond-domain in domain_overrides.json because its element is all zero bytes. The element
        # is received-frame content (any bytes in domain). Appended last so indices stay stable.
        yield mk_prof(nvs1045=1, ic665=1, cap=0, owe_ie_p=owe_ie, owe_len=5, opcl_r=1,
                      extra=((owe_ie, b"\xdd\x11\x50\x6f\x9a\x1c\x02\x11\x22\x33\x44\x55"
                                      b"\x04MyAP\x00\x06"),))
        # Audit A-1222-full twins, appended last. (1) A received SSID element of length 0, on which the
        # retail scan_check_hidden returns 1 as the stub does (the default hid_r = 1 is inconsistent with
        # the visible "MyAP" element of the other cases). (2) Case 80 with a consistent threshold: AP
        # authmode 3 (strength 4) under threshold authmode 6 (strength 7), the stub returning retail's
        # cnx_get_authtype_strength values (case 80 is labelled beyond domain).
        yield mk_prof(ssid_len=0, ssid_s=b"", hid_r=1)
        yield mk_prof(rsn_p=rsn_ie, b124=3, nvs863=6, astr0=4, astr1=7)
        return
    return FALLTHROUGH
