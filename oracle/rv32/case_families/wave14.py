# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave14', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    import wave14_callbacks as w14
    osi = arena + 0x2000
    osi_base = [
        (arena + 0x840, pack("<I", osi)),
        (osi + 372, pack("<I", w14.cb_addr("osi_zalloc_cb"))),
    ]
    if name == "esp_wifi_del_key_internal":
        for ret in (0, 1, -1):
            yield case((1, arena + 0x1000, 2), [(w14.DEL_KEY_RET, pack("<i", ret))])
        return
    if name == "esp_wifi_get_key_internal":
        for ret in (0, 1):
            yield case((arena + 0x1000, arena + 0x1100, arena + 0x1200,
                        arena + 0x1300, 1, 7, 0x42),
                       [(w14.GET_KEY_RET, pack("<i", ret))])
        return
    if name == "esp_wifi_set_wps_start_flag_internal":
        for v, ret in ((0, 0), (1, 1)):
            yield case((v,), [(w14.WPS_FLAG_RET, pack("<i", ret))])
        return
    if name == "esp_wifi_unset_appie_internal":
        for t, ret in ((0, 0), (5, -1)):
            yield case((t,), [(w14.SET_APPIE_RET, pack("<i", ret))])
        return
    if name == "esp_wifi_auth_done_internal":
        yield case((), [])
        return
    if name == "esp_wifi_register_eapol_txdonecb_internal":
        yield case((0,), [])
        yield case((0x42001234,), [])
        return
    if name == "esp_wifi_get_macaddr_internal":
        for ret in (0, 1, 2):
            yield case((1, arena + 0x1000), [(w14.GET_MAC_RET, pack("<i", ret))])
        return
    if name == "esp_wifi_register_tx_cb_internal":
        yield case((0x42001234, 3), [])
        return
    if name == "esp_wifi_ap_set_group_mgmt_cipher_internal":
        for mapped in (0, 6, 10, 11):
            yield case((9,), [(w14.CIPHER_MAP_RET, pack("<I", mapped))])
        return
    if name == "ieee80211_get_ptk":
        node = arena + 0x1000
        yield case((arena + 0x1800,), [(w14.NODE_SEARCH_RET, pack("<I", 0))])
        yield case((arena + 0x1800,), [(w14.NODE_SEARCH_RET, pack("<I", node)), (node + 308, bytes([0x3c, 0x77]))])
        return
    if name in ("esp_wifi_register_wpa2_cb_internal", "ieee80211_register_wapi_cb", "esp_wifi_register_wpa_cb_internal"):
        yield case((0,), [])
        yield case((arena + 0x1200,), [])
        return
    if name == "wifi_init_key":
        yield case((arena + 0x1000,), [(arena + 0x1000, bytes([0x5a]) * 180)])
        return
    if name == "wifi_sta_connect_internal_process":
        for r in (0, 1, 2, 4, 5):
            yield case((arena + 0x1000,), [(w14.HANDOFF_RET, pack("<i", r))])
        return
    if name == "esp_wifi_ap_is_sta_sae_reauth_node":
        node = arena + 0x1000
        yield case((0,), [])
        yield case((arena + 0x1800,), [(w14.NODE_SEARCH_RET, pack("<I", 0))])
        for b14, b15 in ((0xff, 0), (0, 1), (0, 2), (0, 3)):
            yield case((arena + 0x1800,), [(w14.NODE_SEARCH_RET, pack("<I", node)), (node + 14, bytes([b14, b15]))])
        return
    if name == "esp_wifi_sta_update_ap_info_internal":
        for f in (0, 1, 2):
            yield case((), [(ic + 533, bytes([f]))])
        return
    if name == "esp_wifi_enable_sae_pk_only_mode_internal":
        yield case((), [(nvs + 1046, bytes([0]))])
        yield case((), [(nvs + 1046, bytes([1]))])
        return
    if name == "esp_wifi_deauthenticate_internal":
        vap = arena + 0x1000
        yield case((7,), [(ic + 16, pack("<I", vap)), (vap + 152, pack("<I", 0)), (vap + 320, bytes([5]))])
        for st in (0, 1, 2, 3, 5, 6):
            yield case((7,), [(ic + 16, pack("<I", vap)), (vap + 152, pack("<I", 1)), (vap + 320, bytes([st]))])
        return
    if name == "esp_wifi_sta_notify_dpp_config_set_internal":
        yield case((0,), [])
        yield case((1,), [])
        return
    if name == "esp_wifi_sta_connect_internal":
        yield case((arena + 0x1000,), [(w14.WIFI_INIT_RET, pack("<I", 0))])
        yield case((0,), [(w14.WIFI_INIT_RET, pack("<I", 1))])
        yield case((arena + 0x1000,), [(w14.WIFI_INIT_RET, pack("<I", 1)), (w14.IPC_RET, pack("<i", 0))])
        yield case((arena + 0x1000,), [(w14.WIFI_INIT_RET, pack("<I", 1)), (w14.IPC_RET, pack("<i", -1))])
        return
    if name == "esp_wifi_set_key_internal":
        for pmf, spp, ret in ((0, 0, 0), (1, 2, 1), (0, 1, -1)):
            yield case((1, 2, 3, arena + 0x1000, 5, 6, 7), [
                (ic + 516, pack("<H", pmf)),
                (w14.GET_SPP_RET, pack("<I", spp)),
                (w14.SET_KEY_RET, pack("<i", ret)),
            ])
        return
    if name == "esp_wifi_get_config_sae_pwe_h2e_internal":
        for ifx in (0, 1, 2):
            yield case((ifx,), [(nvs + 1047, bytes([0x11, 0x22])), (nvs + 1196, bytes([0x33]))])
        return
    if name == "ieee80211_get_spp":
        vap, bss, node = arena + 0x1000, arena + 0x1400, arena + 0x1800
        yield case((0, 0), [(ic + 16, pack("<I", 0))])
        yield case((0, 0), [(ic + 16, pack("<I", vap)), (vap + 228, pack("<I", 0))])
        yield case((0, 0), [(ic + 16, pack("<I", vap)), (vap + 228, pack("<I", bss)), (bss + 758, bytes([0xaa, 0xbb]))])
        yield case((1, arena + 0x1c00), [(w14.NODE_SEARCH_RET, pack("<I", 0))])
        yield case((1, arena + 0x1c00), [(w14.NODE_SEARCH_RET, pack("<I", node)), (node + 758, bytes([0x12, 0x34]))])
        return
    if name == "esp_wifi_sta_disable_owe_trans_internal":
        yield case((), [(nvs + 1046, bytes([0])), (nvs + 8, b"TestSSID\x00")])
        yield case((), [(nvs + 1046, bytes([1])), (nvs + 8, b"TestSSID\x00")])
        return
    if name == "esp_wifi_ap_notify_node_sae_auth_done":
        buf = arena + 0x1400
        yield case((0,), osi_base)
        yield case((arena + 0x1000,), [*osi_base, (w14.ZALLOC_RET, pack("<I", 0))])
        yield case((arena + 0x1000,), [*osi_base, (w14.ZALLOC_RET, pack("<I", buf)), (w14.IOCTL_RET, pack("<i", 0))])
        yield case((arena + 0x1000,), [*osi_base, (w14.ZALLOC_RET, pack("<I", buf)), (w14.IOCTL_RET, pack("<i", 1))])
        return
    if name == "ieee80211_set_gtk":
        node = arena + 0x1000
        yield case((arena + 0x1800, 0x42), [(w14.NODE_SEARCH_RET, pack("<I", 0))])
        yield case((arena + 0x1800, 0x42), [(w14.NODE_SEARCH_RET, pack("<I", node)), (node + 309, bytes([0]))])
        return
    if name == "esp_wifi_internal_supplicant_header_md5_check":
        s_int = arena + 0x1000
        s_ok = arena + 0x1100
        s_bad = arena + 0x1200
        base_md5 = [
            (arena + 0x860, pack("<I", s_int)),
            (s_int, b"d07625f\x00"),
            (s_ok, b"d07625f\x00"),
            (s_bad, b"0000000\x00"),
        ]
        yield case((0,), base_md5)
        yield case((s_ok,), base_md5)
        yield case((s_bad,), base_md5)
        return
    if name in ("esp_wifi_set_wps_type_internal", "esp_wifi_set_wps_status_internal"):
        buf = arena + 0x1400
        yield case((3,), [*osi_base, (w14.WIFI_INIT_RET, pack("<I", 0))])
        yield case((3,), [*osi_base, (w14.WIFI_INIT_RET, pack("<I", 1)), (w14.ZALLOC_RET, pack("<I", 0))])
        yield case((3,), [*osi_base, (w14.WIFI_INIT_RET, pack("<I", 1)), (w14.ZALLOC_RET, pack("<I", buf)), (w14.IOCTL_RET, pack("<i", 0))])
        yield case((7,), [*osi_base, (w14.WIFI_INIT_RET, pack("<I", 1)), (w14.ZALLOC_RET, pack("<I", buf)), (w14.IOCTL_RET, pack("<i", -1))])
        return
    return
    return FALLTHROUGH
