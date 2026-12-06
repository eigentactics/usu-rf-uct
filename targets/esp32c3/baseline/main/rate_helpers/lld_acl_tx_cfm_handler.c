/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t lld_acl_tx_cfm_handler(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    typedef void (*confirm_fn)(uint32_t, uint32_t);

    (void)arg0;
    (void)arg1;

    confirm_fn confirm = (confirm_fn)r_ip_funcs_p[1596 / 4];
    confirm(arg2 >> 8, 1u);
    return 0u;
}
