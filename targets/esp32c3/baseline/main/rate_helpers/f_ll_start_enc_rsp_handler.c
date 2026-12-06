/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;

typedef uint32_t (*llc_query_fn)(uint32_t, uint32_t);
typedef void (*llc_continue_fn)(uint32_t, uint32_t, uint32_t);

uint32_t f_ll_start_enc_rsp_handler(uint32_t link_id)
{
    llc_query_fn query = (llc_query_fn)r_ip_funcs_p[1656u / 4u];
    const uint8_t *slot = llc_env + (link_id << 2);
    uint32_t env_addr = (uint32_t)slot[0]
                      | ((uint32_t)slot[1] << 8)
                      | ((uint32_t)slot[2] << 16)
                      | ((uint32_t)slot[3] << 24);
    const uint8_t *env = (const uint8_t *)(uintptr_t)env_addr;
    uint32_t flag = env[66] & 1u;

    if (query(link_id, 1u - flag) != 3u)
        return 36u;

    /* Reload the table after the query, which may change it. */
    void **table = r_ip_funcs_p;
    if (flag != 0u)
        ((llc_continue_fn)table[1428u / 4u])(link_id, 8u, 0u);
    else
        ((llc_continue_fn)table[1436u / 4u])(link_id, 16u, 0u);

    return 0u;
}
