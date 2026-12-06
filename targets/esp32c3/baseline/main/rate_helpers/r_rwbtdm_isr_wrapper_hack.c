/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t r_rwbtdm_isr_wrapper_hack(void)
{
    ((void (*)(void))r_plf_funcs_p[34])();
    return ((uint32_t (*)(uint32_t))r_plf_funcs_p[11])(0u);
}
