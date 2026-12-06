/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*ip_query_fn)(uint32_t, uint32_t);
typedef uint32_t (*ip_continue_fn)(uint32_t, uint32_t, uint32_t);

uint32_t r_llc_ll_pause_enc_rsp_ack_handler(uint32_t link_id)
{
    uint32_t result = ((ip_query_fn)r_ip_funcs_p[1656 / 4])(link_id, 0);

    if (result == 3)
        return ((ip_continue_fn)r_ip_funcs_p[1428 / 4])(link_id, 2, 0);

    return result;
}
