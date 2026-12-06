/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern uint8_t phy_param[844];
extern uint32_t cfr_set_reg(uint32_t);

typedef uint32_t (*phy_cfg_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

static phy_cfg_fn load_phy_cfg(void)
{
    return (phy_cfg_fn)g_phyFuns[436 / 4];
}

static int signed_low_byte(int value)
{
    int low = (uint8_t)value;
    return low < 128 ? low : low - 256;
}

uint32_t tx_cont_cfg(uint32_t mode)
{
    phy_cfg_fn cfg = load_phy_cfg();
    uint32_t base = phy_param[360];

    if (mode == 1) {
        int adj12 = signed_low_byte((int)base + 9);
        int adj14 = signed_low_byte((int)phy_param[362] + 3);
        uint32_t val14 = (uint8_t)(adj14 > 63 ? 63 : adj14);
        uint32_t val12 = (uint8_t)(adj12 > 63 ? 63 : adj12);

        cfg(103, 1, 14, val14);
        load_phy_cfg()(103, 1, 15, val14);
        load_phy_cfg()(103, 1, 12, val12);
        load_phy_cfg()(103, 1, 13, val12);
    } else if (mode == 2) {
        int adj12 = signed_low_byte((int)base - 10);
        uint32_t val12 = adj12 < 0 ? 0u : (uint32_t)adj12;

        cfg(103, 1, 14, phy_param[362]);
        load_phy_cfg()(103, 1, 15, phy_param[362]);
        load_phy_cfg()(103, 1, 12, val12);
        return load_phy_cfg()(103, 1, 13, val12);
    } else {
        cfg(103, 1, 12, base);
        load_phy_cfg()(103, 1, 13, phy_param[360]);
        load_phy_cfg()(103, 1, 14, phy_param[362]);
        load_phy_cfg()(103, 1, 15, phy_param[362]);
    }

    return cfr_set_reg(316);
}
