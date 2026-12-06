/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t r_emi_deinit(void)
{
    ((void (*)(void))r_plf_funcs_p[41])();
    return ((uint32_t (*)(void))r_plf_funcs_p[43])();
}
