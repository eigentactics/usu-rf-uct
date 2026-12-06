/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char *llc_env[];
extern void r_lld_con_stop_hack(uint32_t link_id, uint32_t stop_arg);
extern uint32_t r_llc_llcp_state_set(uint32_t link_id,
                                    uint32_t procedure, uint32_t state);

uint32_t r_llc_disconnect(uint32_t link_id, uint32_t reason, uint32_t stop_arg)
{
    volatile unsigned char *env = llc_env[link_id];

    if (env[73] != 0)
        return link_id;

    env[70] = (unsigned char)reason;
    env[71] = 0;
    r_lld_con_stop_hack(link_id, stop_arg);
    env[73] = 1;

    return r_llc_llcp_state_set(link_id, 2, 3);
}
