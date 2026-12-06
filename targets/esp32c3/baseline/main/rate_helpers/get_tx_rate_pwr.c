/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t get_tx_rate(void);
extern uint8_t phy_param[844];

uint32_t get_tx_rate_pwr(void)
{
    uint32_t rate = get_tx_rate();
    uintptr_t addr = (uintptr_t)0x60006180u
                   + 4u * ((rate >> 3) & 0xffu);
    uint32_t word = *(const volatile uint32_t *)addr;
    uint32_t index = (word >> (4u * (rate & 7u))) & 0x0fu;

    return phy_param[244u + index];
}
