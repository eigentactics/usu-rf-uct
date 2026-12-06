/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t r_btdm_isr(void)
{
    typedef uint32_t (*isr_fn)(void);
    return ((isr_fn)r_ip_funcs_p[75])();
}
