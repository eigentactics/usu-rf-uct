/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern uint32_t r_llc_pref_param_compute(uint32_t, void *);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef uint32_t (*ip_slot_498_fn)(uint32_t, void *);
typedef uint32_t (*ip_slot_416_fn)(void *);

uint32_t r_llc_pref_param_compute_eco(uint32_t arg, void *params)
{
    unsigned char *p = params;

    if ((*(volatile alias_u32 *)(p + 44) & UINT32_C(0x00ffff00)) != 0) {
        ip_slot_498_fn check = (ip_slot_498_fn)r_ip_funcs_p[498];

        if (check(arg, params) <= 1 &&
            *(volatile alias_u16 *)(p + 22) != UINT16_MAX) {
            ip_slot_416_fn compute = (ip_slot_416_fn)r_ip_funcs_p[416];
            uint32_t result = compute(params);

            if (result == 2) {
                *(volatile alias_u16 *)(p + 42) =
                    *(volatile alias_u16 *)(p + 22);
                *(volatile alias_u16 *)(p + 40) =
                    *(volatile alias_u16 *)(p + 8);
                return result;
            }
        }
    }

    return r_llc_pref_param_compute(arg, params);
}
