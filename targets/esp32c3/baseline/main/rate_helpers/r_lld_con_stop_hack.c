/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t lld_con_env[];
extern void **r_ip_funcs_p;
extern void **r_osi_funcs_p;

typedef uint32_t env_word_t __attribute__((__may_alias__));
typedef void (*osi_hook_t)(void);
typedef void (*ip_env_hook_t)(uint8_t *, uint32_t);
typedef void (*ip_stop_hook_t)(uint32_t, uint32_t, uint32_t);

uint32_t r_lld_con_stop_hack(uint32_t link_id, uint32_t immediate)
{
    ((osi_hook_t)r_osi_funcs_p[5])();

    uint32_t offset = link_id << 2;
    uintptr_t slot = (uintptr_t)lld_con_env + offset;
    uint8_t *env = (uint8_t *)(uintptr_t)*(const env_word_t *)slot;
    uint32_t result = 12;

    if (env != 0) {
        uint8_t state = env[143];
        result = 0;

        if (state == 1 || (state == 0 && immediate == 0)) {
            env[143] = 2;
        } else if (state == 0) {
            ((ip_env_hook_t)r_ip_funcs_p[430])(env, 0);
            ((ip_stop_hook_t)r_ip_funcs_p[200])(link_id, 1, 22);
        }
    }

    ((osi_hook_t)r_osi_funcs_p[6])();
    return result;
}
