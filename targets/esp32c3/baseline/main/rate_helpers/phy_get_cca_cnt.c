/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

uint32_t phy_get_cca_cnt(uint32_t output_addr)
{
    volatile uint32_t *const output =
        (volatile uint32_t *)(uintptr_t)output_addr;
    volatile uint32_t *const cca0 =
        (volatile uint32_t *)(uintptr_t)(DR_REG_BB_BASE + UINT32_C(0x5c));
    volatile uint32_t *const cca1 =
        (volatile uint32_t *)(uintptr_t)(DR_REG_BB_BASE + UINT32_C(0x60));

    output[0] = *cca0 & UINT32_C(0x07ffffff);
    output[1] = *cca1 & UINT32_C(0x07ffffff);
    return (*cca0 >> 27) & UINT32_C(1);
}
