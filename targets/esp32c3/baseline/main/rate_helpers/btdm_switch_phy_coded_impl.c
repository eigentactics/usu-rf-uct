/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *p_lld_env;

uint32_t btdm_switch_phy_coded_impl(uint32_t value)
{
    ((unsigned char *)p_lld_env)[218] = (unsigned char)value;
    return value;
}
