/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t ll_channel_map_ind_handler(void)
{
    typedef void (*platform_callback_t)(uint32_t, uint32_t,
                                       const char *, uint32_t);

    platform_callback_t callback = (platform_callback_t)r_plf_funcs_p[3];
    callback(0, 0, "llc_chmap_upd.c", 461);
    return 0;
}
