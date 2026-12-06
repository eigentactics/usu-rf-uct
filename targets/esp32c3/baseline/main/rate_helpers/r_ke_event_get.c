/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t ke_event_env[];
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t event_word_t __attribute__((__may_alias__));
typedef void (*assert_fn_t)(uint32_t, uint32_t, const char *, uint32_t);
typedef uint32_t (*irq_disable_fn_t)(void);
typedef void (*irq_restore_fn_t)(uint32_t);

uint32_t r_ke_event_get(uint32_t event)
{
    if (event > 14u)
        ((assert_fn_t)r_plf_funcs_p[3])(event, 0u, "ke_event.c", 151u);

    uint32_t irq_state = ((irq_disable_fn_t)r_osi_funcs_p[5])();
    uint32_t result = 0u;

    if (event <= 14u) {
        uint32_t events = *(const volatile event_word_t *)ke_event_env;
        result = (events >> event) & 1u;
    }

    ((irq_restore_fn_t)r_osi_funcs_p[6])(irq_state);
    return result;
}
