/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t llc_loc_llcp_rsp_to_handler(uint32_t msgid, uint32_t param,
                                   uint32_t src_id)
{
    typedef void (*callback_t)(uint32_t, uint32_t, uint32_t);
    callback_t callback = (callback_t)r_ip_funcs_p[1372u / 4u];

    (void)msgid;
    (void)param;
    callback(src_id >> 8, 34u, 1u);
    return 0u;
}
