/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_slice_env[];
extern void **r_ip_funcs_p;

uint32_t r_sch_slice_bg_add(uint32_t index)
{
    volatile uint8_t *flags = sch_slice_env;
    uint32_t value = (uint32_t)*flags | (UINT32_C(1) << (index & 31u));
    *flags = (uint8_t)value;

    /* The RV32 table entry at byte offset 1820 receives the full value. */
    uint32_t (*callback)(uint32_t) =
        (uint32_t (*)(uint32_t))r_ip_funcs_p[455];

    return callback(value);
}
