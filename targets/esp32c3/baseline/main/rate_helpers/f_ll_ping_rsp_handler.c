/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t f_ll_ping_rsp_handler(uint32_t link_id)
{
    typedef uint32_t (*query_fn)(uint32_t, uint32_t);
    typedef void (*update_fn)(uint32_t, uint32_t, uint32_t);

    query_fn query = (query_fn)r_ip_funcs_p[1656 / 4];

    if (query(link_id, 0) == 8) {
        update_fn update = (update_fn)r_ip_funcs_p[1544 / 4];
        update(link_id, 1, 0);
    }

    return 0;
}
