/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_modules_funcs_p;
extern void **r_plf_funcs_p;

typedef uint32_t env_word __attribute__((__may_alias__));
typedef uint16_t env_halfword __attribute__((__may_alias__));

typedef const uint8_t *(*platform_fn)(void *, uint32_t, uint32_t);
typedef uint32_t (*timer_clear_fn)(uint32_t, uint32_t);
typedef uint32_t (*timer_set_fn)(uint32_t, uint32_t, uint32_t);

uint32_t r_llc_llcp_trans_timer_set(void *link, uint32_t selector,
                                    uint32_t enable)
{
    const uint32_t link_id = (uint32_t)(uintptr_t)link;
    const uint32_t task_id = (link_id << 8) | UINT32_C(1);
    const uint32_t timer_id = UINT32_C(256) + (selector != 0);

    if (enable == 0) {
        return ((timer_clear_fn)r_modules_funcs_p[184 / 4])(timer_id,
                                                            task_id);
    }

    const uint8_t *config =
        ((platform_fn)r_plf_funcs_p[56 / 4])(link, task_id, enable);
    const uint32_t link_limit = config[13];
    const env_word *slot =
        (const env_word *)(llc_env + (link_id << 2));

    if (link_id < link_limit) {
        const uint8_t *env = (const uint8_t *)(uintptr_t)*slot;
        if (env != 0 && (env[68] & 3u) != 3u) {
            return ((timer_set_fn)r_modules_funcs_p[196 / 4])(
                timer_id, task_id, UINT32_C(4000));
        }
    }

    const uint8_t *env = (const uint8_t *)(uintptr_t)*slot;
    const uint32_t delay = *(const env_halfword *)(env + 18);

    return ((timer_set_fn)r_modules_funcs_p[196 / 4])(timer_id, task_id,
                                                      delay);
}
