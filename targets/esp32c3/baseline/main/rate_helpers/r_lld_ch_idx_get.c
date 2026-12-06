/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_lld_env;
extern void **r_osi_funcs_p;
extern void **r_plf_funcs_p;

uint32_t r_lld_ch_idx_get(void)
{
    typedef uint32_t (*random_fn_t)(void);
    typedef void (*assert_fn_t)(uint32_t, const char *, uint32_t);

    uint32_t value = (uint8_t)((random_fn_t)r_osi_funcs_p[34])();
    uint32_t count = ((const uint8_t *)p_lld_env)[256];

    if (count == 0) {
        /* The original .LC0 string is not supplied. */
        ((assert_fn_t)r_plf_funcs_p[2])(0, "lld.c", 148);
    }

    /* RV32 REMU returns the dividend when the divisor is zero. */
    uint32_t index = count != 0 ? value % count : value;
    return ((const uint8_t *)p_lld_env)[219 + index];
}
