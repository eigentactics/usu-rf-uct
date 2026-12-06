/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_slice_env[];
extern void **r_ip_funcs_p;

uint32_t r_sch_slice_bg_remove(uint32_t index)
{
    uint32_t mask = UINT32_C(1) << (index & UINT32_C(31));
    sch_slice_env[0] = (uint8_t)((uint32_t)sch_slice_env[0] & ~mask);

    typedef uint32_t (*remove_fn)(uint32_t);
    return ((remove_fn)r_ip_funcs_p[1820 / 4])(index);
}
