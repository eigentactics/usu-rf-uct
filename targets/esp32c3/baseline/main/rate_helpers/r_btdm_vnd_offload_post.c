/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t r_btdm_vnd_offload_post(uint32_t id, uint32_t data)
{
    typedef uint32_t (*post_fn_t)(uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t);

    if (id > 1u)
        return UINT32_MAX;

    /* Byte offset 260 is slot 65 on the RV32 ILP32 target. */
    post_fn_t post = (post_fn_t)r_plf_funcs_p[65];
    return post(13u, (uint8_t)id, data, 0u, 1u);
}
