/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_bt_bb_recorrect_is_dead(void)
{
    const volatile uint32_t *const reg =
        (const volatile uint32_t *)(uintptr_t)0x6001186cU;

    for (unsigned int i = 0; i < 3U; ++i) {
        uint32_t field = (*reg >> 16) & 0x0fU;

        if (field < 6U || field > 8U)
            return 0U;
    }

    return 1U;
}
