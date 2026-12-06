/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern int phy_printf(const char *, ...);

typedef uint32_t (*spur_calc_fn)(uint16_t, uint32_t, uint32_t, uint32_t);
typedef void (*spur_write_fn)(uint32_t, int32_t);

uint32_t set_spur_reg(uint32_t channel)
{
    uint32_t frequency = channel == 14u ? 2484u : 2407u + 5u * channel;

    spur_calc_fn calculate = (spur_calc_fn)g_phyFuns[23];
    uint32_t raw = calculate((uint16_t)frequency, 10u, 40u, 1u);
    int32_t spur = (int32_t)(raw << 10) / 100;

    spur_write_fn write_spur = (spur_write_fn)g_phyFuns[22];
    write_spur(0u, spur);

    return (uint32_t)phy_printf(
        "Spur register set done! Chan frequency = %d \n", (int)frequency);
}
