/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

typedef uint32_t (*get_state_fn)(uint32_t, uint32_t);
typedef uint32_t (*continue_proc_fn)(uint32_t, uint32_t, uint32_t);

uint32_t r_llc_ll_start_enc_rsp_ack_handler(uint32_t link_id)
{
    uint32_t state = ((get_state_fn)r_ip_funcs_p[1656u / 4u])(link_id, 1u);

    if (state != 3u)
        return state;

    return ((continue_proc_fn)r_ip_funcs_p[1436u / 4u])(link_id, 17u, 0u);
}
