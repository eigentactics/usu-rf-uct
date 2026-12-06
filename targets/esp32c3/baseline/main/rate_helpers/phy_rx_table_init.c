/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"
extern void rom_phy_reg_init(void);

typedef void (*rx_table_entry_fn)(uint32_t, uint32_t, uint8_t);
typedef uint32_t (*rx_table_finish_fn)(void);

uint32_t phy_rx_table_init(void)
{
    PHY_PARAM_BYTES[502] = 79;
    PHY_PARAM_BYTES[501] = 79;

    for (uint32_t i = 0; i < 79; ++i) {
        rx_table_entry_fn set_entry = (rx_table_entry_fn)g_phyFuns->write_gain_mem;
        set_entry(0x00010080u, 0x40200000u, (uint8_t)i);
    }

    rom_phy_reg_init();
    return ((rx_table_finish_fn)g_phyFuns->enable_agc)();
}
