/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t lld_con_estab_ind_handler(void)
{
    typedef void (*assert_fn_t)(int, const char *, int);

    ((assert_fn_t)r_plf_funcs_p[2])(0, "llc_con_upd.c", 1758);
    return 0;
}
