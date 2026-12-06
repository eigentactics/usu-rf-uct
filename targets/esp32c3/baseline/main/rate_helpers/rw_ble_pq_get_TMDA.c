/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rw_le_v9_get_rxdone(uint32_t, uint32_t, uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t rw_ble_pq_get_TMDA(uint32_t arg, uint32_t src, uint32_t dst)
{
    uint32_t result = rw_le_v9_get_rxdone(arg, src, dst);

    if (result != 0) {
        uint32_t low = *(const volatile alias_u32 *)(uintptr_t)src;
        uint32_t high = *(const volatile alias_u16 *)(uintptr_t)(src + 4u);

        *(volatile alias_u32 *)(uintptr_t)dst = low;
        *(volatile alias_u32 *)(uintptr_t)(dst + 4u) = high;
    }

    return result;
}
