/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_v9_get_rxdone(uint32_t address)
{
    uint32_t value = *(const volatile uint32_t *)(uintptr_t)address;
    return (value >> 15) & UINT32_C(1);
}
