/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t lld_per_adv_rx_end_ind_handler(void)
{
    typedef void (*platform_fn_t)(uint32_t, const char *, uint32_t);
    platform_fn_t callback = (platform_fn_t)r_plf_funcs_p[2];

    /* The contents of .LC0 were not supplied. */
    callback(0u, "llm_scan.c", 0xB6Fu);
    return 0u;
}
