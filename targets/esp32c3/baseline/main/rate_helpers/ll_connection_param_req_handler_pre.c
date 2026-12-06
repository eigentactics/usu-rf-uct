/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;

typedef uint16_t u16_alias_t __attribute__((__may_alias__));
typedef const uint8_t *env_ptr_t __attribute__((__may_alias__));
typedef uint32_t (*ip_callback_t)(uint32_t, void *);
typedef ip_callback_t ip_slot_t __attribute__((__may_alias__));

uint32_t ll_connection_param_req_handler_pre(uint32_t link_id, void *request)
{
    const uint32_t offset = link_id << 2;
    const uint16_t limit =
        *(const u16_alias_t *)((const uint8_t *)request + 2);
    const uint8_t *env = *(const env_ptr_t *)(llc_env + offset);

    if (limit > 10u)
        return 0u;

    const ip_slot_t callback =
        *(const ip_slot_t *)((const uint8_t *)r_ip_funcs_p + 1992);

    /* The indirect call receives the byte offset in a0 and request in a1. */
    if (callback(offset, request) > 1u)
        return 35u;

    if (env[28] == 3u || env[29] == 3u)
        return 35u;

    return 0u;
}
