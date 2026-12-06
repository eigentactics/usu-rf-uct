/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_rxundone(uint32_t addr)
{
    volatile uint32_t *word = (volatile uint32_t *)(uintptr_t)addr;
    uint32_t value = *word;
    *word = value & UINT32_C(0xffff7fff);
    return addr;
}
