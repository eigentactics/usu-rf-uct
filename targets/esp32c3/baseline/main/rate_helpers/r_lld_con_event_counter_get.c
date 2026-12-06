/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_osi_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) con_env_word_t;
typedef uint16_t __attribute__((__may_alias__)) con_counter_halfword_t;

/* The two indirect calls enter with the supplied value in RV32 register a0. */
typedef void (*osi_call_t)(uint32_t);

uint32_t r_lld_con_event_counter_get(uint32_t link_id)
{
    const uint32_t slot_offset = link_id << 2;
    ((osi_call_t)r_osi_funcs_p[5])(link_id);

    const uintptr_t slot = (uintptr_t)lld_con_env + slot_offset;
    const uint32_t env = *(const volatile con_env_word_t *)slot;
    uint32_t counter = 0;

    if (env != 0) {
        counter = *(const volatile con_counter_halfword_t *)
            ((uintptr_t)env + 124u);
    }

    ((osi_call_t)r_osi_funcs_p[6])(counter);
    return counter;
}
