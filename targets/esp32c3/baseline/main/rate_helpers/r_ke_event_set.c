/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_event_env[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t event_word_t __attribute__((__may_alias__));
typedef uint32_t (*osi_fn_t)(uint32_t);
typedef uint32_t (*assert_fn_t)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_ke_event_set(uint32_t event)
{
    uint32_t a0 = event;

    if (event > 14u)
        a0 = ((assert_fn_t)r_plf_funcs_p[3])(event, 0u, "ke_event.c", 115u);

    a0 = ((osi_fn_t)r_osi_funcs_p[5])(a0);

    if (event <= 14u) {
        volatile event_word_t *pending =
            (volatile event_word_t *)(void *)ke_event_env;
        *pending = *pending | (UINT32_C(1) << event);
    }

    return ((osi_fn_t)r_osi_funcs_p[6])(a0);
}
