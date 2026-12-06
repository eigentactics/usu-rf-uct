# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'phy', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    if name == "ieee80211_phy_deinit":
        yield case((), [])
        return
    if name == "ieee80211_phy_mode_show":
        vap = arena + 0x1000
        buf = arena + 0x2000
        for mode, lr in product((0, 1, 2, 3, 4, 5), (0, 1)):
            yield case((vap, buf), [(vap + 50, bytes([mode])), (vap + 650, bytes([lr])), (buf, b"\xaa" * 16)])
        return
    if name == "ieee80211_phy_init":
        vap_sta = arena + 0x1000
        vap_ap = arena + 0x1400
        ret_slot = arena + 0x850
        # Cover ret != 0 early return
        yield case((vap_sta, 1, 3), [(ic + 16, pack("<I", vap_sta)), (ret_slot, pack("<i", -1))])
        # Cover ret == 0 across modes (1,2,3,4), bands (1,2), vap==sta vs vap!=sta, nvs lr flags
        for vap, band, mode, lr_sta, lr_ap in product(
                (vap_sta, vap_ap), (1, 2), (1, 2, 3, 4), (0, 1), (0, 1)):
            yield case((vap, band, mode), [
                (ic + 16, pack("<I", vap_sta)),
                (ret_slot, pack("<I", 0)),
                (vap + 164, pack("<I", 0x00002001 if mode == 1 else 0x00000001)),
                (nvs + 1185, bytes([lr_sta])),
                (nvs + 1341, bytes([lr_ap])),
            ])
        # verifier-audit-02 R1: the real ieee80211_setup_ratetable fails only with
        # 257 (ESP_ERR_NO_MEM, `li a0,257` at +0x3e after its 212-byte allocation
        # returns NULL); its other failure (NULL vap, +0x7a) spins forever. phy_init
        # saves a0 at +0x52 and returns it unchanged from the epilogue (+0xdc).
        for vap, band, mode in ((vap_sta, 1, 3), (vap_ap, 2, 1)):
            yield case((vap, band, mode), [(ic + 16, pack("<I", vap_sta)), (ret_slot, pack("<i", 257))])
        return
    return FALLTHROUGH
