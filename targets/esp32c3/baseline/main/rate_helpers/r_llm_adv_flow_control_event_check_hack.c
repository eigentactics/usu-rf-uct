/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *r_vs_funcs_p;

uint32_t r_llm_adv_flow_control_event_check_hack(void)
{
    typedef uint32_t (*event_check_fn)(void);
    register uint32_t incoming_a0 __asm__("a0");
    event_check_fn check;

    /* The null callback path returns without writing a0. */
    __asm__ volatile (
        "lui %[check], %%hi(r_vs_funcs_p)\n\t"
        "lw %[check], %%lo(r_vs_funcs_p)(%[check])\n\t"
        "lw %[check], 0(%[check])"
        : [check] "=&r" (check), "=&r" (incoming_a0)
        :
        : "memory"
    );

    if (check != 0)
        return check();

    return incoming_a0;
}
