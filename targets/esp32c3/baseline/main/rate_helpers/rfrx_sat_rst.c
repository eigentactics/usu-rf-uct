/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"

extern void rfrx_sat_rst_part_1(uint32_t) __asm__("rfrx_sat_rst.part.1");

/* The original tail jump forwards the helper's final value in a0. */
extern uint32_t rfrx_sat_rst_part_1_a0(uint32_t) __asm__("rfrx_sat_rst.part.1");

uint32_t rfrx_sat_rst(uint32_t enable)
{
    if (enable != 0)
        return rfrx_sat_rst_part_1_a0(enable);

    volatile uint32_t *const reg68 =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + UINT32_C(0x68));
    volatile uint32_t *const reg5c =
        (volatile uint32_t *)(uintptr_t)(PHY_AGC_BASE + UINT32_C(0x5c));

    *reg68 = UINT32_C(0x404);

    uint32_t value = *reg5c;
    *reg5c = value & UINT32_C(0x2ef7ffff);

    value = *reg5c;
    *reg5c = (value & UINT32_C(0xfff80000)) | UINT32_C(0x400);

    return 0;
}
