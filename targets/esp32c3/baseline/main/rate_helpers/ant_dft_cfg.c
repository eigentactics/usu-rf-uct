/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t ant_dft_cfg(uint32_t cfg)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x11cu);
    uint32_t value = *reg;

    value = (value & ~UINT32_C(0x800)) | ((cfg & UINT32_C(1)) << 11);
    *reg = value;
    return value;
}
