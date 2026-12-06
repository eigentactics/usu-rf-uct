/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t r_btdm_task_post_hack(uint32_t task, uint32_t arg1,
                               uint32_t arg2, uint32_t arg3)
{
    typedef uint32_t (*post_fn)(uint32_t, uint32_t, uint32_t,
                                uint32_t, uint32_t);

    if (task > 13u)
        return UINT32_MAX;

    post_fn post = (post_fn)r_plf_funcs_p[65]; /* Byte offset 260 on ILP32. */
    return post((uint8_t)task, 0u, arg1, arg2, arg3);
}
