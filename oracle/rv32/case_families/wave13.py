# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave13', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave13_callbacks as w13
    osi = arena + 0x2000
    lock_val = 0x55aa1234
    osi_base = [
        (arena + 0x840, pack("<I", osi)),
        (arena + 0x844, pack("<I", lock_val)),
        (osi + 84, pack("<I", w13.cb_addr("osi_lock_cb"))),
        (osi + 88, pack("<I", w13.cb_addr("osi_unlock_cb"))),
        (osi + 176, pack("<I", w13.cb_addr("osi_free_cb"))),
        (osi + 228, pack("<I", w13.cb_addr("osi_timer_disarm_cb"))),
        (osi + 232, pack("<I", w13.cb_addr("osi_timer_done_cb"))),
    ]
    if name == "esp_wifi_get_sta_hw_key_idx_internal":
        for keyidx, flags in ((0, 32), (1, 0), (0, 16), (1, 16), (2, 16), (3, 16), (4, 16), (255, 16)):
            yield case((keyidx, flags), [])
        return
    if name == "esp_wifi_get_pmf_config_internal":
        out = arena + 0x1000
        for ifx in (0, 1):
            for a, b in ((0, 0), (0, 2), (3, 0), (1, 1)):
                yield case((out, ifx), [
                    (nvs + 864, bytes([a, b])),
                    (nvs + 1021, bytes([b, a])),
                ])
        return
    if name == "wifi_ap_pmf_enabled":
        ap = arena + 0x1000
        n1 = arena + 0x2400
        n2 = arena + 0x2800
        n3 = arena + 0x2c00
        # ap == NULL
        yield case((), [(ic + 20, pack("<I", 0))])
        # ap != NULL, both PMF flags 0
        yield case((), [(ic + 20, pack("<I", ap)), (nvs + 1021, bytes([0])), (nvs + 1348, bytes([0]))])
        # nvs[1021]=1, max_conn=0
        yield case((), [(ic + 20, pack("<I", ap)), (nvs + 1021, bytes([1])), (nvs + 1014, bytes([0]))])
        # nvs[1021]=1, max_conn=3, slot 1 has [763]=5 (caught by mutant skipping slot 1)
        yield case((), [
            (ic + 20, pack("<I", ap)), (nvs + 1021, bytes([1])), (nvs + 1014, bytes([3])),
            (ap + 240, pack("<III", n1, 0, 0)), (n1 + 763, bytes([5])),
        ])
        # nvs[1021]=0, nvs[1348]=1, max_conn=12, hits a4>10 path, slot 12 has [763]=1
        yield case((), [
            (ic + 20, pack("<I", ap)), (nvs + 1021, bytes([0])), (nvs + 1348, bytes([1])),
            (nvs + 1014, bytes([12])),
            (ap + 240, b"\x00" * 40), (ap + 244, pack("<I", n1)), (n1 + 763, bytes([0])),
            (ap + 560, pack("<II", n2, n3)), (n2 + 763, bytes([0])), (n3 + 763, bytes([1])),
        ])
        # nvs[1021]=1, max_conn=12, all nodes have [763]=0 -> returns 0
        yield case((), [
            (ic + 20, pack("<I", ap)), (nvs + 1021, bytes([1])), (nvs + 1014, bytes([12])),
            (ap + 240, b"\x00" * 40), (ap + 240, pack("<I", n1)), (n1 + 763, bytes([0])),
            (ap + 560, pack("<II", n2, 0)), (n2 + 763, bytes([0])),
        ])
        return
    if name == "esp_wifi_sta_prof_is_wpa_internal":
        for lo, hi in ((0, 0), (0, 2), (0, 3), (0, 4), (5, 4), (0, 6), (0, 7)):
            yield case((), [(ic + 508, bytes([lo, hi]))])
        return
    if name == "esp_wifi_sta_prof_is_wpa2_internal":
        for m in (0, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 255):
            yield case((), [(ic + 509, bytes([m]))])
        return
    if name == "esp_wifi_sta_prof_is_rsn_internal":
        for m in range(0, 21):
            yield case((), [(ic + 509, bytes([m]))])
        return
    if name == "ieee80211_get_key":
        writes = [(ic + 320 + 4 * i, pack("<I", 0x10000 + i)) for i in range(25)]
        for idx in (0, 1, 24, 25, 0xffffffff):
            yield case((idx,), writes)
        return
    if name == "ieee80211_set_key":
        yield case((25, arena + 0x1000), osi_base)
        yield case((0, 0), osi_base)
        yield case((0, arena + 0x1000), [*osi_base, (ic + 320, pack("<I", arena + 0x1000))])
        yield case((0, arena + 0x1000), [*osi_base, (ic + 320, pack("<I", 0))])
        yield case((24, arena + 0x1100), [*osi_base, (ic + 320 + 24 * 4, pack("<I", arena + 0x1000))])
        return
    if name == "esp_wifi_enable_sta_privacy_internal":
        vap = arena + 0x1000
        yield case((), [(ic + 16, pack("<I", 0))])
        yield case((), [(ic + 16, pack("<I", vap)), (vap + 164, pack("<I", 0))])
        yield case((), [(ic + 16, pack("<I", vap)), (vap + 164, pack("<I", 0x100))])
        return
    if name == "esp_wifi_sta_is_running_internal":
        vap = arena + 0x1000
        yield case((), [(ic + 16, pack("<I", 0))])
        for st in (0, 4, 5, 6):
            yield case((), [(ic + 16, pack("<I", vap)), (vap + 152, pack("<I", st))])
        return
    if name in ("esp_wifi_unregister_wpa2_cb_internal", "ieee80211_unregister_wapi_cb",
                "esp_wifi_unregister_wpa_cb_internal"):
        off = {"esp_wifi_unregister_wpa2_cb_internal": 440,
               "ieee80211_unregister_wapi_cb": 628,
               "esp_wifi_unregister_wpa_cb_internal": 436}[name]
        yield case((), [*osi_base, (ic + off, pack("<I", 0))])
        yield case((), [*osi_base, (ic + off, pack("<I", arena + 0x1200))])
        return
    if name == "esp_wifi_get_hostap_private_internal":
        ap = arena + 0x1000
        yield case((), [(ic + 20, pack("<I", 0))])
        yield case((), [(ic + 20, pack("<I", ap)), (ap + 312, pack("<II", 0xdeadbeef, 0x12345678))])
        return
    if name == "esp_wifi_get_spp_attrubute_internal":
        for ifx in (0, 1, 2, 0xffffffff):
            yield case((ifx,), [(ic + 624, pack("<HH", 0x1234, 0x5678))])
        return
    if name == "ieee80211_get_mac_addr_from_frame":
        eb, a4, a5 = arena + 0x1000, arena + 0x1100, arena + 0x1200
        yield case((0,), [])
        for flags in (0, 1, 0x40000, 0xfffbffff):
            yield case((eb,), [
                (eb + 4, pack("<I", a5)), (eb + 44, pack("<I", a4)),
                (a4, pack("<I", flags)), (a5 + 4, pack("<I", arena + 0x1400)),
            ])
        return
    if name == "clear_ic_key":
        yield case((25,), osi_base)
        yield case((0,), [*osi_base, (ic + 320, pack("<I", 0))])
        yield case((24,), [*osi_base, (ic + 320 + 24 * 4, pack("<I", arena + 0x1000))])
        return
    if name == "esp_wifi_get_appie_internal":
        writes = [(ic + 40 + 4 * i, pack("<I", 0x20000 + i)) for i in range(11)]
        for idx in (0, 5, 10, 11, 0xffffffff):
            yield case((idx,), writes)
        return
    if name == "esp_wifi_disarm_sta_connection_timer_internal":
        yield case((), [*osi_base, (ic + 16, pack("<I", 0))])
        yield case((), [*osi_base, (ic + 16, pack("<I", arena + 0x1000))])
        return
    if name == "esp_wifi_sta_get_mgmt_group_cipher":
        for c in (0, 8, 9, 10, 11, 12, 13, 14, 15, 255):
            yield case((), [(ic + 518, bytes([c]))])
        return
    if name == "esp_wifi_is_wpa3_compatible_mode_enabled":
        for ifx in (0, 1, 2):
            for a, b, c in ((0, 0, 0), (1, 0, 0), (0, 1, 1), (0, 0, 2)):
                yield case((ifx,), [(nvs + 1348, bytes([a])), (nvs + 1192, bytes([b])), (nvs + 864, bytes([c]))])
        return
    return
    return FALLTHROUGH
