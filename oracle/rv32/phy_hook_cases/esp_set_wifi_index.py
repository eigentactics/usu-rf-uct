# SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
# SPDX-License-Identifier: LicenseRef-Palladium-Rule-1.0
"""esp_set_wifi_index(index): forces every Wi-Fi rate's TX power index (phy_param
244..257) to `index`, sets the fixed-gain bytes 367..369 and 373, applies the gain with
ram1_wifi_set_tx_gain(phy_param[498], 0) and prints phy_param 484, 456 (16-bit) and 442
(signed) with the index.  librftest's phy_param lies outside the case arena and was all
zero, so the bytes read (498, 442, 456, 484) never differed from their neighbours.  These
cases set phy_param through an overlay (distinct bytes, 442 negative in one) and pass
power indices 0, 12, 127 and 255."""
from phy_hook_cases import rets
from targets import CaseMemory


def cases(ctx):
    w52, case = ctx["w43"], ctx["case"]
    for k, index in enumerate((0, 12, 127, 255)):
        param = bytearray((0x31 + 7 * i + 3 * k) & 0xff for i in range(844))
        if k == 2:
            param[442] = 0xf0
        args, memory = case((index,), [*ctx["phy_base"], *rets(w52, k)])
        memory = CaseMemory(memory)
        memory.overlay = ((ctx["phy_param"], bytes(param)),)
        yield args, memory
