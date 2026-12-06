/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_lld_env;

uint32_t lld_phy_coded_500k_get(void)
{
    return ((const unsigned char *)p_lld_env)[218];
}
