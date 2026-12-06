/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t s_btdm_state[];

typedef uint32_t state_word_t __attribute__((__may_alias__));

uint32_t btdm_controller_is_enabled(void)
{
    const volatile state_word_t *state =
        (const volatile state_word_t *)(const void *)s_btdm_state;

    return *state == UINT32_C(2);
}
