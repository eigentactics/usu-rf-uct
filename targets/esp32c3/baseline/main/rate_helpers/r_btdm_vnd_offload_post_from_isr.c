/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

typedef uint32_t (*offload_post_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t r_btdm_vnd_offload_post_from_isr(uint32_t event,
                                         uint32_t arg1,
                                         uint32_t arg2)
{
    if (event > 1u)
        return UINT32_MAX;

    offload_post_fn post = (offload_post_fn)r_plf_funcs_p[66];
    return post(13u, (uint8_t)event, arg1, arg2);
}
