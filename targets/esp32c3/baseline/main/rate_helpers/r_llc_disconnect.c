/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;

uint32_t r_llc_disconnect(uint32_t link_id, uint32_t reason, uint32_t arg)
{
    typedef void (*stop_fn)(uint32_t, uint32_t);
    typedef uint32_t (*set_state_fn)(uint32_t, uint32_t, uint32_t);

    uint8_t *env;
    uint32_t offset = link_id << 2;
    memcpy(&env, llc_env + offset, sizeof env);

    if (env[73] != 0)
        return link_id;

    void **funcs = r_ip_funcs_p;
    env[70] = (uint8_t)reason;
    env[71] = 0;
    ((stop_fn)funcs[948 / 4])(link_id, arg);

    env[73] = 1;
    return ((set_state_fn)r_ip_funcs_p[1636 / 4])(link_id, 2, 3);
}
