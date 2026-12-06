/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_v9_set_rxundone(uint32_t address)
{
    volatile uint32_t *word = (volatile uint32_t *)(uintptr_t)address;
    uint32_t value = *word;
    *word = value & UINT32_C(0xffff7fff);
    return address;
}
