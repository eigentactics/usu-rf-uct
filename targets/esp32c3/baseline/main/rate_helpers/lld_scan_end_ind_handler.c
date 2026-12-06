/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t lld_scan_end_ind_handler(void)
{
    typedef void (*platform_assert_fn)(int, const char *, int);
    platform_assert_fn call_assert = (platform_assert_fn)r_plf_funcs_p[2];

    /* The original .LC0 string is not available in the supplied data. */
    call_assert(0, "llm_scan.c", 3079);
    return 0;
}
