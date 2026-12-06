/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_per_adv_env[];
extern void **r_osi_funcs_p;
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

uint32_t r_lld_per_adv_data_update(uint32_t index, uint32_t arg1,
                                  uint32_t arg2)
{
    typedef void (*enter_fn)(uint32_t, uint32_t, uint32_t);
    typedef uint32_t (*leave_fn)(uint32_t);
    /* r_ip_funcs_p[181] = r_lld_per_adv_data_set(index, len, data, release, flag): it
       reads a0..a4 (a4 -> s3 picks the final tail call). Retail's a4 at the call is
       the env[83] byte it has just tested, i.e. always 0 on this path. */
    typedef uint32_t (*data_set_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
    typedef uint32_t (*report_fn)(uint32_t, const char *, uint32_t);

    ((enter_fn)r_osi_funcs_p[5])(index, arg1, arg2);

    uintptr_t slot = (uintptr_t)lld_per_adv_env + (index << 2);
    uintptr_t env = *(const volatile alias_u32 *)slot;
    uint32_t a0 = index;

    if (env == 0) {
        a0 = ((report_fn)r_plf_funcs_p[2])(0, "lld_per_adv.c", 1531);
    } else if (*(const volatile uint8_t *)(env + 83) == 0) {
        a0 = ((data_set_fn)r_ip_funcs_p[181])(index, arg1, arg2, 1, 0);
    } else {
        *(volatile alias_u16 *)(env + 38) = (uint16_t)arg1;
        *(volatile alias_u16 *)(env + 36) = (uint16_t)arg2;
    }

    /* The final tail call receives the value left in a0. */
    return ((leave_fn)r_osi_funcs_p[6])(a0);
}
