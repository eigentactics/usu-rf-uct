/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_rpa_renew_env[];
extern uint8_t rwip_priority[];
extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef uint32_t (*insert_fn)(uint32_t);
typedef uint32_t (*assert_fn)(uint32_t, const char *, uint32_t);

uint32_t r_lld_rpa_renew_evt_canceled_cbk(uint32_t event)
{
    uint32_t line;

    if (*(const alias_u32 *)(const void *)lld_rpa_renew_env != 0u) {
        uint8_t *priority = (uint8_t *)(uintptr_t)event + 22;
        uint8_t old_priority = *priority;
        uint8_t increment = rwip_priority[21];
        void **ip_funcs = r_ip_funcs_p;

        *priority = (uint8_t)(old_priority + increment);
        if (((insert_fn)ip_funcs[428])(event) == 0u)
            return 0u;

        line = 1188u;
    } else {
        line = 1193u;
    }

    return ((assert_fn)r_plf_funcs_p[2])(0u, "lld.c", line);
}
