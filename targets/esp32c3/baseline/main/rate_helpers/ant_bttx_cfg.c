/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t ant_bttx_cfg(uint32_t cfg)
{
    volatile uint32_t *const reg_b4 =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + UINT32_C(0xb4));
    volatile uint32_t *const reg_b8 =
        (volatile uint32_t *)(uintptr_t)(DR_REG_FE_BASE + UINT32_C(0xb8));

    uint32_t value = *reg_b4;
    *reg_b4 = (value & UINT32_C(0x00ffffff)) | (cfg << 24);

    value = *reg_b8;
    *reg_b8 = (value & UINT32_C(0xffffff00)) | cfg;

    return cfg;
}
