/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*cca_chan_perm_fn)(uint32_t);

uint32_t r_lld_cca_chan_perm(uint32_t value)
{
    cca_chan_perm_fn fn = (cca_chan_perm_fn)r_ip_funcs_p[599];
    uint32_t high = fn(value >> 8);

    /* Reload the table and slot after the first call. */
    fn = (cca_chan_perm_fn)r_ip_funcs_p[599];
    uint32_t low = fn(value & UINT32_C(0xff));

    return ((high << 8) | low) & UINT32_C(0xffff);
}
