/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_event_env[];
extern void **r_plf_funcs_p;

typedef void (*event_assert_fn)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint32_t __attribute__((__may_alias__)) event_word_t;

uint32_t r_ke_event_callback_set(uint32_t event, uint32_t callback)
{
    if (event > 14u || callback == 0u) {
        ((event_assert_fn)r_plf_funcs_p[3])(event, callback, "ke_event.c", 98u);
        if (event > 14u)
            return 3u;
    }

    *(event_word_t *)(ke_event_env + 4u * (event + 1u)) = callback;
    return 0u;
}
