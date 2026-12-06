/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_bt_rma_configure(uint32_t arg0, uint32_t arg1, uint32_t arg2,
                            uint32_t arg3, uint32_t arg4)
{
    uint32_t shifted_arg0 = arg0 << 3;
    uint32_t config = (arg3 << 1) | arg4 | (arg2 << 2) |
                      shifted_arg0 | (arg1 << 4);

    *(volatile uint32_t *)(uintptr_t)0x60031028u = config;
    return shifted_arg0;
}
