# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""Fixture cases for family 'nvs', moved verbatim from targets.cases().

Called by targets.cases() only; module globals of targets.py are visible here.
Returns FALLTHROUGH when control reaches the end of the block, so the caller
continues to the generic default exactly as the inline block did."""
import targets as _targets

globals().update({k: v for k, v in vars(_targets).items() if not k.startswith("__")})


def cases(name, arena, nvs, ic, case, params, family, base_only, mesh_base_only):
    if name == "wifi_nvs_validate_ap_num":
        for ap_num in (0, 1, 5, 6, 10, 255):
            yield case((), [(nvs + 158, bytes([ap_num]))])
        return
    if name == "wifi_nvs_validate_lr_info":
        for flag, lr_ap, lr_sta in product((0, 1, 2), (0, 1, 2), (0, 1, 2)):
            yield case((), [(nvs + 1, bytes([flag])), (nvs + 1185, bytes([lr_sta])), (nvs + 1341, bytes([lr_ap]))])
        return
    if name == "wifi_nvs_set_sta_listen_interval":
        for initial, value in product((0, 3, 0xffff), (0, 1, 3, 42, 0xffff)):
            yield case((value,), [(nvs + 154, pack("<H", initial))])
        return
    if name == "wifi_nvs_validate_phymode":
        yield case((), [])
        return
    for selector, interval, low_rate in product((0, 1, 0xffffffff), (0, 42, 0xc105, 0xffff), (0, 1, 255)):
        yield case(() if params == "void" else (selector,), [
            (nvs + 154, pack("<H", interval)), (nvs + 1185, bytes([low_rate])),
            (nvs + 1341, bytes([low_rate ^ 255]))])
    return
    return FALLTHROUGH
