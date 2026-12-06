/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_env[];

typedef uint32_t timer_word __attribute__((__may_alias__));

uint32_t r_ke_timer_adjust_all(uint32_t adjustment)
{
    uint32_t node = *(const volatile timer_word *)(ke_env + 16);

    while (node != 0) {
        volatile timer_word *deadline =
            (volatile timer_word *)((uintptr_t)node + 8u);

        *deadline = *deadline + adjustment;
        node = *(const volatile timer_word *)(uintptr_t)node;
    }

    return adjustment;
}
