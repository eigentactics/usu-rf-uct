/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

extern uint32_t phy_get_noise_floor(void);

uint32_t phy_get_rssi(void)
{
    uint32_t noise = phy_get_noise_floor();
    uint32_t reg = *(volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + UINT32_C(0x6c));

    /* The shift's sign-fill bits are discarded by the 16-bit truncation. */
    uint32_t low = ((noise >> 2) + ((reg >> 8) & 0xffu)) & 0xffffu;

    return (low ^ 0x8000u) - 0x8000u;
}
