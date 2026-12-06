/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

void hal_mac_fill_hwtxop(void *txop, uint32_t index, uint32_t slot)
{
    const unsigned char *src = txop;
    const uint32_t address = UINT32_C(0x6003437c)
                           + index * UINT32_C(60)
                           - (slot - UINT32_C(1)) * UINT32_C(4);
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)address;
    const uint32_t low_mask = UINT32_C(0x000fffff);
    uint32_t word;
    uint16_t first, second;

    uint32_t old = *reg;
    memcpy(&word, src + 4, sizeof word);
    *reg = (old & UINT32_C(0xfff00000)) | (word & low_mask);

    memcpy(&first, src + 20, sizeof first);
    memcpy(&second, src + 22, sizeof second);
    old = *reg;
    *reg = (old & low_mask) | (((uint32_t)first + (uint32_t)second) << 20);
}
