# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave27', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave27_callbacks as w27
    from cases import IC
    osi_tbl = arena + 0x3200
    osi_base = [
        (arena + 0x840, pack("<I", osi_tbl)),
        (osi_tbl + 84, pack("<I", w27.CALLBACK_ADDRS["osi_lock_cb"])),
        (osi_tbl + 88, pack("<I", w27.CALLBACK_ADDRS["osi_unlock_cb"])),
        (osi_tbl + 424, pack("<I", w27.CALLBACK_ADDRS["osi_pti_cb"])),
        (arena + 0x3608, pack("<I", 0x403700)),
    ]
    if name == "esp_wifi_internal_tx_is_stop":
        yield case((), [])
        return
    if name == "ieee80211_reg_encap_amsdu_cb":
        for fn in (0, 0x40012340):
            yield case((fn,), [(arena + 0x3600, pack("<I", 0xdeadbeef))])
        return
    if name == "ieee80211_output":
        for ifx, buf, ln, rc in ((0, arena + 0x1000, 128, 0), (1, arena + 0x1200, 64, 0x3001)):
            yield case((ifx, buf, ln), [(w27.RET_MAP["ieee80211_output_do"], pack("<I", rc))])
        return
    if name == "ieee80211_get_nvs_he_dcm_max_constellation_tx":
        nvs_buf = arena + 0x1000
        for v in (0, 1, 3):
            yield case((), [(arena + 0x800, pack("<I", nvs_buf)), (nvs_buf + 1142, bytes([v]))])
        return
    if name == "wifi_is_started":
        for v in (0, 1):
            yield case((), [(ic + 580, bytes([v]))])
        return
    if name == "ieee80211_reg_netstack_buf_cb":
        for ref_cb, free_cb in ((0x40010000, 0x40020000), (0, 0x40030000)):
            yield case((ref_cb, free_cb), [(arena + 0x3610, pack("<I", 1)), (arena + 0x3604, pack("<I", 2))])
        return
    if name == "ieee80211_vnd_ie_size":
        for t in (0, 3, 5, 6, 10):
            yield case((t,), [(w27.RET_MAP["ieee80211_vnd_ie_size.part.0"], pack("<I", 17 + t))])
        return
    if name == "ieee80211_is_tx_allowed":
        ni = arena + 0x1000
        for st in (0, 1, 2, 3):
            for eapol in (0, 1):
                yield case((ni, eapol), [(ni + 36, bytes([st]))])
        return
    if name == "add_appie":
        dst, ie = arena + 0x1000, arena + 0x1200
        for ln in (0, 4, 12):
            yield case((dst, ie), [(ie, pack("<H", ln) + bytes(range(1, 1 + max(ln, 1))))])
        return
    if name == "ieee80211_amsdu_length_check":
        eb = arena + 0x1000
        for eb_len, cur in ((100, 200), (100, 1442), (100, 1443), (101, 1439)):
            yield case((eb, cur), [(eb + 22, pack("<H", eb_len))])
        return
    if name in ("ieee80211_add_assoc_req_ies", "ieee80211_add_assoc_resp_ies",
                "ieee80211_add_probe_req_ies", "ieee80211_add_beacon_app_ies",
                "ieee80211_add_probe_resp_app_ies"):
        off = {
            "ieee80211_add_probe_req_ies": 40,
            "ieee80211_add_assoc_req_ies": 44,
            "ieee80211_add_assoc_resp_ies": 48,
            "ieee80211_add_beacon_app_ies": 636,
            "ieee80211_add_probe_resp_app_ies": 640,
        }[name]
        dst, obj, ie = arena + 0x1000, arena + 0x1200, arena + 0x1600
        yield case((dst, obj), [(obj + off, pack("<I", 0))])
        yield case((dst, obj), [(obj + off, pack("<I", ie)), (ie, pack("<H", 6) + b"\xdd\x04\x11\x22\x33\x44")])
        return
    if name == "ieee80211_recycle_cache_eb":
        eb, desc, pkt = arena + 0x1000, arena + 0x1100, arena + 0x1200
        yield case((eb,), [(eb, pack("<I", 0))])
        yield case((eb,), [(eb, pack("<I", pkt)), (eb + 4, pack("<I", desc)), (eb + 16, pack("<I", arena + 0x1400)), (arena + 0x3604, pack("<I", 0))])
        yield case((eb,), [(eb, pack("<I", pkt)), (eb + 4, pack("<I", desc)), (eb + 16, pack("<I", arena + 0x1400)), (arena + 0x3604, pack("<I", w27.CALLBACK_ADDRS["netstack_free_cb"]))])
        return
    if name == "is_wapi_alloc_tx_buf":
        ni, node_obj, key_obj = arena + 0x1000, arena + 0x1400, arena + 0x1600
        yield case((ni,), [(ni + 12, pack("<I", 0))])
        yield case((ni,), [(ni + 12, pack("<I", 1)), (ni + 308, b"\x02"), (ic + (80 + 2) * 4, pack("<I", 0))])
        for alg in (3, 4, 5):
            yield case((ni,), [
                (ni + 12, pack("<I", 1)), (ni + 308, b"\x02"),
                (ic + (80 + 2) * 4, pack("<I", node_obj)),
                (node_obj + 160, pack("<I", key_obj)),
                (key_obj, pack("<I", alg)),
            ])
        return
    if name == "esp_wifi_internal_tx":
        for ifx, buf, ln, rc in ((0, arena + 0x1000, 64, 0), (1, arena + 0x1200, 128, 0x3002)):
            yield case((ifx, buf, ln), [(w27.RET_MAP["ieee80211_output_do"], pack("<I", rc))])
        return
    if name == "ieee80211_set_tx_pti":
        eb, desc = arena + 0x1000, arena + 0x1100
        # Hook audit (evidence/c3-snowball-08/libnet80211/hook-audit/README.md): in the default sdkconfig
        # coexistence is off and ESP-IDF's coex_pti_get_wrapper never writes *pti, so the pti the
        # body stored at sp+15 stays 0. The cases where the hook writes a pti are beyond domain; the
        # PTI_NO_WRITE cases are the in-domain ones.
        import domain_label
        for a1 in (0, 5, 12):
            item = case((eb, a1), [*osi_base, (eb + 44, pack("<I", desc))])
            yield (item[0], domain_label.label(item[1], "osi_pti_cb writes *pti; with coexistence off (default "
                   "sdkconfig) coex_pti_get_wrapper returns without writing it (hook-audit README)"))
        for a1 in (0, 5, 12):
            yield case((eb, a1), [*osi_base, (eb + 44, pack("<I", desc)), (desc + 32, b"\x5a\x5a\x5a\x5a"),
                                  (arena + w27.PTI_NO_WRITE_TAG, pack("<I", w27.PTI_NO_WRITE_MAGIC))])
        return
    if name == "ieee80211_output_init":
        yield case((), [(arena + 0x3614, pack("<II", 0xdeadbeef, 0x12345678)), (arena + 0x3600, pack("<I", 0))])
        return
    if name == "ieee80211_vnd_ie_size.part.0":
        e1, e2 = arena + 0x1000, arena + 0x1100
        for idx in (0, 2):
            for p1, f1, l1 in ((0, 0, 0), (e1, 0, 10), (e1, 1, 14)):
                for p2, f2, l2 in ((0, 0, 0), (e2, 0, 20), (e2, 1, 22)):
                    yield case((idx,), [
                        (ic + (idx + 20) * 8, pack("<I", p1)),
                        (ic + idx * 8 + 164, pack("<I", p2)),
                        (e1 + 4, pack("<IH", f1, l1)),
                        (e2 + 4, pack("<IH", f2, l2)),
                    ])
        return
    if name == "ieee80211_set_hmac_stop":
        for v in (0, 1):
            yield case((v,), [*osi_base, (ic + 580, bytes([v ^ 1]))])
        return
    if name == "esp_wifi_internal_tx_by_ref":
        for ifx, buf, ln, ref, rc in ((0, arena + 0x1000, 64, arena + 0x1400, 0), (1, arena + 0x1200, 128, 0, 0x3003)):
            yield case((ifx, buf, ln, ref), [(w27.RET_MAP["ieee80211_output_do"], pack("<I", rc))])
        return
    if name == "ieee80211_amsdu_adjust_last_length":
        eb = arena + 0x1000
        for a1, a2 in ((10, 500), (12, 500), (13, 500), (15, 500)):
            yield case((eb, a1, a2), [(eb + 22, pack("<H", 600))])
        return
    if name == "ieee80211_align_eb":
        eb, desc = arena + 0x1000, arena + 0x1100
        for delta in (0, 4, 16):
            yield case((eb, delta), [
                (eb + 4, pack("<I", desc)), (eb + 20, pack("<HH", 24, 100)),
                (desc, pack("<II", 0x20000123, arena + 0x2000)),
            ])
        return
    if name == "ieee80211_wapi_alloc_tx_buf":
        eb, desc = arena + 0x1000, arena + 0x1100
        # arity-crossarchive-01: a0 is the payload pointer (ieee80211_output_do/_process),
        # passed to ic_ebuf_alloc as a0 - 18.
        pbuf = arena + 0x1600
        yield case((pbuf, 20), [(w27.RET_MAP["ic_ebuf_alloc"], pack("<I", 0))])
        yield case((pbuf, 20), [
            (w27.RET_MAP["ic_ebuf_alloc"], pack("<I", eb)),
            (eb + 4, pack("<I", desc)), (eb + 22, pack("<H", 120)),
            (desc, pack("<II", 0xabc00050, arena + 0x2000)),
        ])
        return
    if name == "ieee80211_post_hmac_tx":
        eb = arena + 0x1000
        yield case((eb,), [(ic + 580, b"\x01")])
        for pp_rc in (0, 1):
            yield case((eb,), [
                (ic + 580, b"\x00"),
                (arena + 0x3614, pack("<II", 0, arena + 0x3614)),
                (w27.RET_MAP["pp_post"], pack("<I", pp_rc)),
            ])
        return
    if name == "ieee80211_alloc_deauth":
        eb, desc = arena + 0x1000, arena + 0x1100
        yield case((arena + 0x1200, arena + 0x1300, 7), [(w27.RET_MAP["ieee80211_getmgtframe"], pack("<I", 0))])
        yield case((arena + 0x1200, arena + 0x1300, 7), [
            (w27.RET_MAP["ieee80211_getmgtframe"], pack("<I", eb)),
            (eb + 4, pack("<I", desc)), (desc + 4, pack("<I", arena + 0x29c0)),
        ])
        return
    if name == "ieee80211_add_tie_param":
        dst, ni = arena + 0x1000, arena + 0x1200
        yield case((dst, ni), [(ni + 764, b"\x00")])
        yield case((dst, ni), [(ni + 764, b"\x01"), (ni + 928, pack("<I", 100000)), (arena + 0x890, pack("<I", 100000 + (500 << 10)))])
        yield case((dst, ni), [(ni + 764, b"\x01"), (ni + 928, pack("<I", 100000)), (arena + 0x890, pack("<I", 100000 + (2000 << 10)))])
        # Round 3: elapsed 1499 / 1500 / 1501 TUs either side of the 1500 limit (with
        # sub-TU noise below bit 10, and a start time that makes now wrap).
        for start, el in ((100000, 1499), (100000, 1500), (100000, 1501), (0xffffff00, 1500), (0xffffff00, 1501)):
            yield case((dst, ni), [(ni + 764, b"\x01"), (ni + 928, pack("<I", start)),
                                   (arena + 0x890, pack("<I", (start + (el << 10) + 0x3ff) & 0xffffffff))])
        return
    if name == "ieee80211_output_pending_eb":
        eb1, eb2 = arena + 0x1000, arena + 0x1100
        yield case((), [(ic + 420, pack("<I", 0))])
        yield case((), [(ic + 420, pack("<I", eb1)), (w27.RET_MAP["chm_is_at_home_channel"], pack("<I", 0))])
        yield case((), [(ic + 420, pack("<I", eb1)), (eb1 + 40, pack("<I", eb2)), (eb2 + 40, pack("<I", 0)), (w27.RET_MAP["chm_is_at_home_channel"], pack("<I", 1))])
        return
    if name == "ieee80211_vnd_lora_ie_size":
        ie1, ie2 = arena + 0x1000, arena + 0x1100
        yield case((1,), [(w27.RET_MAP["chm_get_current_band"], pack("<I", 2))])
        for p1, p2 in ((0, 0), (ie1, 0), (0, ie2), (ie1, ie2)):
            for t in (0, 1, 2, 3, 4, 5):
                yield case((t,), [
                    (w27.RET_MAP["chm_get_current_band"], pack("<I", 1)),
                    (ic + 680, pack("<II", p1, p2)),
                    (ie1, pack("<H", 18)), (ie2, pack("<H", 24)),
                ])
        return
    if name == "ieee80211_add_bss_max_idle":
        dst, ni, vap, vap2, nvs_buf = arena + 0x1000, arena + 0x1200, arena + 0x1800, arena + 0x1c00, arena + 0x2000
        for same_vap, nvs1012, ni651 in ((1, 0, 0), (1, 1, 0), (0, 0, 0), (0, 0, 1)):
            yield case((dst, ni), [
                (ic + 20, pack("<I", vap)), (ni, pack("<I", vap if same_vap else vap2)),
                (ni + 818, pack("<H", 0x1234)), (ni + 651, bytes([ni651])),
                (vap + 553, b"\x01"), (vap2 + 554, pack("<H", 0x5678)),
                (arena + 0x800, pack("<I", nvs_buf)), (nvs_buf + 1012, bytes([nvs1012])),
                (nvs + 1012, bytes([nvs1012])),
            ])
        return
    if name == "ieee80211_add_dh_param":
        dst, wpa, dh = arena + 0x1000, arena + 0x1200, arena + 0x1400
        for ret in (0, dh):
            yield case((dst,), [
                (ic + 436, pack("<I", wpa)),
                (wpa + 92, pack("<I", w27.CALLBACK_ADDRS["wpa_cb_0"])),
                (w27.RET_MAP["wpa_cb_0"], pack("<I", ret)),
                (arena + 0x361c, b"\x08"),
                (dh, b"\xaa\xbb\xcc\xdd\xee\xff\x11\x22"),
            ])
        return
    if name == "ieee80211_get_robustmgtframe":
        frm_p, ni, nvs_buf = arena + 0x1000, arena + 0x1200, arena + 0x1800
        for pmf, bcast in ((0, 0), (0, 1), (1, 0), (1, 1)):
            yield case((frm_p, 24, 16, ni), [
                (ni + 4, bytes([bcast])), (ni + 763, bytes([pmf])), (ni + 942, b"\x04"),
                (arena + 0x800, pack("<I", nvs_buf)), (nvs_buf + 1023, b"\x02"),
                (w27.RET_MAP["ieee80211_getmgtframe"], pack("<I", arena + 0x2000)),
            ])
        return
    if name in ("ieee80211_deauth_construct", "ieee80211_disassoc_construct"):
        ni, eb, txdesc = arena + 0x1000, arena + 0x1400, arena + 0x1600
        yield case((ni, 7), [(w27.RET_MAP["ieee80211_get_robustmgtframe"], pack("<I", 0))])
        for pmf in (0, 1):
            yield case((ni, 7), [
                (ni + 763, bytes([pmf])),
                (w27.RET_MAP["ieee80211_get_robustmgtframe"], pack("<I", eb)),
                (eb + 44, pack("<I", txdesc)), (txdesc, pack("<I", 0)),
            ])
        return
    if name == "get_wifi_internal_state":
        vap = arena + 0x1000
        yield case((2,), [*osi_base])
        for ifx in (0, 1):
            off = 16 if ifx == 0 else 20
            yield case((ifx,), [*osi_base, (ic + off, pack("<I", 0))])
            for st in (0, 2, 5):
                yield case((ifx,), [*osi_base, (ic + off, pack("<I", vap)), (vap + 152, pack("<I", st))])
        return
    if name == "ieee80211_alloc_tx_buf":
        eb, desc = arena + 0x1000, arena + 0x1100
        # arity-crossarchive-01: a0 is the netstack buffer (ieee80211_output_do passes it;
        # ieee80211_alloc_action_vendor_spec passes NULL), forwarded to ic_ebuf_alloc and
        # stored in the new buffer's descriptor; never a small integer.
        pbuf = arena + 0x1600
        yield case((pbuf, 16, 0), [(w27.RET_MAP["config_is_cache_tx_buf_enabled"], pack("<I", 0)), (w27.RET_MAP["ic_ebuf_alloc"], pack("<I", eb))])
        yield case((0, 16, 0), [(w27.RET_MAP["config_is_cache_tx_buf_enabled"], pack("<I", 0)), (w27.RET_MAP["ic_ebuf_alloc"], pack("<I", eb))])
        for ref in (0, arena + 0x1400):
            for alloc_ret in (0, eb):
                for ref_cb in (0, w27.CALLBACK_ADDRS["netstack_ref_cb"]):
                    yield case((pbuf, 16, ref), [
                        (w27.RET_MAP["config_is_cache_tx_buf_enabled"], pack("<I", 1)),
                        (w27.RET_MAP["ic_ebuf_alloc"], pack("<I", alloc_ret)),
                        (eb + 4, pack("<I", desc)),
                        (arena + 0x3610, pack("<I", ref_cb)),
                    ])
        return
    if name == "ieee80211_copy_eb_header":
        eb0, eb1, d0, d1, t0, t1 = arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1300, arena + 0x1400, arena + 0x1500
        for flag in (0, 0x4000):
            yield case((eb0, eb1), [
                (eb0 + 4, pack("<I", d0)), (eb0 + 44, pack("<I", t0)), (eb0 + 28, pack("<I", 0x12340000)),
                (eb1 + 4, pack("<I", d1)), (eb1 + 44, pack("<I", t1)), (eb1 + 20, pack("<HH", 24, 100)), (eb1 + 30, pack("<H", 1)), (eb1 + 36, pack("<I", 0x55667788)),
                (d1, pack("<I", 0x11223344)),
                (t1, pack("<I", flag)), (t1 + 16, pack("<I", 0x00080000)),
            ])
        # pp-round3: the destination descriptor and flags word are written (and so compared):
        # dst control with and without the interface bit, src control with it set or clear;
        # src flags with bit 16 (byte +30 bit 0) set or clear beside odd/even neighbour bytes;
        # dst flags with every low bit set.
        for flag, dctl, sctl, sflags, dflags in (
            (0, 0x00000000, 0x00080000, 0x0001a4a4, 0x1235ffff),
            (0, 0xffffffff, 0x00000000, 0x0000a5a5, 0xffffffff),
            (0, 0x00f00001, 0xfff7ffff, 0x0101a4a5, 0x00010001),
            (0x4000, 0x00000000, 0x00080000, 0x0001a4a4, 0x1235ffff),
        ):
            yield case((eb0, eb1), [
                (eb0 + 4, pack("<I", d0)), (eb0 + 44, pack("<I", t0)), (eb0 + 20, pack("<HHII", 7, 9, 0x77665544, dflags)),
                (eb1 + 4, pack("<I", d1)), (eb1 + 44, pack("<I", t1)), (eb1 + 20, pack("<HHII", 24, 100, 0x3c3c3c3c, sflags)),
                (eb1 + 36, pack("<I", 0x55667788)),
                (d0, pack("<I", 0x99aabbcc)), (d1, pack("<I", 0x11223344)),
                (t0, bytes((i * 7 + 1) & 0xff for i in range(32))), (t0 + 16, pack("<I", dctl)),
                (t1, pack("<I", flag)), (t1 + 4, bytes((i * 11 + 3) & 0xff for i in range(12))),
                (t1 + 16, pack("<I", sctl)),
            ])
        return
    if name == "ieee80211_vnd_ie_set":
        dst, e1, e2, d1, d2 = arena + 0x1000, arena + 0x1200, arena + 0x1300, arena + 0x1400, arena + 0x1500
        yield case((0, 0), [])
        yield case((dst, 5), [(ic + 25 * 8, pack("<I", e1)), (ic + 5 * 8 + 164, pack("<I", 0)), (e1 + 4, pack("<IH", d1, 4)), (d1, b"\xaa\xbb\xcc\xdd")])
        yield case((dst, 6), [])
        for p1, dp1 in ((0, 0), (e1, 0), (e1, d1)):
            for p2, dp2 in ((0, 0), (e2, 0), (e2, d2)):
                yield case((dst, 1), [
                    (ic + 21 * 8, pack("<I", p1)), (ic + 1 * 8 + 164, pack("<I", p2)),
                    (e1 + 4, pack("<IH", dp1, 4)), (e2 + 4, pack("<IH", dp2, 6)),
                    (d1, b"\xaa\xbb\xcc\xdd"), (d2, b"\x11\x22\x33\x44\x55\x66"),
                ])
        return
    if name == "ieee80211_amsdu_encap_check":
        eb0, eb1, d0, d1, t0, t1, b0, b1, ni = (
            arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1300,
            arena + 0x1400, arena + 0x1500, arena + 0x1600, arena + 0x1700, arena + 0x1800,
        )
        for if0, if1, srch, same_mac, tid in (
            (0, 1, ni, 1, 3), (0, 0, 0, 1, 3), (0, 0, ni, 1, 3),
            (1, 1, ni, 0, 3), (1, 1, ni, 1, 3), (1, 1, ni, 1, 5),
        ):
            yield case((eb0, eb1), [
                (eb0 + 4, pack("<I", d0)), (eb0 + 44, pack("<I", t0)), (d0 + 4, pack("<I", b0)),
                (eb1 + 4, pack("<I", d1)), (eb1 + 44, pack("<I", t1)), (d1 + 4, pack("<I", b1)),
                (t0 + 4, pack("<I", 3)), (t0 + 16, pack("<I", if0 << 19)),
                (t1 + 16, pack("<I", if1 << 19)),
                (b0, b"\x11\x22\x33\x44\x55\x66"),
                (b1, b"\x11\x22\x33\x44\x55\x66" if same_mac else b"\x11\x22\x33\x44\x55\x77"),
                (w27.RET_MAP["ieee80211_search_node"], pack("<I", srch)),
                (w27.RET_MAP["ieee80211_classify"], pack("<I", tid)),
            ])
        return
    if name == "ieee80211_add_wme_param":
        yield case((arena + 0x1000,), [])
        return
    if name == "esp_wifi_mesh_tx":
        # 83, 0x3001, 0x3003, 0x3012 and 0x3017 are outside ieee80211_output_do's return set and are
        # labelled beyond domain (domain_overrides.json); 258 and 0x300f, which it does return, are
        # appended (audit A-1222-full).
        for rc in (0, 83, 257, 0x3001, 0x3002, 0x3003, 0x3004, 0x3006, 0x3007, 0x3012, 0x3015, 0x3016, 0x3017,
                   258, 0x300f):
            yield case((0, arena + 0x1000, 64), [
                (w27.RET_MAP["ieee80211_output_do"], pack("<I", rc)),
                (w27.RET_MAP["get_wifi_internal_state"], pack("<I", 92)),
            ])
        return
    if name == "ieee80211_getcapinfo":
        ni, vap, vap2 = arena + 0x1000, arena + 0x1400, arena + 0x1800
        for mode, priv, same_ap, cap, nvs866 in (
            (0, 0, 0, 0, 0), (0, 1, 1, 0x500, 1), (1, 0, 0, 0x400, 0), (1, 16, 0, 0x100, 1), (2, 0, 0, 0, 0),
            # Single-bit inputs with a zero base capability (mode 2), so a mask or OR constant
            # off by one shows in the result: priv bit 0 without bit 4, same AP alone, node cap
            # bit 0 alone, cap 0x100/0x400 alone, nvs866 alone.
            (1, 1, 0, 0, 0), (0, 0, 1, 0, 0), (2, 0, 1, 0, 0), (2, 0, 0, 0x0001, 0),
            (2, 0, 0, 0x0100, 0), (2, 0, 0, 0x0400, 0), (2, 0, 0, 0, 1), (2, 0, 0, 0xfaff, 0),
        ):
            yield case((ni,), [
                (ni, pack("<I", vap)), (ni + 42, pack("<H", cap)),
                (vap + 312, pack("<I", mode)), (vap + 164, pack("<I", priv)),
                (ic + 20, pack("<I", vap if same_ap else vap2)),
                (ic + 510, bytes([priv & 1])),
                (nvs + 866, bytes([nvs866])),
            ])
        return
    if name == "ieee80211_empty_txq":
        eb1, eb2, t1, t2 = arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1300
        yield case((0,), [*osi_base, (arena + 0x3614, pack("<II", 0, arena + 0x3614))])
        yield case((1,), [
            *osi_base,
            (arena + 0x3614, pack("<II", eb1, eb2 + 40)),
            (eb1 + 40, pack("<I", eb2)), (eb1 + 44, pack("<I", t1)), (t1 + 16, pack("<I", 0)),
            (eb2 + 40, pack("<I", 0)), (eb2 + 44, pack("<I", t2)), (t2 + 16, pack("<I", 1 << 19)),
        ])
        return
    if name == "ieee80211_vnd_lora_ie_set":
        dst, ie1, ie2 = arena + 0x1000, arena + 0x1200, arena + 0x1300
        yield case((0, 0), [(ic + 680, pack("<II", ie1, ie2))])
        yield case((dst, 0), [(ic + 680, pack("<II", 0, 0))])
        yield case((dst, 5), [(ic + 680, pack("<II", ie1, ie2))])
        yield case((dst, 1), [(ic + 680, pack("<II", ie1, ie2)), (w27.RET_MAP["chm_get_current_band"], pack("<I", 2))])
        for p1, p2 in ((ie1, 0), (0, ie2), (ie1, ie2)):
            for t in (0, 1, 2, 3, 4):
                yield case((dst, t), [
                    (ic + 680, pack("<II", p1, p2)),
                    (ie1, pack("<H", 4) + b"\xaa\xbb\xcc\xdd"),
                    (ie2, pack("<H", 4) + b"\x11\x22\x33\x44"),
                    (w27.RET_MAP["chm_get_current_band"], pack("<I", 1)),
                ])
        return
    if name == "ieee80211_pm_tx_null_process":
        vap, bss, eb, txdesc = arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1900
        for ka, has_vap, has_bss, b820, v164, b36, ka_eb, null_eb, tx_rc in (
            (0, 1, 1, 1, 16, 0, eb, 0, 0),
            (0, 1, 1, 1, 16, 0, eb, eb, 0),
            (0, 1, 1, 1, 16, 0, eb, eb, 1),
            (1, 0, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 0, 0, 0, 0, 0, 0, 0),
            (1, 1, 1, 0, 16, 0, 0, 0, 0),
            (1, 1, 1, 1, 0, 0, 0, 0, 0),
            (1, 1, 1, 1, 16, 1, 0, 0, 0),
            (1, 1, 1, 1, 16, 0, 0, eb, 0),
            (1, 1, 1, 1, 16, 0, eb, 0, 0),
        ):
            yield case((1, 2, 3), [
                (w27.RET_MAP["pm_is_sending_keep_alive"], pack("<I", ka)),
                (ic + 16, pack("<I", vap if has_vap else 0)),
                (vap + 228, pack("<I", bss if has_bss else 0)),
                (vap + 164, pack("<I", v164)),
                (bss + 820, bytes([b820])), (bss + 36, bytes([b36])),
                (w27.RET_MAP["ieee80211_encap_keep_alive_data"], pack("<I", ka_eb)),
                (w27.RET_MAP["ieee80211_encap_null_data"], pack("<I", null_eb)),
                (eb + 44, pack("<I", txdesc)), (txdesc, pack("<I", 0)),
                (w27.RET_MAP["ppTxPkt"], pack("<I", tx_rc)),
            ])
        return
    if name == "ieee80211_setup_robust_mgmtframe":
        ni, eb, desc, txdesc, buf, key, cip = (
            arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1300,
            arena + 0x1400, arena + 0x1600, arena + 0x1700,
        )
        for kret in (0, key):
            yield case((ni, eb), [
                (eb + 4, pack("<I", desc)), (eb + 20, pack("<HH", 24, 16)), (eb + 44, pack("<I", txdesc)),
                (desc + 4, pack("<I", buf)), (buf, b"\xc0\x40" + bytes(48)),
                (txdesc, pack("<I", 1)), (txdesc + 16, pack("<I", 0x00080000)),
                (key, pack("<H", 3)), (key + 160, pack("<I", cip)), (cip, pack("<I", 4)),
                (w27.RET_MAP["ieee80211_crypto_encap"], pack("<I", kret)),
            ])
        return
    if name == "ieee80211_set_tx_desc":
        ni, vap, vap2, eb, txdesc = arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1c00, arena + 0x1d00
        for same_sta, tid, v340 in ((1, 0, 4), (1, 1, 2), (1, 3, 4), (1, 4, 4), (1, 7, 4), (0, 2, 0)):
            yield case((ni, eb, tid, 0x10, 0), [
                (ic + 16, pack("<I", vap)), (ni, pack("<I", vap if same_sta else vap2)),
                (ni + 38, b"\x05"), (ni + 696, b"\x03"),
                (vap + 340, bytes([v340])),
                (eb + 44, pack("<I", txdesc)),
                (arena + 0x890, pack("<I", 0x12345678)),
                (w27.RET_MAP["ic_get_trc"], pack("<I", arena + 0x2000)),
            ])
        # pp-round3: types 5, 6 and 7 (the `type < 6` queue edge), and an explicit TX
        # descriptor whose control word has bit 0 clear or set, with STA phymode 4 and 3.
        for same_sta, tid, v340, ctl in ((1, 5, 4, 0), (1, 6, 4, 0), (1, 7, 2, 0), (0, 5, 0, 0),
                                         (0, 6, 0, 0), (1, 5, 4, 0xfffeffff), (1, 6, 3, 0xffffffff),
                                         (1, 2, 4, 0x00000002)):
            yield case((ni, eb, tid, 0x10, 0), [
                (ic + 16, pack("<I", vap)), (ni, pack("<I", vap if same_sta else vap2)),
                (ni + 38, b"\x05"), (ni + 696, b"\x03"),
                (vap + 340, bytes([v340])),
                (eb + 44, pack("<I", txdesc)),
                (txdesc, pack("<IIII", 0x5a5a0000, 0, 0x01020304, 0)),
                (txdesc + 16, pack("<IIII", ctl, 0, 0, 0)),
                (arena + 0x890, pack("<I", 0x12345678)),
                (w27.RET_MAP["ic_get_trc"], pack("<I", arena + 0x2000)),
            ])
        return
    if name == "ieee80211_search_node":
        vap, ni, errp, hdr = arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1900
        yield case((0, hdr, errp), [(ic + 580, b"\x01")])
        yield case((2, hdr, errp), [(ic + 580, b"\x00")])
        yield case((0, hdr, errp), [(ic + 580, b"\x00"), (ic + 16, pack("<I", 0))])
        yield case((1, hdr, errp), [(ic + 580, b"\x00"), (ic + 20, pack("<I", 0))])
        yield case((0, hdr, errp), [(ic + 580, b"\x00"), (ic + 16, pack("<I", vap)), (vap + 152, pack("<I", 2))])
        yield case((0, hdr, errp), [(ic + 580, b"\x00"), (ic + 16, pack("<I", vap)), (vap + 152, pack("<I", 5)), (vap + 228, pack("<I", 0))])
        yield case((1, 0, errp), [(ic + 580, b"\x00"), (ic + 20, pack("<I", vap)), (vap + 152, pack("<I", 5))])
        for etype in (0x0800, 0x888e, 0x88b4):
            for allowed in (0, 1):
                yield case((0, hdr, errp), [
                    (ic + 580, b"\x00"), (ic + 16, pack("<I", vap)), (vap + 152, pack("<I", 5)), (vap + 228, pack("<I", ni)),
                    (ni + 38, pack("<H", 1)), (hdr + 12, pack(">H", etype)),
                    (w27.RET_MAP["ieee80211_is_tx_allowed"], pack("<I", allowed)),
                ])
        yield case((0, 0, errp), [(ic + 580, b"\x00"), (ic + 16, pack("<I", vap)), (vap + 152, pack("<I", 5)), (vap + 228, pack("<I", ni)), (ni + 38, pack("<H", 0)), (ni + 12, pack("<I", 0x20000))])
        yield case((0, 0, errp), [(ic + 580, b"\x00"), (ic + 16, pack("<I", vap)), (vap + 152, pack("<I", 5)), (vap + 228, pack("<I", ni)), (ni + 38, pack("<H", 0)), (ni + 12, pack("<I", 0)), (w27.RET_MAP["ieee80211_is_tx_allowed"], pack("<I", 1))])
        yield case((1, hdr, errp), [(ic + 580, b"\x00"), (ic + 20, pack("<I", vap)), (vap + 152, pack("<I", 5)), (w27.RET_MAP["cnx_node_search"], pack("<I", ni)), (ni + 38, pack("<H", 1)), (w27.RET_MAP["ieee80211_is_tx_allowed"], pack("<I", 1))])
        return
    if name == "ieee80211_amsdu_send_check":
        eb, desc, txdesc, buf, ni, vap, ba = (
            arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1300,
            arena + 0x1400, arena + 0x1800, arena + 0x1c00,
        )
        for f0, ln, etype, srch, nf, vmode, b0, tid4, ba_p, ba44 in (
            (0x4000, 100, 0x0800, ni, 0x80002, 0, 0, 0, ba, 0x80),
            (0, 1543, 0x0800, ni, 0x80002, 0, 0, 0, ba, 0x80),
            (0, 1600, 0x0800, ni, 0x80002, 0, 0, 0, ba, 0x80),
            (0, 100, 0x888e, ni, 0x80002, 0, 0, 0, ba, 0x80),
            (0, 100, 0x0800, 0, 0x80002, 0, 0, 0, ba, 0x80),
            (0, 100, 0x0800, ni, 0, 0, 0, 0, ba, 0x80),
            (0, 100, 0x0800, ni, 0x80002, 1, 1, 0, ba, 0x80),
            (0, 100, 0x0800, ni, 0x80002, 1, 0, 15, ba, 0x80),
            (0, 100, 0x0800, ni, 0x80802, 0, 0, 2, 0, 0),
            (0, 100, 0x0800, ni, 0x80802, 0, 0, 2, ba, 0),
            (0, 100, 0x0800, ni, 0x80802, 0, 0, 2, ba, 0x80),
        ):
            yield case((eb,), [
                (eb + 4, pack("<I", desc)), (eb + 22, pack("<H", ln)), (eb + 44, pack("<I", txdesc)),
                (desc + 4, pack("<I", buf)), (buf, bytes([b0]) + bytes(11) + pack(">H", etype)),
                (txdesc, pack("<I", f0)), (txdesc + 4, pack("<I", tid4)),
                (ni, pack("<I", vap)), (ni + 12, pack("<I", nf)), (ni + (144 + 2) * 4 + 4, pack("<I", ba_p)),
                (vap + 312, pack("<I", vmode)), (ba + 44, pack("<H", ba44)),
                (w27.RET_MAP["ieee80211_search_node"], pack("<I", srch)),
                (w27.RET_MAP["ieee80211_classify"], pack("<I", 2)),
            ])
        # pp-round3: len + 8 exactly at the 1550 limit; the SoftAP interface bit in word 4
        # (search_node's first argument) with word 5 different; a classifier result with high
        # bits and odd low nibble written into a dirty meta[1]; no A-MPDU flag but a NULL tap
        # slot for the TID (the flag test must not be skipped).
        for f0, ln, w4, w5, nf, tid4, cls, ba_p, ba44 in (
            (0, 1542, 0, 0, 0x80002, 0, 0, ba, 0x80),
            (0, 1543, 0, 0, 0x80002, 0, 0, ba, 0x80),
            (0, 100, 1 << 19, 0, 0x80002, 0, 0, ba, 0x80),
            (0, 100, 0, 1 << 19, 0x80002, 0, 0, ba, 0x80),
            (0, 100, 0xfff7ffff, 0xffffffff, 0x80002, 0, 0, ba, 0x80),
            (0, 100, 0, 0, 0x80002, 0xabcdef0f, 0x13, ba, 0x80),
            (0, 100, 0, 0, 0x80002, 0x5432100f, 0x01, ba, 0x80),
            (0, 100, 0, 0, 0x80802, 0xabcdef0f, 0x02, ba, 0x80),
            (0, 100, 0, 0, 0x80002, 3, 0, 0, 0x80),
            (0, 100, 0, 0, 0x80803, 3, 0, 0, 0x80),
        ):
            writes = [
                (eb + 4, pack("<I", desc)), (eb + 22, pack("<H", ln)), (eb + 44, pack("<I", txdesc)),
                (desc + 4, pack("<I", buf)), (buf, bytes(12) + pack(">H", 0x0800)),
                (txdesc, pack("<II", f0, tid4)), (txdesc + 16, pack("<II", w4, w5)),
                (ni, pack("<I", vap)), (ni + 12, pack("<I", nf)),
                (ni + 144 * 4 + 4, pack("<I", 0) * 16),
                (ni + (144 + 2) * 4 + 4, pack("<I", ba_p)),
                (vap + 312, pack("<I", 0)), (ba + 44, pack("<H", ba44)),
                (w27.RET_MAP["ieee80211_search_node"], pack("<I", ni)),
                (w27.RET_MAP["ieee80211_classify"], pack("<I", cls)),
            ]
            if tid4 & 15 != 15:
                writes.append((ni + (144 + (tid4 & 15)) * 4 + 4, pack("<I", ba_p)))
            yield case((eb,), writes)
        return
    if name == "ieee80211_add_extcap":
        dst, ni, vap, vap2 = arena + 0x1000, arena + 0x1200, arena + 0x1600, arena + 0x1a00
        for is_ap, is_sta, ftm_r, ftm_i, ic572, ic666, nvs867 in (
            (0, 0, 0, 0, 0, 0, 0),
            (1, 0, 0, 0, 0, 0, 0),
            (1, 0, 1, 0, 0, 2, 0),
            (0, 1, 0, 0, 1, 0, 0),
            (0, 1, 0, 1, 0, 0, 1),
            # Round 3: each emitting condition on its own (FTM responder, FTM initiator,
            # AP at HT40, BTM), so every `emit = 1` decides the result.
            (1, 0, 1, 0, 0, 0, 0),
            (0, 1, 0, 1, 0, 0, 0),
            (1, 0, 0, 0, 0, 2, 0),
            (0, 0, 0, 0, 0, 0, 1),
        ):
            yield case((dst, ni), [
                (ni, pack("<I", vap)),
                (ic + 16, pack("<I", vap if is_sta else vap2)),
                (ic + 20, pack("<I", vap if is_ap else vap2)),
                (ic + 572, pack("<I", ic572)), (ic + 666, bytes([ic666])),
                (nvs + 867, bytes([nvs867])),
                (w27.RET_MAP["ftm_is_responder_supported"], pack("<I", ftm_r)),
                (w27.RET_MAP["ftm_is_initiator_supported"], pack("<I", ftm_i)),
            ])
        return
    if name == "ieee80211_amsdu_adjust_head":
        dst, eb, desc, buf = arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1300
        for mesh, f28 in ((0, 0), (1, 0), (1, 0x10000)):
            yield case((dst, eb), [
                (ic + 116, pack("<I", mesh)),
                (eb + 4, pack("<I", desc)), (eb + 22, pack("<H", 100)), (eb + 28, pack("<I", f28)),
                (desc + 4, pack("<I", buf)), (buf, b"\x01\x02\x03\x04\x05\x06\x07\x08\x09\x0a\x0b\x0c\x08\x00"),
            ])
        # pp-round3: lengths whose subframe length has a nonzero high byte (the big-endian
        # store), with distinct frame bytes and a dirty head buffer.
        for ln, mesh, f28 in ((0x5e8, 0, 0), (0x106, 1, 0x10000), (0x2ff, 0, 0x10000), (0x1234, 1, 0x1ffff),
                              (0x8106, 1, 0xfffeffff)):
            yield case((dst, eb), [
                (ic + 116, pack("<I", mesh)), (dst, bytes(range(0x80, 0xa0))),
                (eb + 4, pack("<I", desc)), (eb + 22, pack("<H", ln)), (eb + 28, pack("<I", f28)),
                (desc + 4, pack("<I", buf)), (buf, bytes((0x31 + 7 * k) & 0xff for k in range(32))),
            ])
        return
    if name == "ieee80211_send_proberesp":
        ni, vap, mac, eb, desc = arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1900, arena + 0x1a00
        for alloc_ret, home in ((0, 1), (eb, 0), (eb, 1)):
            yield case((ni, mac, 1), [
                (ni, pack("<I", vap)), (ic + 16, pack("<I", vap)),
                (mac, b"\x11\x22\x33\x44\x55\x66"),
                (eb + 4, pack("<I", desc)), (eb + 20, pack("<HH", 24, 80)),
                (w27.RET_MAP["ieee80211_alloc_proberesp"], pack("<I", alloc_ret)),
                (w27.RET_MAP["chm_is_at_home_channel"], pack("<I", home)),
                (w27.RET_MAP["ic_tx_pkt"], pack("<I", 0)),
            ])
        return
    if name == "ieee80211_encap_keep_alive_data":
        vap, bss, eb, desc, txdesc, buf = arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1900, arena + 0x1a00, arena + 0x1c00
        yield case((0,), [(ic + 16, pack("<I", 0))])
        yield case((0,), [(ic + 16, pack("<I", vap)), (vap + 228, pack("<I", 0))])
        yield case((0,), [(ic + 16, pack("<I", vap)), (vap + 228, pack("<I", bss)), (w27.RET_MAP["ic_ebuf_alloc"], pack("<I", 0))])
        for pm, encap_ret in ((0, 0), (0, eb), (1, eb)):
            yield case((pm,), [
                (ic + 16, pack("<I", vap)), (vap + 228, pack("<I", bss)), (bss + 4, b"\x11\x22\x33\x44\x55\x66"),
                (w27.RET_MAP["ic_ebuf_alloc"], pack("<I", eb)),
                (eb + 4, pack("<I", desc)), (eb + 22, pack("<H", 100)), (eb + 44, pack("<I", txdesc)),
                (desc, pack("<II", 0x12340050, buf)), (buf, b"\x08\x00" + bytes(64)),
                (w27.RET_MAP["ieee80211_encap_esfbuf"], pack("<I", encap_ret)),
            ])
        # pp-round4: a dirty 50-byte buffer, so every Ethernet-header byte the body
        # writes (and the bytes just past each field) shows: EtherType low byte at
        # eth+13, the source address's last byte at eth+11, eth+14 past the header.
        for pm, encap_ret, fill in ((0, eb, 0xa5), (1, eb, 0x5a), (0, 0, 0xc3)):
            yield case((pm,), [
                (ic + 16, pack("<I", vap)), (vap + 228, pack("<I", bss)), (bss + 4, b"\x11\x22\x33\x44\x55\x66\x77"),
                (w27.RET_MAP["ic_ebuf_alloc"], pack("<I", eb)),
                (eb + 4, pack("<I", desc)), (eb + 22, pack("<H", 100)), (eb + 44, pack("<I", txdesc)),
                (desc, pack("<II", 0x12340050, buf)), (buf, bytes((fill + 7 * i) & 0xff for i in range(66))),
                (w27.RET_MAP["ieee80211_encap_esfbuf"], pack("<I", encap_ret)),
            ])
        return
    if name == "esp_wifi_80211_tx":
        eb, txdesc, ch_p = arena + 0x1000, arena + 0x1100, arena + 0x1200
        yield case((0, arena + 0x1400, 64, 1), [*osi_base, (w27.RET_MAP["ieee80211_raw_frame_sanity_check"], pack("<I", 0x102))])
        yield case((0, arena + 0x1400, 64, 1), [*osi_base, (w27.RET_MAP["ieee80211_raw_frame_sanity_check"], pack("<I", 0)), (w27.RET_MAP["ic_ebuf_alloc"], pack("<I", 0))])
        for ifx, en_seq in ((0, 0), (0, 1), (1, 1)):
            yield case((ifx, arena + 0x1400, 64, en_seq), [
                *osi_base, (ic + 666, b"\x02"), (ic + 670, b"\x02"),
                (w27.RET_MAP["ieee80211_raw_frame_sanity_check"], pack("<I", 0)),
                (w27.RET_MAP["ic_ebuf_alloc"], pack("<I", eb)),
                (eb + 44, pack("<I", txdesc)),
                (w27.RET_MAP["chm_get_current_channel"], pack("<I", ch_p)), (ch_p, b"\x06"),
                (w27.RET_MAP["ic_get_default_sched"], pack("<I", 0x1234)),
                (w27.RET_MAP["ic_get_80211_tx_rate"], pack("<I", 0x0b)),
                (w27.RET_MAP["ieee80211_post_hmac_tx"], pack("<I", 0)),
            ])
        return
    if name == "ieee80211_send_mgmt":
        ni, vap, eb = arena + 0x1000, arena + 0x1400, arena + 0x1800
        for mtype, arg, ic632, ret_eb in (
            (0, 0, 0, eb), (0, 0, 1, eb), (16, 0, 0, eb), (16, 1, 0, eb), (32, 0, 0, eb),
            (48, 0, 0, eb), (64, 0, 0, eb), (160, 7, 0, eb), (176, 1, 0, eb), (192, 7, 0, eb),
            (192, 7, 0, 0), (208, 0, 0, eb),
        ):
            yield case((ni, mtype, arg), [
                (ni, pack("<I", vap)), (ni + 12, pack("<I", 0x02000001)), (ic + 632, bytes([ic632])),
                (w27.RET_MAP["ieee80211_assoc_req_construct"], pack("<I", ret_eb)),
                (w27.RET_MAP["ieee80211_assoc_resp_construct"], pack("<I", ret_eb)),
                (w27.RET_MAP["ieee80211_auth_construct"], pack("<I", ret_eb)),
                (w27.RET_MAP["ieee80211_deauth_construct"], pack("<I", ret_eb)),
                (w27.RET_MAP["ieee80211_disassoc_construct"], pack("<I", ret_eb)),
                (w27.RET_MAP["ieee80211_mgmt_output"], pack("<I", 0)),
            ])
        return
    if name == "ieee80211_encap_null_data":
        vap, vap2, bss, eb, desc, txdesc, buf, mac = (
            arena + 0x1000, arena + 0x1200, arena + 0x1400, arena + 0x1800,
            arena + 0x1900, arena + 0x1a00, arena + 0x1c00, arena + 0x1e00,
        )
        yield case((0, 0, 0), [(ic + 16, pack("<I", 0)), (ic + 116, pack("<I", 0))])
        yield case((0, 0, 0), [(ic + 16, pack("<I", 0)), (ic + 116, pack("<I", 1))])
        yield case((0, 0, 0), [(ic + 16, pack("<I", vap)), (vap + 228, pack("<I", 0)), (ic + 116, pack("<I", 0))])
        yield case((0, 0, 0), [(ic + 16, pack("<I", vap)), (vap + 228, pack("<I", bss)), (bss, pack("<I", vap2))])
        yield case((0, 0, 0), [(ic + 16, pack("<I", vap)), (vap + 228, pack("<I", bss)), (bss, pack("<I", vap)), (w27.RET_MAP["ieee80211_getmgtframe"], pack("<I", 0))])
        for pm in (0, 1):
            yield case((pm, 0, 0), [
                (ic + 16, pack("<I", vap)), (vap + 228, pack("<I", bss)), (bss, pack("<I", vap)), (bss + 4, b"\x11\x22\x33\x44\x55\x66"),
                (w27.RET_MAP["ieee80211_getmgtframe"], pack("<I", eb)),
                (eb + 4, pack("<I", desc)), (eb + 44, pack("<I", txdesc)), (desc + 4, pack("<I", buf)),
                (w27.RET_MAP["ic_get_addr"], pack("<I", mac)), (mac, b"\xaa\xbb\xcc\xdd\xee\xff"),
            ])
        return
    if name == "ieee80211_send_deauth_no_bss":
        ni, vap, mac, eb, desc, txdesc = arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1900, arena + 0x1a00, arena + 0x1b00
        yield case((ni, mac, 7), [(w27.RET_MAP["hostap_query_mac_in_list"], pack("<I", 1))])
        for alloc_ret, home in ((0, 1), (eb, 0), (eb, 1)):
            yield case((ni, mac, 7), [
                (w27.RET_MAP["hostap_query_mac_in_list"], pack("<I", 0)),
                (ni, pack("<I", vap)), (ic + 16, pack("<I", vap)),
                (ic + 420, pack("<II", 0, ic + 420)),
                (mac, b"\x11\x22\x33\x44\x55\x66"),
                (eb + 4, pack("<I", desc)), (eb + 20, pack("<HH", 24, 2)), (eb + 44, pack("<I", txdesc)),
                (w27.RET_MAP["ieee80211_alloc_deauth"], pack("<I", alloc_ret)),
                (w27.RET_MAP["chm_is_at_home_channel"], pack("<I", home)),
                (w27.RET_MAP["ic_tx_pkt"], pack("<I", 0)),
            ])
        return
    if name == "ieee80211_send_nulldata":
        ni, vap, eb, desc, buf, mac = arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1900, arena + 0x1a00, arena + 0x1c00
        for alloc_ret, home in ((0, 1), (eb, 0), (eb, 1)):
            yield case((ni,), [
                (ni, pack("<I", vap)), (ic + 16, pack("<I", vap)), (ic + 420, pack("<II", 0, ic + 420)),
                (vap + 156, b"\x11\x22\x33\x44\x55\x66"), (mac, b"\xaa\xbb\xcc\xdd\xee\xff"),
                (eb + 4, pack("<I", desc)), (desc + 4, pack("<I", buf)),
                (w27.RET_MAP["ieee80211_getmgtframe"], pack("<I", alloc_ret)),
                (w27.RET_MAP["ic_get_addr"], pack("<I", mac)),
                (w27.RET_MAP["chm_is_at_home_channel"], pack("<I", home)),
                (w27.RET_MAP["ic_tx_pkt"], pack("<I", 0)),
            ])
        # Explicit descriptor words (bits the function ORs in, clears, or keeps) and
        # frame-control bytes written by the send_setup stub (opt-in NULLDATA_FC_TAG).
        for dword, fc, home in ((0, (0x48, 0x11), 1), (0xffffffff, (0x48, 0xff), 0),
                                (0x12345678, (0xff, 0x10), 1), (0x0a5a5a5a, (0x10, 0x01), 0)):
            yield case((ni,), [
                (ni, pack("<I", vap)), (ic + 16, pack("<I", vap)), (ic + 420, pack("<II", 0, ic + 420)),
                (vap + 156, b"\x11\x22\x33\x44\x55\x66"), (mac, b"\xaa\xbb\xcc\xdd\xee\xff"),
                (eb + 4, pack("<I", desc)), (desc, pack("<I", dword)), (desc + 4, pack("<I", buf)),
                (arena + w27.NULLDATA_FC_TAG, pack("<IBB", w27.NULLDATA_FC_MAGIC, *fc)),
                (w27.RET_MAP["ieee80211_getmgtframe"], pack("<I", eb)),
                (w27.RET_MAP["ic_get_addr"], pack("<I", mac)),
                (w27.RET_MAP["chm_is_at_home_channel"], pack("<I", home)),
                (w27.RET_MAP["ic_tx_pkt"], pack("<I", 0)),
            ])
        return
    if name == "ieee80211_send_setup":
        ni, vap, eb, desc, txdesc, buf, a4, a5, a6 = (
            arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1900, arena + 0x1a00,
            arena + 0x1b00, arena + 0x1c00, arena + 0x1c10, arena + 0x1c20,
        )
        for ftype, vmode, mcast in ((0x80, 0, 0), (0x08, 0, 0), (0x08, 1, 1), (0x08, 2, 0)):
            yield case((ni, eb, ftype, 2, a4, a5, a6), [
                (ni, pack("<I", vap)), (ni + 174 + 4, pack("<H", 10)),
                (vap + 312, pack("<I", vmode)),
                (eb + 4, pack("<I", desc)), (eb + 44, pack("<I", txdesc)), (desc + 4, pack("<I", buf)),
                (a4, b"\x11\x22\x33\x44\x55\x66"),
                (a5, (b"\x01" if mcast else b"\x02") + b"\xaa\xbb\xcc\xdd\xee"),
                (a6, b"\xfe\xdc\xba\x98\x76\x54"),
            ])
        return
    if name == "ieee80211_classify":
        ni, vap, vap2, eb, desc, txdesc, buf = (
            arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1c00,
            arena + 0x1d00, arena + 0x1e00, arena + 0x2000,
        )
        for amsdu, etype, n755, is_sta, proto, sp, dp, tos, mcast, qos, acm in (
            (0, 0x8e88, 0, 1, 0, 0, 0, 0, 0, 2, 0),
            (1, 0xb488, 0, 1, 0, 0, 0, 0, 0, 2, 0),
            (0, 0x0608, 0, 1, 0, 0, 0, 0, 0, 2, 0),
            (0, 0x0608, 0, 0, 0, 0, 0, 0, 0, 2, 0),
            (0, 0x0608, 1, 1, 0, 0, 0, 0, 0, 2, 0),
            (0, 0x0008, 0, 1, 17, 67, 68, 0, 0, 2, 0),
            (0, 0x0008, 0, 1, 17, 53, 1000, 0, 0, 2, 0),
            (0, 0x0008, 0, 1, 17, 1000, 53, 0, 0, 2, 0),
            (0, 0x0008, 0, 1, 17, 1000, 2000, 0x60, 0, 2, 0),
            (0, 0x0008, 1, 1, 17, 67, 68, 0x40, 0, 2, 0),
            (0, 0x0008, 0, 1, 6, 80, 80, 0x80, 0, 2, 1),
            (1, 0x0008, 0, 1, 6, 80, 80, 0xc0, 0, 2, 1),
            (0, 0xdd86, 0, 1, 0, 0, 0, 0, 0, 2, 0),
            (1, 0xdd86, 0, 1, 0, 0, 0, 0, 1, 2, 0),
            (0, 0xeeee, 0, 1, 0, 0, 0, 0, 0, 0, 0),
            (0, 0x1234, 0, 1, 0, 0, 0, 0, 0, 2, 1),
        ):
            hdr = bytearray(48)
            hdr[0] = 1 if mcast else 0
            off = 20 if amsdu else 12
            hdr[off] = etype & 0xff
            hdr[off + 1] = (etype >> 8) & 0xff
            hdr[off + 2 + 1] = tos
            hdr[23] = proto
            hdr[34:38] = pack(">HH", sp, dp)
            yield case((ni, eb), [
                (ni, pack("<I", vap)), (ni + 12, pack("<I", qos)), (ni + 755, bytes([n755])),
                (ni + 137 + 0 * 7, bytes([acm])), (ni + 137 + 1 * 7, bytes([acm])),
                (ni + 137 + 2 * 7, bytes([acm])), (ni + 137 + 3 * 7, b"\x00"),
                (ic + 16, pack("<I", vap if is_sta else vap2)),
                (eb + 4, pack("<I", desc)), (eb + 44, pack("<I", txdesc)),
                (desc + 4, pack("<I", buf)), (txdesc, pack("<I", 0x8000 if amsdu else 0)),
                (buf, bytes(hdr)),
            ])

        # tx-path-fix: every priority through every ACM pattern, IPv6 traffic classes, the
        # DHCP/DNS port boundaries and txdesc flag words other than 0 / 0x8000.
        def classify_case(etype, payload=b"", amsdu=0, flags=None, n755=0, is_sta=1, proto=0,
                          sp=0, dp=0, mcast=0, qos=2, acm=(0, 0, 0)):
            hdr = bytearray(48)
            hdr[0] = mcast
            off = 20 if amsdu else 12
            hdr[off] = etype & 0xff
            hdr[off + 1] = (etype >> 8) & 0xff
            hdr[off + 2:off + 2 + len(payload)] = payload
            if proto:
                hdr[23] = proto
            if sp or dp:
                hdr[34:38] = pack(">HH", sp, dp)
            return case((ni, eb), [
                (ni, pack("<I", vap)), (ni + 12, pack("<I", qos)), (ni + 755, bytes([n755])),
                (ni + 137 + 0 * 7, bytes([acm[0]])), (ni + 137 + 1 * 7, bytes([acm[1]])),
                (ni + 137 + 2 * 7, bytes([acm[2]])), (ni + 137 + 3 * 7, bytes([acm[3] if len(acm) > 3 else 0])),
                (ic + 16, pack("<I", vap if is_sta else vap2)),
                (eb + 4, pack("<I", desc)), (eb + 44, pack("<I", txdesc)),
                (desc + 4, pack("<I", buf)),
                (txdesc, pack("<I", (0x8000 if amsdu else 0) if flags is None else flags)),
                (buf, bytes(hdr)),
            ])
        for acm in ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (0, 1, 1), (1, 1, 1), (1, 0, 1)):
            for prio in range(8):
                yield classify_case(0x0008, bytes([0x45, prio << 5]), proto=6, sp=1000, dp=2000, acm=acm)
        for b0, b1 in ((0x60, 0), (0x62, 0), (0x64, 0), (0x66, 0), (0x68, 0), (0x6a, 0), (0x6c, 0),
                       (0x6e, 0), (0x61, 0xff), (0x6f, 0xff), (0x63, 0x80), (0x6d, 0x40)):
            yield classify_case(0xdd86, bytes([b0, b1, 0x12, 0x34]))
            yield classify_case(0xdd86, bytes([b0, b1, 0x12, 0x34]), amsdu=1, acm=(1, 0, 0))
        for sp, dp in ((66, 1000), (67, 1000), (68, 1000), (69, 1000), (52, 1000), (54, 1000),
                       (1000, 52), (1000, 54), (1000, 67), (1000, 68), (53, 53)):
            yield classify_case(0x0008, bytes([0x45, 0x60]), proto=17, sp=sp, dp=dp)
        for proto in (16, 18, 0x111):
            yield classify_case(0x0008, bytes([0x45, 0x60]), proto=proto & 0xff, sp=67, dp=68)
        yield classify_case(0x0008, bytes([0x45, 0x60]), amsdu=1, proto=17, sp=67, dp=68)
        yield classify_case(0x0008, bytes([0x45, 0x60]), n755=2, proto=17, sp=67, dp=68)
        for flags in (0x0001, 0x7fff, 0x8001, 0xffff7fff, 0x18000):
            yield classify_case(0x0008, bytes([0x45, 0xa0]), flags=flags)
        for etype in (0xeeee, 0xeeed, 0xeeef, 0xdd85, 0xdd87, 0x0007, 0x0009, 0x0608, 0x0607, 0x8e88, 0x8e89,
                      0xb488, 0xb487, 0x0108):
            yield classify_case(etype, bytes([0xff, 0xff, 0xff, 0xff]))
            yield classify_case(etype, bytes([0xff, 0xff, 0xff, 0xff]), acm=(1, 1, 0))
        for n755, is_sta in ((0, 0), (1, 1), (0, 1)):
            yield classify_case(0x0608, bytes([0x45, 0x00]), n755=n755, is_sta=is_sta, acm=(0, 0, 1))
        for qos in (0, 1, 3, 0xfffffffd):
            yield classify_case(0x0008, bytes([0x45, 0x20]), proto=6, sp=1000, dp=2000, qos=qos)
            yield classify_case(0xdd86, bytes([0x62, 0]), qos=qos, acm=(1, 1, 1))
        yield classify_case(0x0008, bytes([0x45, 0x20]), proto=6, mcast=1, acm=(1, 0, 0))
        yield classify_case(0x0008, bytes([0x45, 0x20]), proto=6, mcast=3)
        yield classify_case(0x0008, bytes([0x45, 0x20]), proto=6, mcast=2)
        # AC_VO's ACM bit set: retail stops at ac 3 (the "ac == 3" exit) instead of reading it.
        for prio in (0, 3, 4, 6):
            yield classify_case(0x0008, bytes([0x45, prio << 5]), proto=6, sp=1000, dp=2000, acm=(1, 1, 1, 1))
        return
    if name == "ieee80211_output_do":
        ni, vap, eb, txdesc, buf = arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1900, arena + 0x1a00
        yield case((0, 0, 64, 0, 0), [*osi_base])
        yield case((0, buf, 0, 0, 0), [*osi_base])
        yield case((0, buf, 1600, 0, 0), [*osi_base])
        yield case((0, buf, 64, 0, 0), [*osi_base, (w27.RET_MAP["ieee80211_search_node"], pack("<I", 0))])
        for ifx, n765, n12, is_mesh_tx, qlen, qmax, n264, wapi, cache, alloc_ret, mesh_en in (
            (1, 1, 0, 0, 0, 0, 0, 0, 0, eb, 0),
            (1, 0, 0, 0, 0, 0, 0, 0, 0, eb, 0),
            (1, 0, 16, 1, 10, 5, 1, 0, 0, eb, 0),
            (1, 0, 16, 0, 4, 5, 1, 0, 0, eb, 0),
            (1, 0, 16, 0, 10, 5, 0, 0, 0, eb, 0),
            (1, 0, 16, 0, 10, 5, 1, 0, 0, eb, 0),
            (0, 0, 0, 0, 0, 0, 0, 1, 0, eb, 1),
            (0, 0, 0, 1, 0, 0, 0, 1, 1, eb, 1),
            (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
        ):
            yield case((ifx, buf, 64, is_mesh_tx, 0), [
                *osi_base,
                (ic + 20, pack("<I", vap)), (ic + 116, pack("<I", mesh_en)),
                (vap + 288, pack("<II", qmax, qlen)),
                (ni + 12, pack("<I", n12)), (ni + 264, pack("<I", n264)), (ni + 765, bytes([n765])),
                (eb + 44, pack("<I", txdesc)),
                (w27.RET_MAP["ieee80211_search_node"], pack("<I", ni)),
                (w27.RET_MAP["is_wapi_alloc_tx_buf"], pack("<I", wapi)),
                (w27.RET_MAP["config_is_cache_tx_buf_enabled"], pack("<I", cache)),
                (w27.RET_MAP["ieee80211_wapi_alloc_tx_buf"], pack("<I", alloc_ret)),
                (w27.RET_MAP["ieee80211_alloc_tx_buf"], pack("<I", alloc_ret)),
            ])
        # pp-round3: length bound 1564/1565, power-save queue at exactly the limit, node flag
        # words with only bit 0 or no bits, and a zeroed eb flags word so the mesh bit's
        # complement (bit 0) shows.
        def mk_od(ifx=1, ln=64, tx_mode=0, n12=16, qlen=5, qmax=5, n264=1, mesh_en=0, eb28=0, n765=0):
            return case((ifx, buf, ln, tx_mode, 0), [
                *osi_base,
                (ic + 20, pack("<I", vap)), (ic + 116, pack("<I", mesh_en)),
                (vap + 288, pack("<II", qmax, qlen)),
                (ni + 12, pack("<I", n12)), (ni + 264, pack("<I", n264)), (ni + 765, bytes([n765])),
                (eb + 28, pack("<I", eb28)), (eb + 44, pack("<I", txdesc)), (txdesc + 16, pack("<I", 0)),
                (w27.RET_MAP["ieee80211_search_node"], pack("<I", ni)),
                (w27.RET_MAP["is_wapi_alloc_tx_buf"], pack("<I", 0)),
                (w27.RET_MAP["config_is_cache_tx_buf_enabled"], pack("<I", 0)),
                (w27.RET_MAP["ieee80211_wapi_alloc_tx_buf"], pack("<I", eb)),
                (w27.RET_MAP["ieee80211_alloc_tx_buf"], pack("<I", eb)),
            ])
        yield mk_od(ln=1564, n12=0)
        yield mk_od(ln=1565, n12=0)
        yield mk_od(ln=1563, n12=0)
        yield mk_od(n12=16, qlen=5, qmax=5)
        yield mk_od(n12=16, qlen=6, qmax=5)
        yield mk_od(n12=0, qlen=5, qmax=5)
        yield mk_od(n12=1, qlen=5, qmax=5)
        yield mk_od(n12=0xffffffef, qlen=7, qmax=5)
        yield mk_od(n12=16, qlen=5, qmax=5, n264=0)
        yield mk_od(n12=16, qlen=5, qmax=5, tx_mode=1, mesh_en=1)
        yield mk_od(ifx=0, n12=0, mesh_en=1, tx_mode=0)
        yield mk_od(ifx=0, n12=0, mesh_en=0, tx_mode=1)
        yield mk_od(ifx=0, n12=0, mesh_en=1, tx_mode=1, eb28=0xffffffff)
        yield mk_od(ifx=0, n12=0, mesh_en=1, tx_mode=2, eb28=0xffffffff)
        return
    if name == "ieee80211_output_raw_process":
        vap, bss, eb, desc, txdesc, buf = arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1900, arena + 0x1a00, arena + 0x1c00
        yield case((0, eb), [(ic + 16, pack("<I", 0))])
        for ifx, f0, v152, has_bss, mcast, sa_match, da_match, tx_rc in (
            (0, 0x40000, 5, 1, 0, 1, 1, 0),
            (0, 1, 5, 1, 0, 1, 1, 0),
            (0, 1, 5, 1, 0, 0, 1, 1),
            (0, 1, 5, 0, 1, 1, 0, 0),
            (0, 1, 2, 1, 0, 1, 1, 0),
            (1, 1, 5, 1, 0, 1, 1, 0),
            (1, 1, 5, 0, 0, 1, 1, 0),
        ):
            hdr = bytearray(36)
            off = 8 if (f0 & 0x40000) else 0
            hdr[off + 4:off + 10] = (b"\x01\x22\x33\x44\x55\x66" if mcast else (b"\x10\x22\x33\x44\x55\x66" if da_match else b"\x98\x22\x33\x44\x55\x66"))
            hdr[off + 10:off + 16] = (bytes([0xaa, 0xbb, 0xcc, 0xdd, 0xee, ifx]) if sa_match else b"\x00\x11\x22\x33\x44\x55")
            yield case((ifx, eb), [
                (ic + (16 if ifx == 0 else 20), pack("<I", vap)),
                (vap + 152, pack("<I", v152)), (vap + 228, pack("<I", bss if has_bss else 0)),
                (bss + 4, b"\x10\x22\x33\x44\x55\x66"), (bss + 206, pack("<H", 5)),
                (eb + 4, pack("<I", desc)), (eb + 20, pack("<HH", 24, 40)), (eb + 44, pack("<I", txdesc)),
                (desc + 4, pack("<I", buf)), (txdesc, pack("<I", f0)), (buf, bytes(hdr)),
                (arena + 0x890, pack("<I", 0x12345)),
                (arena + 0x361e, pack("<H", 1)),
                (w27.RET_MAP["cnx_node_search"], pack("<I", bss if has_bss else 0)),
                (w27.RET_MAP["ppTxPkt"], pack("<I", tx_rc)),
            ])
        return
    if name == "ieee80211_raw_frame_sanity_check":
        vap, bss, buf = arena + 0x1000, arena + 0x1400, arena + 0x1800
        yield case((0, 0, 64, 1), [*osi_base])
        yield case((0, buf, 20, 1), [*osi_base])
        yield case((0, buf, 1600, 1), [*osi_base])
        yield case((2, buf, 64, 1), [*osi_base])
        yield case((0, buf, 64, 1), [*osi_base, (ic + 16, pack("<I", 0))])
        yield case((1, buf, 64, 1), [*osi_base, (ic + 20, pack("<I", 0))])
        for ifx, b0, b1, en_seq, has_bss, sa_m, da_m in (
            (0, 0x80, 0x40, 1, 1, 1, 1),
            (0, 0x04, 0x00, 1, 1, 1, 1),
            (0, 0x00, 0x00, 1, 1, 1, 1),
            (0, 0x80, 0x00, 1, 0, 1, 1),
            (0, 0x40, 0x00, 1, 1, 1, 0),
            (0, 0xd0, 0x00, 1, 1, 0, 1),
            (0, 0xd0, 0x00, 0, 1, 1, 1),
            (0, 0xd0, 0x04, 1, 1, 1, 1),
            (0, 0xd0, 0x00, 1, 1, 1, 1),
            (0, 0x88, 0x00, 1, 1, 1, 1),
            (0, 0x08, 0x01, 1, 1, 1, 1),
            (0, 0x08, 0x02, 1, 1, 1, 1),
            (1, 0x08, 0x02, 1, 1, 1, 1),
            (1, 0x08, 0x01, 1, 1, 1, 1),
            (1, 0x08, 0x02, 1, 0, 1, 1),
        ):
            hdr = bytearray(32)
            hdr[0], hdr[1] = b0, b1
            hdr[4:10] = b"\x11\x22\x33\x44\x55\x66" if da_m else b"\x99\x22\x33\x44\x55\x66"
            hdr[10:16] = bytes([0xaa, 0xbb, 0xcc, 0xdd, 0xee, ifx]) if sa_m else b"\x00\x11\x22\x33\x44\x55"
            yield case((ifx, buf, 64, en_seq), [
                *osi_base, (ic + (16 if ifx == 0 else 20), pack("<I", vap)),
                (vap + 228, pack("<I", bss if has_bss else 0)),
                (bss + 4, b"\x11\x22\x33\x44\x55\x66"), (buf, bytes(hdr)),
                (w27.RET_MAP["cnx_node_search"], pack("<I", bss if has_bss else 0)),
            ])
        # Boundaries and masks: lengths 23/24/1500/1501 on a valid frame, fc0 low bits set
        # (type/subtype masks), last-byte-only address mismatches (6-byte compares), and DS bits.
        good_da, good_sa = b"\x11\x22\x33\x44\x55\x66", lambda i: bytes([0xaa, 0xbb, 0xcc, 0xdd, 0xee, i])
        for ifx, b0, b1, length, da, sa in (
            (0, 0xd0, 0x00, 23, good_da, None), (0, 0xd0, 0x00, 24, good_da, None),
            (0, 0xd0, 0x00, 1500, good_da, None), (0, 0xd0, 0x00, 1501, good_da, None),
            (0, 0x81, 0x00, 64, good_da, None), (0, 0x41, 0x00, 64, good_da, None),
            (0, 0x50, 0x00, 64, good_da, None), (0, 0x09, 0x02, 64, good_da, None),
            (0, 0x09, 0x01, 64, good_da, None), (0, 0x08, 0x03, 64, good_da, None),
            (1, 0x08, 0x03, 64, good_da, None), (1, 0x0a, 0x01, 64, good_da, None),
            (0, 0xd0, 0x08, 64, good_da, None), (0, 0xd0, 0x20, 64, good_da, None),
            (0, 0xd0, 0x00, 64, b"\x11\x22\x33\x44\x55\x67", None),
            (0, 0xd0, 0x08, 64, b"\x11\x22\x33\x44\x55\x67", None),
            (0, 0xd0, 0x04, 64, good_da, bytes([0xaa, 0xbb, 0xcc, 0xdd, 0xee, 1])),
            (1, 0x08, 0x06, 64, good_da, bytes([0xaa, 0xbb, 0xcc, 0xdd, 0xee, 0])),
        ):
            hdr = bytearray(32)
            hdr[0], hdr[1] = b0, b1
            hdr[4:10] = da
            hdr[10:16] = sa if sa is not None else good_sa(ifx)
            yield case((ifx, buf, length, 1), [
                *osi_base, (ic + (16 if ifx == 0 else 20), pack("<I", vap)),
                (vap + 228, pack("<I", bss)),
                (bss + 4, good_da), (buf, bytes(hdr)),
                (w27.RET_MAP["cnx_node_search"], pack("<I", bss)),
            ])
        return
    if name == "ieee80211_encap_amsdu":
        ebp, eb0, eb1, eb2, eb3, d0, d1, d2, t0, b0, b1, b2 = (
            arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1300, arena + 0x1400,
            arena + 0x1500, arena + 0x1600, arena + 0x1700, arena + 0x1800,
            arena + 0x2000, arena + 0x2400, arena + 0x2800,
        )
        yield case((ebp,), [*osi_base, (arena + 0x3740 + 76, pack("<I", 0))])
        import domain_label
        legacy = ("helper returns fixed per case, not the retail helpers' values on the case state "
                  "(synthetic callee outputs, coordinator ruling 2026-12-19); superseded by the "
                  "AMSDU_MODEL cases below (strength-out/AMSDU-CASES.md)")
        def _legacy(item):
            return (item[0], domain_label.label(item[1], legacy))
        def _legacy_reason(item, reason):
            return (item[0], domain_label.label(item[1], reason))
        yield _legacy(case((ebp,), [*osi_base, (arena + 0x3740 + 76, pack("<I", 1)), (ebp, pack("<I", eb0)), (w27.RET_MAP["ieee80211_amsdu_send_check"], pack("<I", 0))]))
        # Empty queue
        yield _legacy(case((ebp,), [
            *osi_base, (arena + 0x3740 + 76, pack("<I", 1)), (ebp, pack("<I", eb0)),
            (eb0 + 22, pack("<H", 60)), (eb0 + 44, pack("<I", t0)), (t0, pack("<I", 0)),
            (arena + 0x3614, pack("<II", 0, arena + 0x3614)),
            (w27.RET_MAP["ieee80211_amsdu_send_check"], pack("<I", 1)),
        ]))
        # Queue with 1 matching node, 2 matching nodes, 3 nodes (hits s4==3), non-matching head+2nd then 2 matching, length_check=0, encap_check=0
        for q_mode in (0, 1, 2, 3, 4, 5):
            eb4, d3, d4, b3 = arena + 0x1480, arena + 0x1780, arena + 0x17c0, arena + 0x2c00
            writes = [
                *osi_base, (arena + 0x3740 + 76, pack("<I", 1)), (ebp, pack("<I", eb0)),
                (eb0 + 4, pack("<I", d0)), (eb0 + 22, pack("<H", 60)), (eb0 + 44, pack("<I", t0)),
                (d0, pack("<II", 0x100000, b0 + 32)), (t0, pack("<I", 0)),
                (eb1 + 4, pack("<I", d1)), (eb1 + 22, pack("<H", 44 if q_mode == 5 else 50)), (d1 + 4, pack("<I", b1)),
                (eb2 + 4, pack("<I", d2)), (eb2 + 22, pack("<H", 44 if q_mode == 5 else 46)), (d2 + 4, pack("<I", b2)),
                (eb3 + 4, pack("<I", d3)), (eb3 + 22, pack("<H", 50)), (d3 + 4, pack("<I", b3)),
                (eb4 + 4, pack("<I", d4)), (eb4 + 22, pack("<H", 46)), (d4 + 4, pack("<I", b3 + 0x100)),
                (w27.RET_MAP["ieee80211_amsdu_send_check"], pack("<I", 1)),
                (w27.RET_MAP["ieee80211_amsdu_length_check"], pack("<I", 0 if q_mode == 2 else 1)),
                (w27.RET_MAP["ieee80211_amsdu_encap_check"], pack("<I", 0 if q_mode == 3 else 1)),
            ]
            if q_mode == 0:
                writes.extend([(arena + 0x3614, pack("<II", eb1, eb2 + 40)), (eb1 + 40, pack("<I", eb2)), (eb2 + 40, pack("<I", 0))])
            elif q_mode == 4:
                writes.extend([(arena + 0x3614, pack("<II", eb1, eb3 + 40)), (eb1 + 40, pack("<I", eb2)), (eb2 + 40, pack("<I", eb3)), (eb3 + 40, pack("<I", 0))])
            elif q_mode == 5:
                writes.extend([(arena + 0x3614, pack("<II", eb1, eb4 + 40)), (eb1 + 40, pack("<I", eb2)), (eb2 + 40, pack("<I", eb3)), (eb3 + 40, pack("<I", eb4)), (eb4 + 40, pack("<I", 0))])
            elif q_mode == 1:
                writes.extend([(arena + 0x3614, pack("<II", eb1, eb1 + 40)), (eb1 + 40, pack("<I", 0))])
            else:
                writes.extend([(arena + 0x3614, pack("<II", eb1, eb1 + 40)), (eb1 + 40, pack("<I", 0))])
                if q_mode == 3:
                    writes.append((eb1 + 22, pack("<H", 44)))
            yield _legacy(case((ebp,), writes))
        # pp-round4: a match behind a non-matching head (length 44 makes the encap_check stub
        # say no), once as the queue tail (the tail pointer moves to the head's link) and once
        # with a non-matching successor (the tail pointer stays), so `successor == 0` shows.
        for tail_match in (1, 0):
            writes = [
                *osi_base, (arena + 0x3740 + 76, pack("<I", 1)), (ebp, pack("<I", eb0)),
                (eb0 + 4, pack("<I", d0)), (eb0 + 22, pack("<H", 60)), (eb0 + 44, pack("<I", t0)),
                (d0, pack("<II", 0x100000, b0 + 32)), (t0, pack("<I", 0)),
                (eb1 + 4, pack("<I", d1)), (eb1 + 22, pack("<H", 44)), (d1 + 4, pack("<I", b1)),
                (eb2 + 4, pack("<I", d2)), (eb2 + 22, pack("<H", 46)), (d2 + 4, pack("<I", b2)),
                (eb3 + 4, pack("<I", d1)), (eb3 + 22, pack("<H", 44)),
                (w27.RET_MAP["ieee80211_amsdu_send_check"], pack("<I", 1)),
                (w27.RET_MAP["ieee80211_amsdu_length_check"], pack("<I", 1)),
                (w27.RET_MAP["ieee80211_amsdu_encap_check"], pack("<I", 1)),
                (eb1 + 40, pack("<I", eb2)),
            ]
            if tail_match:
                writes += [(arena + 0x3614, pack("<II", eb1, eb2 + 40)), (eb2 + 40, pack("<I", 0))]
            else:
                writes += [(arena + 0x3614, pack("<II", eb1, eb3 + 40)), (eb2 + 40, pack("<I", eb3)),
                           (eb3 + 40, pack("<I", 0))]
            yield _legacy(case((ebp,), writes))
        # AMSDU_MODEL cases (evidence/c3-snowball-08/libnet80211/strength-out/AMSDU-CASES.md): the
        # app's hand-written wifi_init_config_t sets amsdu_tx_enable = 1 (menuconfig +76, written
        # only by wifi_menuconfig_init +0x1a0), ampdu_tx_enable = 0 (so ieee80211_ht_node_init never
        # sets node flag 0x800; review 54), cache_tx_buf_num >= 4 and the cached-TX feature_caps bit,
        # so ieee80211_output_process queues data frames on s_tx_cacheq (arena + 0x3614). Every queued
        # eb is complete (lldesc, buffer, txdesc), and the three helpers return what the retail
        # helpers return on that state (wave27_callbacks.amsdu_helper_model). The target's tid is
        # preset to 0, the value a real send_check writes for these frames.
        da = bytes.fromhex("02a5a5000001")
        def model_case(target, queue, eapol=False):
            """target: (len, tid); queue: [(len, ifx)] in s_tx_cacheq order."""
            tx = [arena + 0x1840 + 0x40 * k for k in range(6)]
            ebs = [eb0, eb1, eb2, eb3, arena + 0x1480]
            descs = [d0, d1, d2, arena + 0x1780, arena + 0x17c0]
            bufs = [b0 + 32, b1, b2, arena + 0x2c00, arena + 0x2d00]
            w = [*osi_base, (arena + w27.AMSDU_MODEL_TAG, pack("<I", w27.AMSDU_MODEL_MAGIC)),
                 (arena + 0x3740 + 76, pack("<I", 1)), (ebp, pack("<I", eb0))]
            for k, (ln, ifx, tid) in enumerate([(target[0], 0, target[1])] + [(l, i, 0) for l, i in queue]):
                hdr = bytearray(14)
                hdr[0:6] = da
                if eapol and k == 0:
                    hdr[12:14] = b"\x88\x8e"
                w += [(ebs[k] + 4, pack("<I", descs[k])), (ebs[k] + 22, pack("<H", ln)),
                      (ebs[k] + 44, pack("<I", tx[k])), (descs[k], pack("<I", 0x100000 if k == 0 else 0)),
                      (descs[k] + 4, pack("<I", bufs[k])), (bufs[k], bytes(hdr)),
                      (tx[k], pack("<I", 0)), (tx[k] + 4, pack("<I", tid)), (tx[k] + 16, pack("<I", ifx << 19))]
            q = ebs[1:1 + len(queue)]
            for k, e in enumerate(q):
                w.append((e + 40, pack("<I", q[k + 1] if k + 1 < len(q) else 0)))
            w.append((arena + 0x3614, pack("<II", q[0], q[-1] + 40) if q else pack("<II", 0, arena + 0x3614)))
            return case((ebp,), w)
        yield model_case((60, 0), [(50, 0)], eapol=True)      # send_check 0: an EAPOL frame is never aggregated
        yield model_case((60, 0), [])                          # empty cache queue
        yield model_case((60, 0), [(50, 0)])                   # one match, queue tail
        yield model_case((60, 0), [(50, 0), (46, 0)])          # two matches
        yield model_case((60, 0), [(50, 0), (46, 0), (50, 0)]) # third frame stops at three subframes
        yield model_case((800, 0), [(800, 0)])                 # length check fails
        # Target tid 3 with ethertype 0: send_check would write tid 0, so this state is not producible
        # (review 54). Kept as a check of the C, labelled; +0x128's 0 arm is also reached in domain by
        # the SoftAP-head cases.
        yield _legacy_reason(model_case((60, 3), [(50, 0)]), "target tid 3 with ethertype 0: ieee80211_amsdu_send_check "
                             "writes tid 0 for such a frame, so the preset is not producible (review 54)")
        yield model_case((60, 0), [(50, 1), (46, 0), (50, 0)]) # SoftAP frame at the head, then two matches
        yield model_case((60, 0), [(50, 1), (46, 0)])          # match behind a non-match, as the tail
        yield model_case((60, 0), [(50, 1), (46, 0), (50, 1)]) # match with a non-matching successor
        yield model_case((60, 0), [(50, 1), (46, 1), (50, 0)]) # match two links behind the head
        yield model_case((60, 0), [(1500, 0), (50, 0)])        # length check fails, then the walk stops (review 54, mutant C3)
        return
    if name == "ieee80211_mgmt_output":
        ni, ni2, vap, vap2, eb, desc, txdesc, buf = (
            arena + 0x1000, arena + 0x1200, arena + 0x1400, arena + 0x1600,
            arena + 0x1800, arena + 0x1900, arena + 0x1a00, arena + 0x1c00,
        )
        osi_t = [*osi_base, (osi_tbl + 224, pack("<I", w27.CALLBACK_ADDRS["osi_timer_arm_cb"])), (osi_tbl + 228, pack("<I", w27.CALLBACK_ADDRS["osi_timer_disarm_cb"]))]
        for row in (
            (0, 192, 1, 1, 0, 1, 0, 1, 0, 0, 0, 0, 1),
            (0, 176, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0),
            (1, 160, 0, 0, 1, 1, 1, 1, 0, 1, 16, 1, 1),
            (1, 160, 0, 0, 1, 1, 1, 1, 0, 1, 16, 0, 1),
            (1, 160, 0, 0, 1, 1, 1, 1, 1, 0, 0, 1, 1),
            (1, 160, 0, 0, 1, 1, 0, 1, 0, 1, 16, 0, 1),
            (1, 160, 0, 0, 1, 0, 0, 1, 0, 1, 0, 1, 1),
            (1, 176, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1),
            (1, 176, 0, 0, 1, 0, 0, 0, 0, 1, 16, 0, 1),
            (2, 176, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1),
            # Extra fields (fc1, body length, timer-arm stores); the rows above use the defaults.
            # Odd hdr_len + len (the 12-bit length mask's low bit):
            (0, 192, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 21, ()),
            (1, 176, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x7ff, ()),
            # BIP path (AP, PMF peer, group addr1) with other fc1 bits set:
            (1, 160, 0, 0, 1, 1, 1, 1, 0, 1, 16, 1, 1, 0x18, 20, ()),
            (1, 192, 0, 0, 1, 1, 1, 1, 1, 0, 0, 1, 1, 0x08, 20, ()),
            # Unicast AP disconnect to a non-BSS node; the timer-arm call makes addr1 a group
            # address, the BSS node this node, and clears the txdesc word (retail re-reads all three):
            (1, 160, 0, 0, 1, 0, 0, 0, 0, 1, 16, 0, 1, 0, 20, ("addr1", "bss", "dur")),
            (1, 192, 0, 0, 1, 0, 0, 0, 0, 1, 16, 0, 1, 0, 20, ("addr1", "dur")),
            (1, 160, 0, 0, 1, 0, 0, 0, 0, 1, 16, 0, 1, 0, 20, ("bss", "dur")),
            # ... or switches the interface to STA mode (or mode 2) before the mode re-read:
            (1, 160, 0, 0, 1, 0, 0, 0, 0, 1, 16, 0, 1, 0, 20, ("sta",)),
            (1, 192, 0, 0, 1, 0, 0, 0, 0, 1, 16, 0, 0, 0, 20, ("mode2",)),
        ):
            (vmode, mtype, is_sta, ic516, is_ap, pmf, mcast, f0, bip_rc, buf_m, ps, same_bss, home,
             fc1, blen, stores) = (*row, 0, 20, ())[:16] if len(row) == 13 else row
            hdr = bytearray(32)
            hdr[1] = fc1
            hdr[4] = 1 if mcast else 0
            extra = []
            if stores:
                vals = {"addr1": (buf + 4, 1), "bss": (vap + 236, ni), "dur": (txdesc + 20, 0),
                        "sta": (vap + 312, 0), "mode2": (vap + 312, 2)}
                tag = pack("<I", w27.MGMT_TIMER_MAGIC) + b"".join(pack("<II", *vals[k]) for k in stores)
                extra = [(arena + w27.MGMT_TIMER_TAG, tag + bytes(28 - len(tag)))]
            item = case((ni, eb, mtype), [*extra,
                *osi_t, (ni, pack("<I", vap)), (ni + 12, pack("<I", ps)), (ni + 763, bytes([pmf])),
                (vap + 312, pack("<I", vmode)), (vap + 236, pack("<I", ni if same_bss else ni2)),
                (ic + 16, pack("<I", vap if is_sta else vap2)),
                (ic + 20, pack("<I", vap if is_ap else vap2)),
                (ic + 516, pack("<H", ic516)), (ic + 420, pack("<II", 0, ic + 420)),
                (eb + 4, pack("<I", desc)), (eb + 20, pack("<HH", 24, blen)), (eb + 44, pack("<I", txdesc)),
                (desc + 4, pack("<I", buf)), (buf, bytes(hdr)), (txdesc, pack("<I", f0)),
                (nvs + 1016, pack("<H", 100)), (nvs + 1339, b"\x02"),
                (w27.RET_MAP["ieee80211_is_bufferable_mmpdu"], pack("<I", buf_m)),
                (w27.RET_MAP["add_mic_ie_bip"], pack("<I", bip_rc)),
                (w27.RET_MAP["chm_is_at_home_channel"], pack("<I", home)),
            ])
            if stores:
                # strength-out audit (2026-12-20): these stores model a writer of the frame's addr1,
                # vap+236, txdesc+20 or vap+312 between the caller's reads and their re-reads
                # (0x246, 0x24e). The window holds only the OS adapter's timer disarm/arm, which run
                # no application code, and no retail writer of those fields in that window is shown
                # (a heap points-to lemma would be needed). Beyond domain until one is.
                import domain_label
                item = (item[0], domain_label.label(item[1], "fixture timer-arm callback stores "
                        + ", ".join(stores) + " between the read and the re-read; no retail writer in that "
                        "window is shown (strength-out MGMT-OUTPUT-AUDIT.md)"))
            yield item
        return
    if name == "ieee80211_tx_mgt_cb":
        eb, desc, txdesc, buf, vap, sta, ni1 = (
            arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1300,
            arena + 0x1400, arena + 0x1800, arena + 0x1c00,
        )
        for b0, is_ap, has_vap, has_sta, v320, ic516, mcast, q_rc, offch, srch, max_conn in (
            (0x08, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0),
            (0xc0, 1, 0, 1, 0, 0, 0, 0, 0, 0, 0),
            (0xc0, 1, 1, 1, 0, 0, 1, 1, 0, 0, 11),
            (0xc0, 1, 1, 1, 0, 0, 0, 0, 1, 0, 1),
            (0xa0, 1, 1, 1, 0, 0, 0, 1, 0, ni1, 1),
            (0xa0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 1),
            (0xb0, 1, 1, 1, 0, 0, 0, 1, 0, 0, 0),
            (0xb0, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0),
            (0x10, 1, 1, 1, 0, 0, 0, 1, 0, 0, 0),
            (0x10, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0),
            (0xd0, 1, 1, 1, 0, 0, 0, 0, 1, 0, 0),
            (0xd0, 0, 1, 1, 6, 0, 0, 0, 1, 0, 0),
            (0xc0, 0, 1, 1, 6, 1, 0, 0, 0, 0, 0),
            (0xc0, 0, 1, 0, 6, 1, 0, 0, 0, 0, 0),
            (0xc0, 0, 1, 1, 6, 0, 0, 0, 0, 0, 0),
            (0xc0, 0, 1, 1, 2, 0, 0, 0, 0, 0, 0),
        ):
            hdr = bytearray(32)
            hdr[0] = b0
            hdr[4] = 1 if mcast else 0
            yield case((eb,), [
                (eb + 4, pack("<I", desc)), (eb + 44, pack("<I", txdesc)),
                (desc + 4, pack("<I", buf)), (buf, bytes(hdr)),
                (txdesc + 16, pack("<I", (1 << 19) if is_ap else 0)),
                (ic + 16, pack("<I", sta if has_sta else 0)),
                (ic + 20, pack("<I", vap if has_vap else 0)),
                (ic + 516, pack("<H", ic516)),
                (sta + 320, bytes([v320])),
                (vap + 240, pack("<II", ni1, 0)), (vap + 240 + 40 + 280, pack("<I", ni1)),
                (nvs + 1014, bytes([max_conn])),
                (w27.RET_MAP["hostap_query_mac_in_list"], pack("<I", q_rc)),
                (w27.RET_MAP["offchan_in_progress"], pack("<I", offch)),
                (w27.RET_MAP["cnx_node_search"], pack("<I", srch)),
            ])
        # pp-round3: tx_status (txdesc byte 19, the top byte of word 4) at 0/1/2 on the
        # off-channel action path; protocol-version bits in fc0 (0x11/0x13: (re)assoc response
        # with fc0 bit 0 set, which the 0xd0 mask must drop); a SoftAP disconnect while the
        # station's connect status is 6, so taking the STA path after the AP path would show.
        for b0, is_ap, has_sta, v320, ic516, offch, st, q_rc in (
            (0xd0, 1, 1, 0, 0, 1, 0, 0), (0xd0, 1, 1, 0, 0, 1, 1, 0), (0xd0, 1, 1, 0, 0, 1, 2, 0),
            (0xd0, 0, 1, 2, 0, 1, 1, 0), (0xd0, 0, 1, 2, 0, 1, 2, 0), (0xd0, 0, 1, 2, 0, 1, 0xff, 0),
            (0x11, 1, 1, 0, 0, 0, 0, 1), (0x31, 1, 1, 0, 0, 0, 0, 1), (0x13, 1, 1, 0, 0, 0, 0, 1),
            (0x21, 1, 1, 0, 0, 0, 0, 1), (0xb1, 1, 1, 0, 0, 0, 0, 1),
            (0xc0, 1, 1, 6, 1, 0, 0, 0), (0xa0, 1, 1, 6, 1, 0, 0, 0), (0xc0, 1, 0, 6, 1, 0, 0, 0),
            (0xc1, 0, 1, 6, 1, 0, 0, 0), (0xa1, 0, 1, 6, 1, 0, 0, 0),
        ):
            hdr = bytearray(32)
            hdr[0] = b0
            yield case((eb,), [
                (eb + 4, pack("<I", desc)), (eb + 44, pack("<I", txdesc)),
                (desc + 4, pack("<I", buf)), (buf, bytes(hdr)),
                (txdesc + 16, pack("<I", ((1 << 19) if is_ap else 0) | (st << 24))),
                (ic + 16, pack("<I", sta if has_sta else 0)),
                (ic + 20, pack("<I", vap)),
                (ic + 516, pack("<H", ic516)),
                (sta + 320, bytes([v320])),
                (vap + 240, pack("<II", ni1, 0)), (vap + 240 + 40 + 280, pack("<I", ni1)),
                (nvs + 1014, bytes([1])),
                (w27.RET_MAP["hostap_query_mac_in_list"], pack("<I", q_rc)),
                (w27.RET_MAP["offchan_in_progress"], pack("<I", offch)),
                (w27.RET_MAP["cnx_node_search"], pack("<I", 0)),
            ])
        return
    if name == "ieee80211_beacon_alloc":
        ni, vap, ch_p, ch_info, wpa, appie, vnd_e, mesh_f, eb, desc, txdesc = (
            arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1810, arena + 0x1900,
            arena + 0x1a00, arena + 0x1b00, arena + 0x3b00, arena + 0x1c00, arena + 0x1d00, arena + 0x1e00,
        )
        # extra: additional writes; desc0: initial TX descriptor word (None leaves it as
        # arena fill); delta: opt-in body length (wave27_callbacks.BEACON_LEN_TAG):
        # beacon_construct's body is the requested length plus delta.
        for ci_p, ci8, v316, v341, ic487, ic488, has_app, mesh, mps, has_136, v136_4, bcn_ret, desc0, delta in (
            (0, 0, 0, 5, 0, 0, 0, 0, 0, 0, 0, 0, None, None),
            (ch_info, 0, 1, 9, 1, 0, 1, 0, 0, 1, 0, eb, None, None),
            (ch_info, 0x80, 1, 10, 1, 1, 1, 1, 0, 1, 1, eb, None, None),
            (ch_info, 0x100, 0, 7, 1, 1, 0, 1, 1, 0, 0, eb, None, None),
            # rate_count 8 sits between the <= 7 and > 8 limits; ch_info flags outside
            # 0x180; ic[487] 0 with ic[488] 1, and ic[487] 1 with ic[488] 2; a
            # descriptor with every bit set or only low bits; body == len and len - 1..3
            # (the length check and the 12-bit packed length's low bit).
            (ch_info, 0x1, 1, 8, 0, 1, 0, 0, 0, 0, 0, eb, 0xffffffff, 0),
            (ch_info, 0x7f, 0, 8, 1, 2, 1, 0, 0, 1, 1, eb, 0x00000fff, -1),
            (ch_info, 0x200, 1, 8, 0, 1, 1, 1, 1, 1, 1, eb, 0x3fffffff, -2),
            (ch_info, 0x180, 0, 6, 1, 2, 0, 0, 0, 0, 0, eb, 0xa5a5a5a5, -3),
            (ch_info, 0x1, 1, 1, 0, 0, 0, 0, 0, 0, 0, eb, 0x5a5a5a5b, 0),
        ):
            extra = []
            if desc0 is not None:
                # Realistic lengths (the NVS IE length word and the mesh size callbacks'
                # returns otherwise stay arena fill, which puts len above 16 bits).
                extra += [(desc, pack("<I", desc0)), (nvs + 872, pack("<I", 4 + v341)),
                          (w27.RET_MAP["mesh_cb_0"], pack("<I", 20)),
                          (w27.RET_MAP["mesh_cb_1"], pack("<I", 7)),
                          (w27.RET_MAP["ieee80211_vnd_lora_ie_size"], pack("<I", 9)),
                          (w27.RET_MAP["ieee80211_vnd_ie_size.part.0"], pack("<I", 11))]
            if delta is not None:
                extra.append((arena + w27.BEACON_LEN_TAG, pack("<I", 0xB0D10000 | (delta & 0xffff))))
            yield case((ni, arena + 0x2000), [
                (ni, pack("<I", vap)), (vap + 316, pack("<I", v316)), (vap + 341, bytes([v341])),
                (ic + 436, pack("<I", wpa)), (wpa + 44, pack("<I", w27.CALLBACK_ADDRS["wpa_cb_1"])),
                # Value audit (hook-audit2): wpa_ap_get_wpa_ie returns the AP's RSN element (it was
                # arena fill); the hook writes *len = 2 + its length byte.
                (arena + 0x1f00, b"\x30\x14\x01\x00\x00\x0f\xac\x04\x01\x00\x00\x0f\xac\x04\x01\x00\x00\x0f\xac\x02\x0c\x00"),
                (w27.RET_MAP["wpa_cb_1"], pack("<I", arena + 0x1f00)),
                (ic + 487, bytes([ic487, ic488])),
                (ic + 636, pack("<I", appie if has_app else 0)), (appie, pack("<H", 12)),
                (ic + 116, pack("<I", mesh)), (arena + 0x3be8, pack("<I", mps)),
                (mesh_f + 44, pack("<I", w27.CALLBACK_ADDRS["mesh_cb_0"])),
                (mesh_f + 48, pack("<I", w27.CALLBACK_ADDRS["mesh_cb_1"])),
                (ic + 136, pack("<I", vnd_e if has_136 else 0)), (vnd_e + 4, pack("<IB", v136_4, 6)),
                (ch_p, b"\x06"), (ch_info + 8, pack("<I", ci8)),
                (w27.RET_MAP["chm_get_home_channel"], pack("<I", ch_p)),
                (w27.RET_MAP["chm_get_chan_info"], pack("<I", ci_p)),
                (w27.RET_MAP["ieee80211_getbcnframe"], pack("<I", bcn_ret)),
                (eb + 4, pack("<I", desc)), (eb + 44, pack("<I", txdesc)),
                *extra,
            ])
        return
    if name == "ieee80211_output_process":
        eb1, eb2, d1, d2, t1, t2, b1, b2, ni1 = (
            arena + 0x1000, arena + 0x1100, arena + 0x1200, arena + 0x1300,
            arena + 0x1400, arena + 0x1500, arena + 0x1600, arena + 0x1700, arena + 0x1800,
        )
        def mk_op(home=1, pend=0, q_nodes=(), cache=0, srch=ni1, is_wapi=0, alloc=eb2, encap_cb=0,
                  t0_flags=0, t4_flags=15, t16_ifx=0, etype=0x0800, b17=0, enc_ret=eb2, ni12=0):
            hdr = bytearray(32)
            hdr[12] = (etype >> 8) & 0xff
            hdr[13] = etype & 0xff
            hdr[17] = b17
            writes = [
                *osi_base,
                (ic + 420, pack("<II", pend, ic + 420)),
                (arena + 0x3600, pack("<I", encap_cb)),
                (arena + 0x3800 + 48, pack("<H", 0)),
                (eb1 + 4, pack("<I", d1)), (eb1 + 20, pack("<HH", 24, 40)), (eb1 + 44, pack("<I", t1)),
                (d1 + 4, pack("<I", b1)), (b1, bytes(hdr)),
                (t1, pack("<II", t0_flags, t4_flags)), (t1 + 16, pack("<I", t16_ifx << 19)),
                (eb2 + 4, pack("<I", d2)), (eb2 + 20, pack("<HH", 24, 40)), (eb2 + 44, pack("<I", t2)),
                (d2 + 4, pack("<I", b2)), (b2, bytes(hdr)),
                (t2, pack("<II", t0_flags, t4_flags)), (t2 + 16, pack("<I", t16_ifx << 19)),
                (ni1 + 12, pack("<I", ni12)),
                (w27.RET_MAP["chm_is_at_home_channel"], pack("<I", home)),
                (w27.RET_MAP["config_is_cache_tx_buf_enabled"], pack("<I", cache)),
                (w27.RET_MAP["ieee80211_search_node"], pack("<I", srch)),
                (w27.RET_MAP["is_wapi_alloc_tx_buf"], pack("<I", is_wapi)),
                (w27.RET_MAP["ieee80211_wapi_alloc_tx_buf"], pack("<I", alloc)),
                (w27.RET_MAP["ic_ebuf_alloc"], pack("<I", alloc)),
                (w27.RET_MAP["ieee80211_classify"], pack("<I", 3)),
                (w27.RET_MAP["ieee80211_encap_esfbuf"], pack("<I", enc_ret)),
            ]
            if not q_nodes:
                writes.append((arena + 0x3614, pack("<II", 0, arena + 0x3614)))
            elif len(q_nodes) == 1:
                writes.extend([(arena + 0x3614, pack("<II", q_nodes[0], q_nodes[0] + 40)), (q_nodes[0] + 40, pack("<I", 0))])
            else:
                writes.extend([
                    (arena + 0x3614, pack("<II", q_nodes[0], q_nodes[1] + 40)),
                    (q_nodes[0] + 40, pack("<I", q_nodes[1])),
                    (q_nodes[1] + 40, pack("<I", 0)),
                ])
            return case((), writes)
        yield mk_op(home=1, pend=eb1, q_nodes=())
        yield mk_op(home=0, pend=eb1, q_nodes=())
        yield mk_op(home=1, pend=0, q_nodes=(eb1,), cache=1, srch=0, alloc=0)
        yield mk_op(home=1, pend=0, q_nodes=(eb1, eb2), cache=1, srch=ni1, is_wapi=0, alloc=0)
        yield mk_op(home=1, pend=0, q_nodes=(eb1,), cache=1, srch=ni1, is_wapi=1, alloc=eb2, encap_cb=w27.CALLBACK_ADDRS["encap_amsdu_cb"], t0_flags=0x4000)
        yield mk_op(home=1, pend=0, q_nodes=(eb1,), cache=1, srch=ni1, is_wapi=0, alloc=eb2, encap_cb=0, t0_flags=0x8000, t4_flags=2, enc_ret=0)
        yield mk_op(home=1, pend=0, q_nodes=(eb1,), cache=0, srch=0)
        yield mk_op(home=1, pend=0, q_nodes=(eb1,), cache=0, srch=ni1, t16_ifx=0, etype=0x888e, t4_flags=15, enc_ret=eb1, ni12=16)
        yield mk_op(home=1, pend=0, q_nodes=(eb1,), cache=0, srch=ni1, t16_ifx=0, etype=0x88b4, b17=12, enc_ret=eb1, ni12=0)
        yield mk_op(home=1, pend=0, q_nodes=(eb1,), cache=0, srch=ni1, t16_ifx=0, etype=0x88b4, b17=5, enc_ret=eb1, ni12=0)
        yield mk_op(home=1, pend=0, q_nodes=(eb1,), cache=0, srch=ni1, t16_ifx=1, etype=0x888e, enc_ret=eb1, ni12=16)
        yield mk_op(home=0, pend=0, q_nodes=(eb1,), cache=0, srch=ni1, t16_ifx=1, etype=0x0800, enc_ret=eb1, ni12=0)
        return
    if name == "ieee80211_send_probereq":
        ni, sa, da, bssid, ssid, vap, ch_p, ch_i, eb, desc, txdesc, ie96, ie60, ie40, vnd = (
            arena + 0x1000, arena + 0x1100, arena + 0x1110, arena + 0x1120, arena + 0x1130,
            arena + 0x1200, arena + 0x1400, arena + 0x1410, arena + 0x1500, arena + 0x1540,
            arena + 0x1580, arena + 0x1600, arena + 0x1610, arena + 0x1620, arena + 0x1630,
        )
        mesh_f = arena + 0x3b00
        for ci_p, ci8, v341, h96, h60, h40, mesh, h140, v140_4, ret_eb, slen, b_en in (
            (0, 0, 5, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (ch_i, 0, 8, 1, 0, 0, 0, 1, 0, 0, 0, 0),
            (ch_i, 0x80, 10, 1, 1, 1, 1, 1, 1, eb, 4, 1),
            (ch_i, 0x100, 6, 0, 0, 0, 0, 1, 0, eb, 0, 0),
            (ch_i, 0x100, 6, 0, 0, 0, 0, 0, 0, eb, 0, 0),
        ):
            yield case((ni, sa, da, bssid, ssid, slen, 2, b_en), [
                (ic + 16, pack("<I", vap)), (vap + 341, bytes([v341])),
                (ic + 96, pack("<I", ie96 if h96 else 0)), (ie96, pack("<H", 8)),
                (ic + 60, pack("<I", ie60 if h60 else 0)), (ie60, pack("<H", 10)),
                (ic + 40, pack("<I", ie40 if h40 else 0)), (ie40, pack("<H", 6)),
                (ic + 116, pack("<I", mesh)),
                (mesh_f + 60, pack("<I", w27.CALLBACK_ADDRS["mesh_cb_3"])),
                (ic + 140, pack("<I", vnd if h140 else 0)), (vnd + 4, pack("<IB", v140_4, 5)),
                (ch_p, b"\x06"), (ch_i + 8, pack("<I", ci8)),
                (sa, b"\x11\x22\x33\x44\x55\x66"), (da, b"\xff\xff\xff\xff\xff\xff"),
                (bssid, b"\xaa\xbb\xcc\xdd\xee\xff"), (ssid, b"TEST"),
                (eb + 4, pack("<I", desc)), (eb + 44, pack("<I", txdesc)),
                (desc, pack("<II", 0, arena + 0x2a00)), (txdesc + 16, pack("<I", 0)),
                (w27.RET_MAP["chm_get_current_channel"], pack("<I", ch_p)),
                (w27.RET_MAP["chm_get_chan_info"], pack("<I", ci_p)),
                (w27.RET_MAP["ieee80211_getmgtframe"], pack("<I", ret_eb)),
            ])
        # Round 3: channel flags bit 0 alone (the 0x180 mask), rate counts 7 and 9 either
        # side of 8, a one-byte SSID, mask indexes 31 and 33, and a TX descriptor control
        # word with every bit set, for tx_flags 0, 1 and 2.
        for ci8, v341, slen, mask, b_en, ctrl in (
            (0x1, 6, 0, 2, 0, 0), (0x81, 6, 0, 2, 0, 0),
            (0x100, 7, 0, 2, 0, 0), (0x100, 9, 0, 2, 0, 0),
            (0x100, 6, 1, 2, 0, 0),
            (0x100, 6, 0, 31, 0, 0), (0x100, 6, 0, 33, 0, 0),
            (0x100, 6, 0, 2, 0, 0xffffffff), (0x100, 6, 0, 2, 1, 0xffffffff),
            (0x100, 6, 0, 2, 1, 0), (0x100, 6, 0, 2, 2, 0x00020001),
        ):
            yield case((ni, sa, da, bssid, ssid, slen, mask, b_en), [
                (ic + 16, pack("<I", vap)), (vap + 341, bytes([v341])),
                (ic + 96, pack("<I", 0)), (ic + 60, pack("<I", 0)), (ic + 40, pack("<I", 0)),
                (ic + 116, pack("<I", 0)), (ic + 140, pack("<I", 0)),
                (ch_p, b"\x06"), (ch_i + 8, pack("<I", ci8)),
                (sa, b"\x11\x22\x33\x44\x55\x66"), (da, b"\xff\xff\xff\xff\xff\xff"),
                (bssid, b"\xaa\xbb\xcc\xdd\xee\xff"), (ssid, b"TEST"),
                (eb + 4, pack("<I", desc)), (eb + 44, pack("<I", txdesc)),
                (desc, pack("<II", 0, arena + 0x2a00)), (txdesc + 16, pack("<I", ctrl)),
                (w27.RET_MAP["chm_get_current_channel"], pack("<I", ch_p)),
                (w27.RET_MAP["chm_get_chan_info"], pack("<I", ch_i)),
                (w27.RET_MAP["ieee80211_getmgtframe"], pack("<I", eb)),
            ])
        return
    if name == "ieee80211_beacon_construct":
        eb, frm, bo, ni, vap, desc, ch_p, ch_i, wpa, wpa_ie, vnd = (
            arena + 0x1000, arena + 0x2000, arena + 0x1100, arena + 0x1200, arena + 0x1400,
            arena + 0x1600, arena + 0x1700, arena + 0x1710, arena + 0x1800, arena + 0x1840, arena + 0x1900,
        )
        mesh_f = arena + 0x3b00
        for ic28, hidden, v312, mesh, mps, ic487, ic488, v340, v316, wpa_ret, v164, h136, v136_4 in (
            (0x08000000, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0),
            (0x00000000, 1, 1, 0, 0, 1, 0, 2, 1, 0, 0, 1, 0),
            (0x00200000, 0, 1, 1, 1, 1, 1, 3, 1, wpa_ie, 0x2000, 1, 1),
            (0x00000000, 0, 1, 1, 0, 1, 1, 3, 0, 0, 0x2000, 0, 0),
            # pp-round3: ERP element bits: IC flag bit 20 (use protection) alone, bit 19 alone,
            # with barker, and all bits, on 11BG (2) and 11BGN (3).
            (0x00100000, 0, 1, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0),
            (0x00080000, 0, 1, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0),
            (0x00300000, 0, 1, 0, 0, 0, 0, 3, 0, 0, 0, 0, 0),
            (0x00180000, 0, 1, 0, 0, 0, 0, 3, 0, 0, 0, 0, 0),
            (0xffefffff, 0, 1, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0),
            (0xffffffff, 0, 1, 0, 0, 0, 0, 2, 0, 0, 0, 0, 0),
        ):
            yield case((eb, frm, bo, ni), [
                (ni, pack("<I", vap)), (vap + 312, pack("<II", v312, v316)),
                (vap + 340, bytes([v340, 8])), (vap + 164, pack("<I", v164)),
                (ic + 28, pack("<I", ic28)), (ic + 116, pack("<I", mesh)),
                (ic + 436, pack("<I", wpa)), (wpa + 44, pack("<I", w27.CALLBACK_ADDRS["wpa_cb_1"])),
                (ic + 487, bytes([ic487, ic488])),
                (ic + 136, pack("<I", vnd if h136 else 0)), (vnd + 4, pack("<IB", v136_4, 4)),
                (nvs + 872, pack("<I", 4)), (nvs + 876, b"AP01"),
                (nvs + 1013, bytes([hidden])), (nvs + 1016, pack("<H", 100)), (nvs + 1339, b"\x02"),
                (arena + 0x3be8, pack("<I", mps)),
                (mesh_f + 56, pack("<IIIII", w27.CALLBACK_ADDRS["mesh_cb_2"], w27.CALLBACK_ADDRS["mesh_cb_3"],
                                   w27.CALLBACK_ADDRS["mesh_cb_4"], w27.CALLBACK_ADDRS["mesh_cb_5"], w27.CALLBACK_ADDRS["mesh_cb_6"])),
                (ch_p, b"\x06"), (eb + 4, pack("<I", desc)), (eb + 20, pack("<H", 24)), (desc + 4, pack("<I", frm - 24)),
                (wpa_ie, b"\x30\x14\x01\x00\x00\x0f\xac\x04\x01\x00\x00\x0f\xac\x04\x01\x00\x00\x0f\xac\x02\x0c\x00"),  # a WPA2-PSK CCMP RSN element as hostapd builds it (value audit)
                (w27.RET_MAP["chm_get_home_channel"], pack("<I", ch_p)),
                (w27.RET_MAP["chm_get_chan_info"], pack("<I", ch_i)),
                (w27.RET_MAP["ieee80211_getcapinfo"], pack("<I", 0x0411)),
                (w27.RET_MAP["wpa_cb_1"], pack("<I", wpa_ret)),
            ])
        return
    if name == "ieee80211_auth_construct":
        ni, vap, vap2, wpa, sae_b, ft_b, chal, eb, desc, txdesc, key, cip = (
            arena + 0x1000, arena + 0x1400, arena + 0x1600, arena + 0x1800, arena + 0x1880,
            arena + 0x1900, arena + 0x1a00, arena + 0x1b00, arena + 0x1b40, arena + 0x1b80,
            arena + 0x1c00, arena + 0x1d00,
        )
        mesh_f = arena + 0x3b00
        for v312, wpa3, ic508, h644, arg, wpa_ret, wpa_len, hchal, mesh, mroot, ret_eb, ic656, ic657, enc_ret, is_ap, *rest in (
            (0, 1, 6, 1, 0x00000001, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            (0, 1, 6, 1, 0x00000001, 0, 0, 0, 1, 0, eb, 0, 0, 0, 0),
            (0, 1, 6, 0, 0x00010001, 0, 0, 0, 1, 1, eb, 1, 1, 0, 0),
            (0, 1, 6, 0, 0x00000001, 0, 0xffffffff, 0, 0, 0, eb, 0, 0, 0, 0),
            (0, 1, 6, 0, 0x00000001, 0, 0, 0, 0, 0, eb, 0, 0, 0, 0),
            # Value audit (hook-audit2): ESP-IDF's SAE builder (default group 19) returns a 98-byte
            # commit (group 2 + scalar 32 + element 64) and a 34-byte confirm (send-confirm 2 + 32).
            (0, 1, 6, 0, 0x00000001, sae_b, 98, 0, 0, 0, eb, 1, 0, 0, 0),
            (0, 1, 6, 0, 0x00000001, sae_b, 98, 0, 0, 0, eb, 0, 0, 0, 0),
            (0, 1, 6, 0, 0x00000002, sae_b, 34, 0, 0, 0, eb, 1, 0, 0, 0),
            (0, 1, 0, 0, 0x00000000, 0, 0, 0, 0, 0, eb, 0, 0, 0, 0),
            (0, 0, 8, 1, 0x00000001, 0, 0, 0, 0, 0, eb, 0, 0, 0, 0),
            (0, 0, 8, 0, 0x00000001, 0, 0, 0, 0, 0, eb, 0, 0, 0, 0),
            (0, 0, 2, 0, 0x00000001, 0, 0, 0, 0, 0, eb, 0, 0, 0, 0),
            (0, 0, 0, 0, 0x00000001, 0, 0, 0, 0, 0, eb, 0, 0, 0, 0),
            (1, 0, 0, 0, 0x00000002, 0, 0, 1, 0, 0, eb, 0, 0, key, 1),
            (1, 0, 0, 0, 0x00000002, 0, 0, 1, 0, 0, eb, 0, 0, key, 0),
            (1, 0, 0, 0, 0x00000003, 0, 0, 1, 0, 0, eb, 0, 0, 0, 0),
            (1, 0, 0, 0, 0x00010002, 0, 0, 1, 0, 0, eb, 0, 0, 0, 0),
            (1, 0, 0, 0, 0x00000003, 0, 0, 0, 0, 0, eb, 0, 0, 0, 0),
            (1, 0, 0, 0, 0x00000002, 0, 0, 0, 0, 0, eb, 0, 0, 0, 0),
            (1, 0, 0, 0, 0x00000004, 0, 0, 0, 0, 0, eb, 0, 0, 0, 0),
            # Optional trailing fields (key[0], txdesc control word); the cases above keep 0x02 and 0.
            # Encrypted challenge with an odd key byte and a full control word: the key byte's
            # bit 0 and the control bits outside 0xf00 must survive the 0xfffff0ff mask.
            (1, 0, 0, 0, 0x00000002, 0, 0, 1, 0, 0, eb, 0, 0, key, 1, 0x03, 0xffffffff),
            (1, 0, 0, 0, 0x00000002, 0, 0, 1, 0, 0, eb, 0, 0, key, 0, 0x81, 0x12345678),
            # Challenge without a key (crypto_encap returns NULL), control word all ones:
            # only the key-index nibble 0xf00 is cleared.
            (1, 0, 0, 0, 0x00000002, 0, 0, 1, 0, 0, eb, 0, 0, 0, 0, 0x02, 0xffffffff),
            (1, 0, 0, 0, 0x00000003, 0, 0, 1, 0, 0, eb, 0, 0, 0, 1, 0x02, 0xa5a5a5a5),
            # SAE commit whose builder fails without writing *len (AUTH_LEN_UNSET): the
            # length stays at its initial -1, so retail drops to state INIT and returns NULL.
            (0, 1, 6, 0, 0x00000001, 0, w27.AUTH_LEN_UNSET, 0, 0, 0, eb, 0, 0, 0, 0),
            (0, 1, 6, 0, 0x00000002, 0, w27.AUTH_LEN_UNSET, 0, 0, 0, eb, 1, 0, 0, 0),
        ):
            key0, ctl = rest if rest else (0x02, 0)
            yield case((ni, arg), [
                (ni, pack("<I", vap)), (vap + 312, pack("<I", v312)),
                (vap + 176, pack("<I", chal if hchal else 0)), (chal, b"\x55" * 128),
                (ic + 20, pack("<I", vap if is_ap else vap2)),
                (ic + 116, pack("<I", mesh)), (arena + 0x367c, bytes([mroot])),
                (ic + 436, pack("<I", wpa)), (wpa + 72, pack("<I", w27.CALLBACK_ADDRS["wpa_cb_2"])),
                (ic + 508, bytes([ic508])), (ic + 644, pack("<I", ft_b if h644 else 0)),
                (ic + 656, bytes([ic656, ic657])),
                (ft_b, pack("<H", 8) + b"\x77" * 8), (sae_b, b"\x88" * 98),
                (mesh_f + 60, pack("<I", w27.CALLBACK_ADDRS["mesh_cb_3"])),
                (eb + 4, pack("<I", desc)), (eb + 44, pack("<I", txdesc)),
                (desc + 4, pack("<I", arena + 0x2a00)), (txdesc, pack("<I", 0)), (txdesc + 16, pack("<I", ctl)),
                (key, bytes([key0])), (key + 160, pack("<I", cip)), (cip, pack("<I", 3)),
                (w27.RET_MAP["sta_is_wpa3_enabled"], pack("<I", wpa3)),
                (w27.RET_MAP["wpa_cb_2"], pack("<I", wpa_ret)),
                (w27.RET_MAP["wpa_cb_3"], pack("<I", wpa_len)),
                (w27.RET_MAP["ieee80211_getmgtframe"], pack("<I", ret_eb)),
                (w27.RET_MAP["ieee80211_crypto_encap"], pack("<I", enc_ret)),
            ])
        return
    if name == "ieee80211_alloc_proberesp":
        ni, vap, ch_p, ch_i, wpa, wpa_ie, ie100, ie640, vnd, eb, desc = (
            arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1810, arena + 0x1900,
            arena + 0x1980, arena + 0x1a00, arena + 0x1a20, arena + 0x1a40, arena + 0x1b00, arena + 0x1b40,
        )
        mesh_f = arena + 0x3b00
        BUF_FIT = 65222 - 95  # retail: requested capacity 65222, body 95 bytes at the default buf (case 7)
        for ci_p, ci8, v316, wpa_ret, v341, ic487, ic488, h100, mesh, h640, h144, v144_4, ret_eb, slen, v340, a1, v164, *rest in (
            (0, 0, 0, 0, 5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0),
            (ch_i, 0, 1, 0, 7, 1, 0, 1, 0, 1, 1, 0, eb, 0, 3, 1, 0),
            (ch_i, 0x80, 1, wpa_ie, 9, 1, 1, 1, 1, 1, 1, 1, eb, 5, 3, 0, 0x2000),
            (ch_i, 0x100, 0, 0, 6, 0, 0, 0, 0, 0, 0, 0, eb, 4, 2, 0, 0),
            # channel flags with only bit 0 (the 0x180 mask must drop it), 8 rates (the
            # "> 7" boundary of the extended-rates term), a 1-byte SSID (copied only when
            # nonzero), and vap flags bit 0 without the WME bit 0x2000
            (ch_i, 1, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, eb, 1, 2, 0, 1),
            # 7 rates (the "<= 6" boundary), SSID length 2, channel flags 0x180
            (ch_i, 0x180, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, eb, 2, 2, 0, 0x2000),
            # body length exactly equal to the requested capacity: the descriptor's buf
            # word (read after the frame is built) is moved so the body measures
            # capacity bytes; retail returns the buffer, a ">=" check would hang
            (ch_i, 0x80, 1, wpa_ie, 9, 1, 1, 1, 1, 1, 1, 1, eb, 5, 3, 0, 0x2000, "fit"),
        ):
            yield case((ni, a1), [
                (ni, pack("<I", vap)), (vap + 164, pack("<I", v164)),
                (vap + 316, pack("<I", v316)), (vap + 340, bytes([v340, v341])),
                (ic + 100, pack("<I", ie100 if h100 else 0)), (ie100, pack("<H", 8)),
                (ic + 116, pack("<I", mesh)), (ic + 436, pack("<I", wpa)),
                (wpa + 44, pack("<I", w27.CALLBACK_ADDRS["wpa_cb_1"])),
                (ic + 487, bytes([ic487, ic488])),
                (ic + 640, pack("<I", ie640 if h640 else 0)), (ie640, pack("<H", 10)),
                (ic + 144, pack("<I", vnd if h144 else 0)), (vnd + 4, pack("<IB", v144_4, 4)),
                (mesh_f + 60, pack("<I", w27.CALLBACK_ADDRS["mesh_cb_3"])),
                (nvs + 872, pack("<I", slen)), (nvs + 876, b"HELLO"), (nvs + 1016, pack("<H", 100)),
                (ch_p, b"\x06"), (ch_i + 8, pack("<I", ci8)),
                (eb + 4, pack("<I", desc)), (desc + 4, pack("<I", arena + 0x2a00 - (BUF_FIT if rest else 0))),
                (wpa_ie, b"\x30\x14\x01\x00\x00\x0f\xac\x04\x01\x00\x00\x0f\xac\x04\x01\x00\x00\x0f\xac\x02\x0c\x00"),  # a WPA2-PSK CCMP RSN element as hostapd builds it (value audit)
                (w27.RET_MAP["chm_get_home_channel"], pack("<I", ch_p)),
                (w27.RET_MAP["chm_get_chan_info"], pack("<I", ci_p)),
                (w27.RET_MAP["wpa_cb_1"], pack("<I", wpa_ret)),
                (w27.RET_MAP["ieee80211_getmgtframe"], pack("<I", ret_eb)),
                (w27.RET_MAP["ieee80211_getcapinfo"], pack("<I", 0x0411)),
            ])
        return
    if name == "ieee80211_assoc_resp_construct":
        ni, vap, ie104, ie48, vnd, eb, desc = (
            arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1820,
            arena + 0x1840, arena + 0x1900, arena + 0x1940,
        )
        mesh_f = arena + 0x3b00
        for v341, v552, h104, mesh, mps, h48, h152, v152_4, status, ret_eb, v340, n49, ic28, v324, n12, n818, v554, v164 in (
            (5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 100, 0),
            (5, 0, 0, 0, 0, 0, 0, 0, 0, eb, 1, 1, 0, 0, 0, 0, 100, 0),
            (8, 1, 1, 1, 0, 1, 1, 0, 1, eb, 2, 1, 0, 0x80000, 0, 0, 100, 0x2000),
            (10, 1, 1, 1, 1, 1, 1, 1, 30, eb, 3, 2, 0x200000, 0x80000, 194, 50, 100, 0x2000),
            (6, 1, 0, 0, 0, 0, 0, 0, 0, eb, 2, 3, 0, 0, 64, 150, 100, 0),
        ):
            yield case((ni, status), [
                (ni, pack("<I", vap)), (ni + 12, pack("<I", n12)), (ni + 38, pack("<H", 0xc001)),
                (ni + 49, bytes([n49])), (ni + 818, pack("<H", n818)),
                (vap + 164, pack("<I", v164)), (vap + 324, pack("<I", v324)),
                (vap + 340, bytes([v340, v341])), (vap + 552, pack("<HH", v552, v554)),
                (ic + 28, pack("<I", ic28)), (ic + 48, pack("<I", ie48 if h48 else 0)), (ie48, pack("<H", 8)),
                (ic + 104, pack("<I", ie104 if h104 else 0)), (ie104, pack("<H", 10)),
                (ic + 116, pack("<I", mesh)), (arena + 0x3be8, pack("<I", mps)),
                (ic + 152, pack("<I", vnd if h152 else 0)), (vnd + 4, pack("<IB", v152_4, 5)),
                (mesh_f + 60, pack("<IIII", w27.CALLBACK_ADDRS["mesh_cb_3"], w27.CALLBACK_ADDRS["mesh_cb_4"], 0, w27.CALLBACK_ADDRS["mesh_cb_6"])),
                (eb + 4, pack("<I", desc)), (desc + 4, pack("<I", arena + 0x2a00)),
                (w27.RET_MAP["ieee80211_getmgtframe"], pack("<I", ret_eb)),
                (w27.RET_MAP["ieee80211_getcapinfo"], pack("<I", 0x0411)),
            ])
        # tx-path-fix: one field per case away from a mesh-off base, so each bit test and
        # size boundary (rate_count 7 and 9, phymode 4, ic+28 bits 0/19/20, flags_ht bit 0,
        # vap+164 bits 0/13, node+12 bits 0/1/6/7) decides an IE or the capacity on its own.
        # The last case makes the frame length equal its capacity (lora IE size chosen so):
        # retail returns the frame there, and only length > capacity is the assert hang.
        def mk_rc(v340=1, v341=5, n49=1, ic28=0, v324=0, n12=0, v164=0, lora=0):
            return case((ni, 0), [
                (ni, pack("<I", vap)), (ni + 12, pack("<I", n12)), (ni + 38, pack("<H", 0xc001)),
                (ni + 49, bytes([n49])), (vap + 164, pack("<I", v164)), (vap + 324, pack("<I", v324)),
                (vap + 340, bytes([v340, v341])), (vap + 552, pack("<HH", 0, 100)),
                (ic + 28, pack("<I", ic28)), (ic + 48, pack("<I", 0)), (ic + 104, pack("<I", 0)),
                (ic + 116, pack("<I", 0)), (ic + 152, pack("<I", 0)),
                (eb + 4, pack("<I", desc)), (desc + 4, pack("<I", arena + 0x2a00)),
                (w27.RET_MAP["ieee80211_getmgtframe"], pack("<I", eb)),
                (w27.RET_MAP["ieee80211_getcapinfo"], pack("<I", 0x0411)),
                (w27.RET_MAP["ieee80211_vnd_lora_ie_size"], pack("<I", lora & 0xffffffff)),
                (w27.RET_MAP["ieee80211_vnd_ie_size.part.0"], pack("<I", 0)),
            ])
        yield mk_rc(v341=7)
        yield mk_rc(v341=9)
        yield mk_rc(v340=4, n49=2)
        yield mk_rc(v340=2, n49=4)
        for bits in (0x100000, 0x080000, 0x000001, 0x380000):
            yield mk_rc(v340=2, n49=2, ic28=bits)
        yield mk_rc(v324=1, n12=0x40)
        yield mk_rc(v164=0, n12=2)
        yield mk_rc(v164=1, n12=2)
        yield mk_rc(v164=0x2000, n12=1)
        yield mk_rc(n12=0xc1)
        yield mk_rc(lora=30 - 113)  # capacity 30 == length 30 (5 rates: 100 + 13)
        return
    if name == "ieee80211_encap_esfbuf":
        ni, vap, vap2, eb, desc, txdesc, buf, tap, key, cip = (
            arena + 0x1000, arena + 0x1400, arena + 0x1600, arena + 0x1800, arena + 0x1840,
            arena + 0x1880, arena + 0x2400, arena + 0x1a00, arena + 0x1b00, arena + 0x1c00,
        )
        def mk_ee(tid=0, v312=0, is_sta=1, is_ap=0, t0=0, da0=0, n12=2, mesh=0, mroot=1, eb28=0,
                  v164=16, n36=0, enc_ret=key, has_tap=1, tap44=4, n612=0xff, amp_en=0, mc32=0,
                  v324=0x100000, n142=0, mtop=0, m_w4=0, m_b0=0, m_b1=0, m_b8=0, m_bcast=0, m_pay=4,
                  pat=None, eth=b"\x08\x00", seqv=0, d0=0, t16=0, t20=0, n142v=None, mlen=0,
                  k0=3, cipv=4, m_dst=None, ic120=None, ic112=None, sec_hdr=None):
            if sec_hdr is not None:
                # Value audit (hook-audit2): the crypto_encap hook prepends sec_hdr bytes, which is what
                # the key's cipher encap does only for that cipher's header length (WEP 4, CCMP 8,
                # SMS4 18), so the key's cipher type follows the header length.
                cipv = {4: 1, 8: 3, 18: 4}[sec_hdr]
            # pat: fill the frame with distinct bytes (seeded) so copies, LLC/SNAP bytes and header
            # offsets are visible; eth: EtherType bytes; seqv: per-TID sequence counters (node+174);
            # d0: descriptor control word; t16/t20: tx descriptor words; n142v: per-AC bytes at
            # node+142; mlen: eb+22 payload length.
            frame = bytearray(256) if pat is None else bytearray((pat + 29 * i) & 0xff for i in range(256))
            frame[0] = da0
            frame[12:14] = eth
            # Mesh header at buf + 64 + 6 + 24/26 + 8 = buf + 102 or 104 (frame offset 38 or 40)
            # (38, 40): where the header sat when the align_eb stub left the buffer alone; 14: where it
            # sits now that the stub moves the descriptor back over the 802.11 header (written last).
            for off in (38, 40, 14):
                frame[off] = m_b0
                frame[off + 1] = m_b1
                frame[off + 4:off + 8] = pack("<I", m_w4)
                frame[off + 8:off + 14] = (m_dst if m_dst is not None else
                                           b"\xff\xff\xff\xff\xff\xff" if m_bcast else bytes([m_b8, 2, 3, 4, 5, 6]))
                frame[off + 28] = m_pay
                frame[off + 33] = m_pay
            return case((ni, eb, tid), [
                (ni, pack("<I", vap)), (ni + 4, b"\x11\x22\x33\x44\x55\x66"),
                (ni + 12, pack("<I", n12)), (ni + 36, bytes([n36])),
                (ni + 142, bytes([n142] * 28) if n142v is None else bytes(n142v)),
                (ni + 174, b"\x00" * 32 if not seqv else b"".join(pack("<H", (seqv + 0x111 * k) & 0xffff) for k in range(16))),
                (ni + 580, pack("<I", tap if has_tap else 0) * 8), (ni + 612, bytes([n612])),
                (tap + 44, pack("<H", tap44)), (tap + 74, pack("<H", 7)),
                (vap + 164, pack("<I", v164)), (vap + 312, pack("<I", v312)), (vap + 324, pack("<I", v324)),
                (ic + 16, pack("<I", vap if is_sta else vap2)),
                (ic + 20, pack("<I", vap if is_ap else vap2)),
                (ic + 116, pack("<I", mesh)),
                (arena + 0x367c, bytes([mroot])), (arena + 0x3be0, pack("<I", mtop)),
                (arena + 0x3740 + 32, pack("<I", mc32)), (arena + 0x3d20, b"\xff\xff\xff\xff\xff\xff"),
                (eb + 4, pack("<I", desc)), (eb + 20, pack("<HH", 0, mlen or 60)), (eb + 28, pack("<I", eb28)),
                (eb + 44, pack("<I", txdesc)), (desc, pack("<II", d0, buf + 64)), (buf, bytes(frame)),
                (buf + 64, bytes(frame)), (txdesc, pack("<I", t0)), (txdesc + 16, pack("<II", t16, t20)),
                (key, bytes([k0])), (key + 160, pack("<I", cip)), (cip, pack("<I", cipv)),
                *([(ic + 120, pack("<I", ic120))] if ic120 is not None else []),
                *([(ic + 112, pack("<I", ic112))] if ic112 is not None else []),
                (w27.RET_MAP["ieee80211_crypto_encap"], pack("<I", enc_ret)),
                (w27.RET_MAP["ieee80211_ampdu_enable"], pack("<I", amp_en)),
                *([(arena + w27.ENCAP_HDR_TAG, pack("<II", w27.ENCAP_HDR_MAGIC, sec_hdr))]
                  if sec_hdr is not None else []),
            ])
        yield mk_ee(tid=0, v312=2, n12=0, v164=0)
        yield mk_ee(tid=1, v312=0, t0=0x8000, n12=0x803, n142=1, has_tap=1, tap44=4, n612=0xff)
        yield mk_ee(tid=2, v312=1, is_sta=0, is_ap=1, da0=1, n12=3, v164=16, n36=1, t0=4, enc_ret=key)
        yield mk_ee(tid=3, v312=1, is_sta=0, is_ap=1, da0=0, n12=0x802, v164=16, n36=1, t0=0, enc_ret=0, has_tap=1, tap44=4, n612=0)
        yield mk_ee(tid=4, v312=0, n12=0x802, v164=16, n36=0, has_tap=1, tap44=2, amp_en=1, mc32=1)
        yield mk_ee(tid=5, v312=0, n12=0x802, has_tap=1, tap44=0, amp_en=0)
        yield mk_ee(tid=6, v312=0, n12=0x802, has_tap=0, amp_en=1, mc32=0)
        yield mk_ee(tid=4, v312=0, n12=0x802, has_tap=0, amp_en=1, mc32=0, t0=0)
        yield mk_ee(tid=4, v312=0, n12=0x802, has_tap=0, amp_en=1, mc32=1, t0=0)
        yield mk_ee(tid=4, v312=0, n12=0x802, has_tap=0, amp_en=0, mc32=1, t0=0x02000000)
        yield mk_ee(tid=4, v312=0, n12=0x802, v324=0)
        yield mk_ee(tid=4, v312=0, n12=2)
        yield mk_ee(tid=4, v312=0, n12=0x802, mesh=1, mroot=0, eb28=0x10000, mtop=0, m_w4=0x00004000)
        yield mk_ee(tid=4, v312=1, is_ap=1, n12=0x802, mesh=1, mroot=1, eb28=0x10000, mtop=1, m_w4=0x01000000, m_b0=0x20, m_b1=12, m_b8=1, m_bcast=0, m_pay=4)
        yield mk_ee(tid=4, v312=1, is_ap=1, n12=0x802, mesh=1, mroot=1, eb28=0x10000, mtop=0, m_w4=0x01000000, m_b0=0x00, m_b1=10, m_b8=1, m_bcast=0, m_pay=4)
        yield mk_ee(tid=4, v312=0, is_ap=0, n12=0x802, mesh=1, mroot=1, eb28=0x10000, mtop=0, m_w4=0x01000000, m_b0=0x20, m_b1=10, m_b8=0, m_bcast=1, m_pay=5)
        yield mk_ee(tid=4, v312=0, is_ap=0, n12=0x802, mesh=1, mroot=1, eb28=0x10000, mtop=0, m_w4=0x01000000, m_b0=0x00, m_b1=10, m_b8=0, m_bcast=0, m_pay=4)
        yield mk_ee(tid=4, v312=0, is_ap=0, n12=0x802, mesh=1, mroot=1, eb28=0x10000, mtop=0, m_w4=0x01000000, m_b0=0x00, m_b1=7, m_b8=1, m_bcast=0, m_pay=4)
        yield mk_ee(tid=4, v312=0, is_ap=0, n12=0x802, mesh=1, mroot=1, eb28=0x10000, mtop=0, m_w4=0x00800000, m_b0=0x00, m_b1=10, m_b8=0, m_bcast=0, m_pay=4)
        yield mk_ee(tid=4, v312=0, is_ap=0, n12=0x802, mesh=1, mroot=1, eb28=0x10000, mtop=0, m_w4=0x00800000, m_b0=0x00, m_b1=7, m_b8=0, m_bcast=0, m_pay=4)
        yield mk_ee(tid=4, v312=0, is_ap=0, n12=0x802, mesh=1, mroot=1, eb28=0x10000, mtop=0, m_w4=0x00000000)
        yield mk_ee(tid=4, v312=0, is_ap=0, n12=0x802, mesh=1, mroot=1, eb28=0)
        # Distinct frame bytes, EtherTypes, sequence counters and descriptor words (tx-path-fix).
        n142v = [(0x10 * k + 1) & 0xff if k % 7 == 0 else 0 for k in range(28)]
        yield mk_ee(tid=1, n12=2, pat=0x11, eth=b"\x88\x8e", seqv=0x1235, t16=0xa5a5a5a5, t20=0x5a5a5a5a,
                    v164=16, n36=1, t0=4, n142v=n142v)
        yield mk_ee(tid=2, n12=2, pat=0x23, eth=b"\x86\xdd", seqv=0x0ff7, t16=0x12345678, t20=0x0f0f0f0f,
                    v164=16, n36=1, t0=4, n142v=[0] * 28)
        yield mk_ee(tid=7, v312=1, is_sta=0, is_ap=1, n12=3, pat=0x37, eth=b"\x08\x06", seqv=0x0abc,
                    t16=0xffffffff, t20=0, v164=16, n36=0, enc_ret=key)
        yield mk_ee(tid=6, v312=1, is_sta=0, is_ap=1, da0=0x33, n12=2, pat=0x41, eth=b"\x88\xb5", seqv=0x7001)
        yield mk_ee(tid=0, v312=0, n12=0, pat=0x55, eth=b"\x81\x00", seqv=0x0101, t16=0x00000f00)
        yield mk_ee(tid=4, v312=0, n12=0x802, has_tap=1, tap44=4, n612=0x10, pat=0x61, eth=b"\x88\x8e",
                    seqv=0x2468, d0=0x87654321, n142v=[0x80 if k % 7 == 0 else 0 for k in range(28)])
        yield mk_ee(tid=5, v312=0, n12=0x802, has_tap=1, tap44=4, n612=0x20, pat=0x73, d0=0x00fff123, seqv=0x1)
        yield mk_ee(tid=4, v312=0, n12=0x802, has_tap=1, tap44=4, n612=0xef, pat=0x7f, d0=0x12abc321)
        yield mk_ee(tid=4, v312=0, n12=0x802, has_tap=1, tap44=0x10, amp_en=1, mc32=1, pat=0x85)
        yield mk_ee(tid=4, v312=0, n12=0x802, has_tap=1, tap44=0x02, amp_en=1, mc32=1, pat=0x91)
        yield mk_ee(tid=4, v312=0, n12=0x802, has_tap=1, tap44=0x01, amp_en=1, mc32=1, pat=0x9b)
        yield mk_ee(tid=4, v312=0, n12=0x803, v164=0x10, n36=0, t0=0, has_tap=1, tap44=4, n612=0x10, pat=0xa7)
        # Mask and byte-placement probes: g_ic+116 as a word, eb+28 bit 0, tx flag bit 0, node flag bit 0.
        M = dict(tid=4, n12=0x802, eb28=0x10000, mroot=1, ic120=0)
        yield mk_ee(v312=0, mesh=0x01000000, ic112=0, mtop=0, m_w4=0x01000000, m_b1=10, m_b8=1, m_pay=4, **M)
        yield mk_ee(v312=0, mesh=1, mtop=0, m_w4=0x01000000, m_b1=10, m_b8=1, m_pay=4, **M)
        yield mk_ee(tid=4, v312=0, n12=0x802, mesh=1, mroot=1, eb28=0x00001, ic120=0, m_w4=0x01000000, m_b1=10, m_pay=4)
        yield mk_ee(tid=4, v312=0, n12=0x802, t0=1, v164=16, n36=1, has_tap=1, tap44=4, n612=0x10, pat=0xb3)
        yield mk_ee(tid=4, v312=0, n12=2, t0=0x8000, has_tap=1, tap44=4, pat=0xc1)
        yield mk_ee(tid=4, v312=0, n12=1, v164=16, n36=0, pat=0xc7, k0=0x02, cipv=5)
        yield mk_ee(tid=4, v312=0, n12=1, v164=0, n36=0, pat=0xcd)
        yield mk_ee(tid=4, v312=0, n12=1, v164=1, n36=0, pat=0xd3)
        yield mk_ee(tid=4, v312=1, is_sta=0, is_ap=1, n12=0x803, v164=16, pat=0xd9, k0=0x02, cipv=0xd)
        yield mk_ee(tid=4, v312=0, n12=0x3, v164=0, has_tap=1, tap44=4, n612=0x10, pat=0xdf)
        yield mk_ee(tid=4, v312=0, n12=0x802, mesh=1, mroot=0, ic120=0, has_tap=1, tap44=4, n612=0x10, pat=0xf1)
        yield mk_ee(tid=4, v312=0, n12=0x802, mesh=0x01000000, ic112=0, mroot=0, has_tap=1, tap44=4, n612=0x10, pat=0xf7)
        # eb+28 is rewritten with the sequence number before the mesh-tail test reads it: odd seq, bit 16 clear.
        yield mk_ee(tid=4, v312=0, n12=0x802, mesh=1, mroot=1, eb28=0, seqv=1, m_w4=0x01000000, m_b1=10, m_b8=1, m_pay=4)
        yield mk_ee(tid=4, v312=0, n12=0x802, v324=1, has_tap=1, tap44=4, n612=0x10, pat=0xe5)
        yield mk_ee(tid=5, v312=0, n12=0x802, has_tap=1, tap44=4, n612=0x20, pat=0xeb, mlen=61)
        # Mesh tail: special-frame test, header-length bounds, topology word (33-byte header).
        T = dict(tid=4, n12=0x802, mesh=1, mroot=1, eb28=0x10000)
        yield mk_ee(v312=1, is_ap=1, m_w4=0x01000000, m_b0=0, m_b1=10, m_b8=0, m_pay=5, **T)
        yield mk_ee(v312=0, m_w4=0x01000000, m_b0=0, m_b1=10, m_b8=0, m_pay=5, **T)
        yield mk_ee(v312=0, m_w4=0x01000000, m_b0=0x20, m_b1=7, m_pay=5,
                    m_dst=b"\xff\xff\xff\xff\xff\x00", **T)
        yield mk_ee(v312=0, m_w4=0x01000000, m_b0=0x20, m_b1=7, m_b8=1, m_pay=5, **T)
        yield mk_ee(v312=0, m_w4=0x01000000, m_b0=0x01, m_b1=10, m_b8=1, m_pay=5, **T)
        yield mk_ee(v312=0, mtop=1, m_w4=0x01000000, m_b0=0, m_b1=10, m_b8=1, m_pay=4, **T)
        yield mk_ee(v312=0, mtop=1, m_w4=0x01000000, m_b0=0, m_b1=9, m_b8=1, m_pay=4, **T)
        yield mk_ee(v312=0, mtop=0, m_w4=0x01000000, m_b0=0, m_b1=8, m_b8=1, m_pay=4, **T)
        yield mk_ee(v312=0, mtop=1, m_w4=0x00800000, m_b0=0, m_b1=9, m_b8=1, m_pay=4, **T)
        yield mk_ee(v312=0, m_w4=0x01000001, m_b0=0x20, m_b1=7, m_b8=1, m_pay=5, **T)
        yield mk_ee(v312=0, m_w4=0x01004000, m_b0=0x20, m_b1=10, m_b8=1, m_pay=4, **T)
        yield mk_ee(v312=0, m_w4=0x00000001, m_b0=0, m_b1=10, m_b8=1, m_pay=4, **T)
        # pp-round3: the crypto_encap stub prepends a security header of sec_hdr bytes (opt-in
        # ENCAP_HDR_TAG), so mesh_extra is nonzero and the mesh header is found at
        # hdr_len + 8 + mesh_extra past the moved buffer, with eb+0x20 = mesh_extra.
        # Node flags 0x803: connected (bit 0), so the privacy VAP calls crypto_encap.
        K = dict(T, n12=0x803)
        for h, kw in ((8, dict(m_w4=0x01000000, m_b0=0x20, m_b1=12, m_b8=1, m_pay=4, mtop=1)),
                      (8, dict(m_w4=0x01000000, m_b0=0, m_b1=10, m_b8=1, m_pay=4)),
                      (4, dict(m_w4=0x01000000, m_b0=0, m_b1=10, m_b8=0, m_pay=5)),
                      (8, dict(m_w4=0x00800000, m_b0=0, m_b1=9, m_b8=1, m_pay=4, mtop=1)),
                      (18, dict(m_w4=0x01000000, m_b0=0x20, m_b1=7, m_b8=1, m_pay=5)),
                      (8, dict(m_w4=0x01004000, m_b0=0x20, m_b1=10, m_b8=1, m_pay=4))):
            yield mk_ee(v312=1, is_ap=1, sec_hdr=h, **kw, **K)
        yield mk_ee(v312=0, sec_hdr=8, m_w4=0x01000000, m_b1=10, m_b8=1, m_pay=4, **K)
        yield mk_ee(v312=1, is_ap=1, sec_hdr=8, pat=0x5b, m_w4=0x01000000, m_b1=10, m_b8=1, m_pay=4, **K)
        # Key returned but mesh off: the header grows the frame, mesh_extra stays 0.
        yield mk_ee(tid=4, v312=1, is_ap=1, n12=0x803, sec_hdr=8, pat=0x2d)
        # Mesh on, no key: the stub stays inert and mesh_extra is 0.
        yield mk_ee(v312=1, is_ap=1, sec_hdr=8, enc_ret=0, m_w4=0x01000000, m_b1=10, m_b8=1, m_pay=4, **K)
        return
    if name == "ieee80211_assoc_req_construct":
        ni, vap, owe, ie44, ie52, ie56, ie64, ie100, vnd, wapi, eb, desc = (
            arena + 0x1000, arena + 0x1400, arena + 0x1800, arena + 0x1900, arena + 0x1920,
            arena + 0x1940, arena + 0x1960, arena + 0x1980, arena + 0x19a0, arena + 0x19c0,
            arena + 0x1a00, arena + 0x1a40,
        )
        mesh_f = arena + 0x3b00
        def mk_ar(a1=0, nvs1045=0, nvs863=0, ic509=0, ic508=0, owe_match=0, cap=0, v341=5,
                  h44=0, h52=0, h56=0, h64=0, h100=0, mesh=0, mps=0, h148=0, v148_4=0,
                  hwapi=0, wapi8=0, ret_eb=eb, slen=4, v324=0, n12=0, ht_c=0, bmi=0, ka=0,
                  is_wpa=0, v164=0, mnvs8=0, extra=()):
            return case((ni, a1), [
                (ni, pack("<I", vap)), (ni + 4, b"\x11\x22\x33\x44\x55\x66"), (ni + 12, pack("<I", n12)),
                (vap + 164, pack("<I", v164)), (vap + 324, pack("<I", v324)), (vap + 341, bytes([v341])),
                (nvs + 4, pack("<I", slen) + b"SSID"), (nvs + 154, pack("<H", 3)),
                (nvs + 863, bytes([nvs863])), (nvs + 1045, bytes([nvs1045])),
                (arena + 0x84c, pack("<I", arena + 0x1b00)), (arena + 0x1b08, pack("<I", mnvs8)),
                (owe, pack("<I", 3) + b"OWE"), (owe + 72, b"\x11\x22\x33\x44\x55\x66" if owe_match else b"\x99" * 6),
                (ic + 44, pack("<I", ie44 if h44 else 0)), (ie44, pack("<H", 6)),
                (ic + 52, pack("<I", ie52 if h52 else 0)), (ie52, pack("<HBB", 8, 0xdd, 4) + b"\xaa" * 4),
                (ic + 56, pack("<I", ie56 if h56 else 0)), (ie56, pack("<HBB", 8, 0x30, 4) + b"\xbb" * 4),
                (ic + 64, pack("<I", ie64 if h64 else 0)), (ie64, pack("<H", 8)),
                (ic + 100, pack("<I", ie100 if h100 else 0)), (ie100, pack("<H", 8)),
                (ic + 116, pack("<I", mesh)), (arena + 0x3be8, pack("<I", mps)),
                (ic + 148, pack("<I", vnd if h148 else 0)), (vnd + 4, pack("<IB", v148_4, 4)),
                (ic + 508, bytes([ic508, ic509])),
                (ic + 628, pack("<I", wapi if hwapi else 0)), (wapi + 8, pack("<I", w27.CALLBACK_ADDRS["wpa_cb_3"] if wapi8 else 0)),
                (mesh_f + 60, pack("<IIII", w27.CALLBACK_ADDRS["mesh_cb_3"], 0, 0, w27.CALLBACK_ADDRS["mesh_cb_6"])),
                (eb + 4, pack("<I", desc)), (desc + 4, pack("<I", arena + 0x2a00)),
                (w27.RET_MAP["sta_get_owe_data"], pack("<I", owe)),
                (w27.RET_MAP["ieee80211_getcapinfo"], pack("<I", cap)),
                (w27.RET_MAP["ieee80211_getmgtframe"], pack("<I", ret_eb)),
                (w27.RET_MAP["ieee80211_is_ht_cipher"], pack("<I", ht_c)),
                (w27.RET_MAP["sta_is_bss_max_idle_enabled"], pack("<I", bmi)),
                (w27.RET_MAP["ic_get_keep_alive_time"], pack("<I", ka)),
                (w27.RET_MAP["esp_wifi_sta_prof_is_wpa_internal"], pack("<I", is_wpa)),
                (w27.RET_MAP["wpa_cb_3"], pack("<I", 8)),
                *extra,
            ])
        yield mk_ar(ret_eb=0, v341=5)
        yield mk_ar(a1=32, nvs1045=1, nvs863=0, ic509=15, owe_match=1, cap=0x100, v341=8, h44=1, h52=1, h56=1, h100=1, mesh=1, mps=1, h148=1, v148_4=1, hwapi=1, wapi8=1, v324=0x10080000, n12=0xc2, ht_c=1, bmi=1, ka=2000000, is_wpa=1, v164=0x2000)
        yield mk_ar(nvs1045=1, nvs863=1, ic509=15, ic508=7, v341=10, h52=1, h56=1, h64=1, mesh=1, mps=0, h148=1, v148_4=0, hwapi=1, wapi8=0, slen=0, v324=0x80000, n12=0x40, ht_c=0, bmi=1, ka=500000, is_wpa=1, v164=0x2000, mnvs8=2)
        yield mk_ar(nvs1045=1, nvs863=0, ic509=15, owe_match=0, h56=0, h64=1, mnvs8=1, v324=0x10080000, n12=0)
        yield mk_ar(nvs1045=0, ic509=15, ic508=7, h56=1, hwapi=0)
        yield mk_ar(nvs1045=1, nvs863=0, ic509=11, h56=1, hwapi=1, wapi8=1)
        yield mk_ar(ic509=18, h56=1, h64=1, is_wpa=1, h52=0)
        yield mk_ar(ic509=19, h56=1, ic508=0)
        yield mk_ar(ic509=4, h56=1)
        yield mk_ar(ic509=1, h56=1)
        # tx-path-fix: every mode byte (509) with the stored ie56 and no override, so the
        # 0xfffe984f bitmap and the <=16 / <=18 bounds are checked bit by bit.
        for m in [x for x in range(21) if x not in (1, 4, 19)]:
            yield mk_ar(ic509=m, h56=1)
        # The 628 hook: mode 509 in 11..12 or byte 508 == 7, with 507 cleared so a
        # misread of the neighbouring byte differs.
        for m in (10, 11, 12, 13):
            yield mk_ar(ic509=m, hwapi=1, wapi8=1)
        for b in (6, 7, 8):
            yield mk_ar(ic508=b, ic509=0, hwapi=1, wapi8=1, extra=((ic + 507, b"\x07" if b != 7 else b"\x00"),))
        # BSS max idle at the one-second boundary (stored period and the >= test).
        yield mk_ar(bmi=1, ka=1000000)
        yield mk_ar(bmi=1, ka=999999)
        # Rate counts either side of 8 (capacity in the getmgtframe call).
        yield mk_ar(v341=7)
        yield mk_ar(v341=9)
        # OWE SSID: the 1045 flag alone, neighbours set the other way, and a MAC that
        # differs only in its sixth byte.
        yield mk_ar(nvs1045=1, ic509=15, owe_match=1, extra=((nvs + 1044, b"\x00"), (nvs + 1046, b"\x00")))
        yield mk_ar(nvs1045=0, ic509=15, owe_match=1, extra=((nvs + 1044, b"\x01"), (nvs + 1046, b"\x01")))
        yield mk_ar(nvs1045=1, ic509=15, extra=((owe + 72, b"\x11\x22\x33\x44\x55\x77"),))
        # Capability bit 0 only (not spectrum management); a one-byte SSID.
        yield mk_ar(cap=1)
        yield mk_ar(slen=1)
        # HT capability: flags_ht bit 0 only, and node flags with only bit 0 or bit 7.
        yield mk_ar(v324=1, n12=0xc0, ht_c=1)
        yield mk_ar(v324=0x10080000, n12=1, ht_c=1)
        yield mk_ar(v324=0x10080000, n12=0x80, ht_c=1)
        # WME info: vap flag clear / bit 0 only, node flag bit 0 only.
        yield mk_ar(v164=0, n12=2)
        yield mk_ar(v164=1, n12=2)
        yield mk_ar(v164=0x2000, n12=1)
        # Body length exactly equal to the capacity (200): retail returns the frame.
        yield mk_ar(hwapi=1, wapi8=1, ic508=7, extra=(
            (w27.RET_MAP["ieee80211_vnd_lora_ie_size"], pack("<I", 0)),
            (w27.RET_MAP["ieee80211_vnd_ie_size.part.0"], pack("<I", 0)),
            (w27.RET_MAP["wpa_cb_3"], pack("<I", 166))))
        return
    return FALLTHROUGH
