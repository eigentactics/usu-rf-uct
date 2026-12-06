/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t r_lld_cca_chan_prn_e(uint32_t value, uint32_t channel_id)
{
    typedef uint32_t (*prn_fn_t)(uint32_t, uint32_t);
    prn_fn_t prn = (prn_fn_t)r_ip_funcs_p[602]; /* Byte offset 0x968 on ILP32. */

    return (prn(value, channel_id) ^ channel_id) & UINT32_C(0xffff);
}
