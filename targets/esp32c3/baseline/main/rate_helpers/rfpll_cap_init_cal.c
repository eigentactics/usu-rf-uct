/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

extern uint32_t rom2_read_pll_cap(void);
extern void rom2_write_pll_cap(uint32_t cap);

typedef void (*phy_write_mask_fn)(uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t, uint32_t);
typedef uint32_t (*phy_read_reg_fn)(uint32_t, uint32_t, uint32_t);

uint32_t rfpll_cap_init_cal(void)
{
    const uint32_t initial_cap = rom2_read_pll_cap();
    ((phy_write_mask_fn)g_phyFuns->i2c_write_mask)(98, 1, 11, 6, 6, 1);

    uint16_t sum = 0;
    uint8_t count = 0;

    for (unsigned pass = 0; pass < 2; ++pass) {
        for (uint32_t i = 0; i < 10; ++i) {
            const uint16_t cap = (uint16_t)(pass == 0
                ? initial_cap - i
                : initial_cap + 1u + i);

            rom2_write_pll_cap(cap);
            ets_delay_us(20);

            const uint32_t status =
                ((phy_read_reg_fn)g_phyFuns->i2c_read)(98, 1, 12);
            if ((status & 0x0cu) == 0) {
                sum = (uint16_t)(sum + cap);
                ++count;
            } else if (count != 0) {
                break;
            }
        }
    }

    const uint32_t final_cap = count != 0
        ? (uint32_t)sum / count
        : initial_cap;

    rom2_write_pll_cap(final_cap);
    ets_delay_us(5);

    return (initial_cap << 16) | final_cap;
}
