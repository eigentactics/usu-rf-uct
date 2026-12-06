# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'wave12', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    sta_vap = arena + 0x1000
    bss = arena + 0x1400
    misc = arena + 0x1800
    # Populate distinct non-zero bytes across g_ic, nvs, misc_nvs, and sta_connected_flag
    # so every offset read/write and +0x1000 mutation is uniquely distinguishable.
    ic_pat = bytes([((i * 37 + 13) & 0xff) or 1 for i in range(700)])
    nvs_pat = bytes([((i * 53 + 7) & 0xff) or 1 for i in range(1400)])
    base = [
        (ic, ic_pat),
        (ic + 16, pack("<I", sta_vap)),
        (sta_vap + 228, pack("<I", bss)),
        (bss + 308, bytes([0x11, 0x22, 0x33, 0x44, 0x55, 0x66])),
        (nvs, nvs_pat),
        (nvs + 159, bytes([2])),
        (arena + 0x84c, pack("<I", misc)),
        (misc, pack("<III", 0x11223344, 0x55667788, 0x99aabbcc)),
    ]
    if name in ("esp_wifi_sta_set_reset_nvs_pmk_internal", "ieee80211_espnow_set_init_flag",
                "esp_wifi_set_sigma_internal"):
        for val in (0, 1, 0x5a):
            yield case((val,), base)
        return
    if name == "esp_wifi_set_wpa2_ent_state_internal":
        for val in (0, 1, 0x12345678):
            yield case((val,), base)
        return
    if name == "ieee80211_set_sta_gtk_index":
        for idx, val in ((0, 1), (2, 3)):
            yield case((idx, val), base)
        return
    if name in ("ieee80211_mt_key_is_mask", "ieee80211_mt_key_set_mask", "ieee80211_mt_key_clear_mask"):
        for idx, bit in ((0, 0), (1, 5), (2, 13)):
            yield case((idx, bit), [*base, (ic + 456 + 4 * idx, pack("<I", 0x00000021))])
        return
    if name == "ieee80211_mt_key_is_mask_zero":
        for idx, val in ((0, 0), (1, 0x40)):
            yield case((idx,), [*base, (ic + 456 + 4 * idx, pack("<I", val))])
        return
    if name == "ieee80211_sta_is_connected":
        for flag in (0, 1, 2):
            yield case((), [(arena + 0x85c, bytes([flag]))])
        return
    if name == "esp_wifi_sta_prof_is_wapi_internal":
        for mode in (0, 10, 11, 12, 13):
            yield case((), [*base, (ic + 509, bytes([mode]))])
        return
    if name == "esp_wifi_get_user_init_flag_internal":
        for flag in (0, 1, 2, 3):
            yield case((), [*base, (ic + 489, bytes([flag]))])
        return
    if name in ("esp_wifi_is_rm_enabled_internal", "esp_wifi_is_btm_enabled_internal",
                "esp_wifi_is_mbo_enabled_internal", "esp_wifi_is_ft_enabled_internal",
                "esp_wifi_sta_is_ap_notify_completed_rsne_internal"):
        # Test both zero and non-zero
        yield case((), [*base, (nvs + 866, bytes([0, 0, 0])), (nvs + 1044, bytes([0])), (ic + 515, bytes([0]))])
        yield case((), [*base, (nvs + 866, bytes([1, 2, 3])), (nvs + 1044, bytes([5])), (ic + 515, bytes([7]))])
        return
    yield case((), base)
    return
    return FALLTHROUGH
