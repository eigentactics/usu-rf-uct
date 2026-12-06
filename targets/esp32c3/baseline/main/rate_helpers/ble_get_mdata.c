/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t ble_get_mdata(uint32_t a0, uint32_t a1, uint32_t src, uint32_t dst)
{
    (void)a1;

    if (a0 == 0) {
        uint32_t word = *(const volatile alias_u32 *)(uintptr_t)src;
        *(volatile alias_u32 *)(uintptr_t)dst = word;

        word = *(const volatile alias_u32 *)((uintptr_t)src + 4u);
        *(volatile alias_u32 *)((uintptr_t)dst + 4u) = word;
    }

    return a0;
}
