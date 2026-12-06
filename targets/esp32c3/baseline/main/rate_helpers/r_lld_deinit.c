/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t r_lld_deinit(uint32_t mode)
{
    if (mode != 2u)
        return mode;

    ((void (*)(uint32_t))r_ip_funcs_p[213])(mode);
    return ((uint32_t (*)(uint32_t))r_ip_funcs_p[125])(0u);
}
