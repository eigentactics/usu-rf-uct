/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "btdm/placement.h"

extern void **r_ip_funcs_p;

__attribute__((section(C3_BTDM_SECTION(".iram1.11", ".text.r_sch_prog_end_isr_hack"))))
uint32_t r_sch_prog_end_isr_hack(uint32_t arg)
{
    typedef void (*first_fn)(uint32_t);
    typedef uint32_t (*next_fn)(uint32_t);

    ((first_fn)r_ip_funcs_p[575])(arg);
    uint32_t result = ((next_fn)r_ip_funcs_p[577])(arg);
    return ((next_fn)r_ip_funcs_p[576])(result);
}
