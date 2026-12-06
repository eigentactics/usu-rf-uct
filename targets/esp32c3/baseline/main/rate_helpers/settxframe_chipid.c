/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t settxframe_chipid(void *frame, uint32_t value, uint32_t chipid)
{
    uintptr_t addr = (uintptr_t)frame;
    volatile uint32_t *word0 = (volatile uint32_t *)(addr - 32u);
    volatile uint32_t *word1 = (volatile uint32_t *)(addr - 28u);

    *word0 = value;
    uint32_t old = *word1;
    *word1 = (old & UINT32_C(0xffff0000)) | (chipid & UINT32_C(0xffff));

    return (uint32_t)addr;
}
