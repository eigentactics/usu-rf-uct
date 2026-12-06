/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llc_env[];
extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

typedef uint32_t llc_env_word_t __attribute__((__may_alias__));
typedef void (*llc_set_state_fn)(uint32_t, uint32_t, uint32_t);
typedef void (*llc_set_task_state_fn)(uint32_t, uint32_t);
typedef uint32_t (*llc_notify_fn)(uint32_t, uint32_t, uint32_t);

uint32_t r_llc_stop(uint32_t link_id)
{
    const uintptr_t env_slot = (uintptr_t)llc_env + (link_id << 2);
    const uint32_t task_id = (link_id << 8) | 1u;

    if (*(const llc_env_word_t *)env_slot != 0u) {
        ((llc_set_state_fn)r_ip_funcs_p[1636 / 4])(link_id, 2u, 3u);
    }

    ((llc_set_task_state_fn)r_modules_funcs_p[340 / 4])(task_id, 255u);
    return ((llc_notify_fn)r_modules_funcs_p[228 / 4])(260u, task_id, task_id);
}
