/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

typedef uint32_t (*query_fn)(uint32_t, uint32_t);
typedef void (*action_fn)(uint32_t, uint32_t, uint32_t);

uint32_t f_ll_start_enc_req_handler(uint32_t link_id)
{
    query_fn query = (query_fn)r_ip_funcs_p[1656 / 4];
    uint32_t env_addr = *(const alias_u32 *)(llc_env + (link_id << 2));
    const uint8_t *env = (const uint8_t *)(uintptr_t)env_addr;
    uint32_t flag = *(const alias_u16 *)(env + 66) & 1u;

    if (query(link_id, flag ^ 1u) != 3u)
        return 36u;

    if (flag != 0u) {
        action_fn action = (action_fn)r_ip_funcs_p[1428 / 4];
        action(link_id, 5u, 0u);
    } else {
        action_fn action = (action_fn)r_ip_funcs_p[1436 / 4];
        action(link_id, 19u, 61u);
    }

    return 0u;
}
