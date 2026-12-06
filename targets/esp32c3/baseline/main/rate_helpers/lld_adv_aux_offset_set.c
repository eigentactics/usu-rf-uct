/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t lld_adv_aux_offset_set(uint32_t offset)
{
    typedef void *(*get_config_fn)(uint32_t);
    get_config_fn get_config = (get_config_fn)r_ip_funcs_p[581];
    void *config = get_config(offset);

    if (offset != UINT32_MAX && (offset > 4080u || (offset - 1u) <= 298u))
        return 18u;

    *(uint32_t *)((unsigned char *)config + 28u) = offset;
    return 0u;
}
