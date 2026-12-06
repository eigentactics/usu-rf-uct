/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_bt_v9_get_status_et(uint32_t address)
{
    uint32_t word = *(const volatile uint32_t *)(uintptr_t)address;
    return (word >> 3) & UINT32_C(7);
}
