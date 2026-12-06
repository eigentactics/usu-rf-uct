/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/regs.h"

#include "phy/phy_param.h"
extern void phy_force_rx_gain_trig(void);

typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t ram_iq_est_enable(uint32_t unused, uint32_t window)
{
    volatile uint32_t *const control =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x140u);
    volatile uint32_t *const config =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x144u);
    volatile uint32_t *const status =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + 0x174u);
    volatile uint32_t *const gain =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x8cu);
    volatile alias_u16 *const counter =
        (volatile alias_u16 *)(void *)(PHY_PARAM_BYTES + 838);
    uint32_t value;
    uint16_t count;
    int changed = 0;

    (void)unused;

    value = *control;
    *counter = 0;
    *control = (value & 0xf3ffffffu) | 0x04000000u;

    value = *config;
    *config = (value & 0xffe7ffffu) | 0x00100000u;

    value = *config;
    *config = (value & 0xfffe0003u) | ((window << 2) & 0x0001fffcu);

    *config |= 1u;
    ets_delay_us(1u);
    *config |= 2u;
    phy_force_rx_gain_trig();

    count = *counter;
    while ((*status & 0x00010000u) == 0u) {
        if (((*gain >> 12) & 0x7fu) <= 69u) {
            count = (uint16_t)(count + 1u);
            changed = 1;
        }
    }

    if (changed)
        *counter = count;

    return 69u;
}
