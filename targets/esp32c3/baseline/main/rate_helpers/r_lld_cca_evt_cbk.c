/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t (*cca_event_fn)(uint32_t, uint32_t);
typedef uint32_t (*cca_platform_fn)(uint32_t, uint32_t, const char *, uint32_t);

uint32_t r_lld_cca_evt_cbk(uint32_t arg, uint32_t event)
{
    switch (event) {
    case 0:
        return ((cca_event_fn)r_ip_funcs_p[627])(arg, event);
    case 1:
        return ((cca_event_fn)r_ip_funcs_p[628])(arg, event);
    default:
        return ((cca_platform_fn)r_plf_funcs_p[3])(arg, event, "lld_cca.c", 817u);
    }
}
