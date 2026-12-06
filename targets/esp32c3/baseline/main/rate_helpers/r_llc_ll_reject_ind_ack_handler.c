/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t r_llc_ll_reject_ind_ack_handler(uint32_t link_id)
{
    typedef uint32_t (*query_fn)(uint32_t, uint32_t);
    typedef uint32_t (*continue_fn)(uint32_t, uint32_t, uint32_t);

    query_fn query = (query_fn)r_ip_funcs_p[1656 / 4];
    uint32_t state = query(link_id, 1u);

    if (state != 3u)
        return state;

    continue_fn resume = (continue_fn)r_ip_funcs_p[1436 / 4];
    return resume(link_id, 18u, 0u);
}
