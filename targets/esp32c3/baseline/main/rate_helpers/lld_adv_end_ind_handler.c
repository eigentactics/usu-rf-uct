/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t lld_adv_end_ind_handler(void)
{
    typedef void (*assert_callback_t)(uint32_t, const char *, uint32_t);
    assert_callback_t callback = (assert_callback_t)r_plf_funcs_p[2];

    callback(0, "llm_adv.c", 0xD5A);
    return 0;
}
