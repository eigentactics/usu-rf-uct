/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t r_btdm_task_post_from_isr_hack(uint32_t task_id)
{
    typedef uint32_t (*post_fn_t)(uint8_t, uint32_t, uint32_t, uint32_t);

    if (task_id > 13u)
        return UINT32_MAX;

    post_fn_t post = (post_fn_t)r_plf_funcs_p[66];
    return post((uint8_t)task_id, 0u, 0u, 1u);
}
