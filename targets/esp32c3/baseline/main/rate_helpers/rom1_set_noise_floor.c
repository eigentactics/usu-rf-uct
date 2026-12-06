/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

/* The original leaves a0 unchanged: return the incoming a0. */
uint32_t rom1_set_noise_floor(uint32_t incoming_a0)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + UINT32_C(0x134));

    uint32_t value = *reg;
    *reg = (value & UINT32_C(0xfffff00f)) | UINT32_C(0x00000a60);

    return incoming_a0;
}
