/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_lld_env;

uint32_t r_lld_ch_assess_data_get(void)
{
    return (uint32_t)(uintptr_t)p_lld_env;
}
