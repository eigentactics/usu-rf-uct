/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t phy_rx_sense_set(uint32_t sense)
{
    volatile uint32_t *const reg10 = (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x10u);
    volatile uint32_t *const reg14 = (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x14u);
    volatile uint32_t *const reg44 = (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x44u);
    volatile uint32_t *const reg108 = (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x108u);
    const uint32_t shifted = sense << 23;
    uint32_t value;

    value = *reg10;
    *reg10 = (value & 0x007fffffu) | shifted;

    value = *reg14;
    *reg14 = (value & 0x007fffffu) | shifted;

    value = *reg44;
    *reg44 = (value & 0xffffff00u) | sense;

    value = *reg108;
    if (sense == 0u)
        value |= 0x00000200u;
    else
        value &= 0xfffffdffu;
    *reg108 = value;

    return sense;
}
