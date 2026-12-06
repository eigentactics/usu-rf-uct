/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t ll_phy_update_ind_handler(void)
{
    typedef void (*assert_fn_t)(uint32_t, uint32_t, const char *, uint32_t);
    assert_fn_t assert_fn = (assert_fn_t)r_plf_funcs_p[3];

    assert_fn(0, 0, "llc_phy_upd.c", 1271);
    return 0;
}
