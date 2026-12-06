/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t sch_slice_env[];
extern uint8_t sch_slice_params[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef uint32_t (*a0_call_t)(uint32_t);
typedef uint32_t (*assert_call_t)(uint32_t, const char *, uint32_t);

uint32_t r_sch_slice_fg_remove(void *fg)
{
    uint32_t a0 = (uint32_t)(uintptr_t)fg;
    uint32_t bit = UINT32_C(1) << (a0 & UINT32_C(31));

    sch_slice_env[0] = (uint8_t)(sch_slice_env[0] & ~bit);

    if (a0 == 2) {
        *(alias_u32 *)(sch_slice_env + 4) = UINT32_MAX;
    } else {
        a0 = ((assert_call_t)r_plf_funcs_p[8 / 4])(0, "sch_slice.c", 475);
    }

    /* Carry the RV32 a0 value through the indirect calls and return paths. */
    a0 = ((a0_call_t)r_ip_funcs_p[1820 / 4])(a0);
    if (*(const alias_u32 *)sch_slice_params == UINT32_MAX) {
        a0 = ((a0_call_t)r_plf_funcs_p[240 / 4])(a0);
        if (((const uint8_t *)(uintptr_t)a0)[35] != 0) {
            return ((a0_call_t)r_ip_funcs_p[1068 / 4])(a0);
        }
    }

    return a0;
}
