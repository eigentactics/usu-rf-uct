/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t phy_get_cca(void)
{
    uint32_t low = *(volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x1cu) & 0xffu;
    return (low ^ 0x80u) - 0x80u;
}
