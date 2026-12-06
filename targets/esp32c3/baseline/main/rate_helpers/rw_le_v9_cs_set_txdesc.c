/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_le_v9_cs_set_txdesc(uint32_t base, uint32_t txdesc)
{
    volatile uint32_t *const word =
        (volatile uint32_t *)(uintptr_t)(base + UINT32_C(28));
    uint32_t old = *word;

    *word = (old & UINT32_C(0xffff8000)) | (txdesc & UINT32_C(0x7fff));
    return base;
}
