/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_event_env[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t event_word_t __attribute__((__may_alias__));
typedef uint32_t (*osi_call_t)(uint32_t);
typedef uint32_t (*diagnostic_call_t)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_ke_event_clear(uint32_t event)
{
    uint32_t a0 = event;

    if (event > 14u) {
        diagnostic_call_t diagnostic = (diagnostic_call_t)r_plf_funcs_p[3];
        a0 = diagnostic(event, 0u, "ke_event.c", 133u);
    }

    /* The first OSI call receives the current a0; the second receives its result. */
    a0 = ((osi_call_t)r_osi_funcs_p[5])(a0);

    if (event <= 14u) {
        volatile event_word_t *pending = (volatile event_word_t *)(void *)ke_event_env;
        *pending = *pending & ~(UINT32_C(1) << event);
    }

    return ((osi_call_t)r_osi_funcs_p[6])(a0);
}
