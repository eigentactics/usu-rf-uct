/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t phy_chan_filt_set(uint32_t filter, uint32_t mode)
{
    volatile uint32_t *const reg_cd04 = (volatile uint32_t *)(uintptr_t)(DR_REG_NRX_BASE + 0x104u);
    volatile uint32_t *const reg_cd08 = (volatile uint32_t *)(uintptr_t)(DR_REG_NRX_BASE + 0x108u);
    volatile uint32_t *const reg_c074 = (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + 0x74u);
    uint32_t value = *reg_cd04;

    if (filter != 0u) {
        *reg_cd04 = value & 0xefffffffu;
        value = *reg_cd08;
        *reg_cd08 = value & 0xefffffffu;
    } else {
        *reg_cd04 = value | 0x10000000u;
        value = *reg_cd08;
        *reg_cd08 = value | 0x10000000u;
        value = *reg_cd08;
        *reg_cd08 = value & 0xfffffff8u;
        value = *reg_cd04;
        *reg_cd04 = value & 0xfffffff8u;
    }

    value = *reg_c074;
    if (mode != 0u)
        *reg_c074 = value & 0xffffdfffu;
    else
        *reg_c074 = value | 0x00002000u;

    return filter;
}
