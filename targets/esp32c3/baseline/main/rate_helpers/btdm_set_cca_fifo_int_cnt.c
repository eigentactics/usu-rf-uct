/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t btdm_set_cca_fifo_int_cnt(uint32_t count)
{
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x600110d4u;
    uint32_t value = (*reg & 0xfe1fffffu) | (count << 21);

    *reg = value;
    return value;
}
