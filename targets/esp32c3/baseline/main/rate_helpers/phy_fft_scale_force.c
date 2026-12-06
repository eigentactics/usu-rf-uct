/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t phy_fft_scale_force(uint32_t enable, uint32_t scale)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(DR_REG_NRX_BASE);

    uint32_t value = *reg;
    value = (value & UINT32_C(0xf00fffff)) | (scale << 20);
    *reg = value;

    value = *reg;
    value &= UINT32_C(0xfff7ffff);
    *reg = value;

    value = *reg;
    value = (value & UINT32_C(0xfff7ffff))
          | ((enable & UINT32_C(1)) << 19);
    *reg = value;

    return value;
}
