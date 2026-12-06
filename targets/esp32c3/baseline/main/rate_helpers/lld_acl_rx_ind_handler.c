/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t lld_acl_rx_ind_handler(void)
{
    typedef void (*platform_assert_fn)(const char *, const char *, int);
    platform_assert_fn platform_assert = (platform_assert_fn)r_plf_funcs_p[2];

    platform_assert(NULL, "llc_hci.c", 594);
    return 0;
}
