/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_bt_v9_cs_set_txpwr(uint32_t base, uint32_t txpwr)
{
    volatile uint32_t *reg =
        (volatile uint32_t *)(uintptr_t)(base + UINT32_C(20));
    uint32_t value = *reg;

    *reg = (value & UINT32_C(0xffffff00)) | (txpwr & UINT32_C(0xff));
    return base;
}
