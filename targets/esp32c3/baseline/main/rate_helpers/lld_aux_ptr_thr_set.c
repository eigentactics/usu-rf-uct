/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t lld_aux_ptr_thr_set(uint32_t first, uint32_t second)
{
    if (first > UINT32_C(0xFF0) || second > UINT32_C(0xFF0))
        return UINT32_C(18);

    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)UINT32_C(0x60031120);

    if (first != 0) {
        uint32_t value = *reg;
        *reg = (value & UINT32_C(0x00FFFFFF)) | ((first >> 4) << 24);
    }

    if (second != 0) {
        uint32_t value = *reg;
        *reg = (value & UINT32_C(0xFF00FFFF)) | ((second >> 4) << 16);
    }

    return 0;
}
