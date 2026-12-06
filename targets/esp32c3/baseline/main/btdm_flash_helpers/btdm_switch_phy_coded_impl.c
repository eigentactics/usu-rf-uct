/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern unsigned char *p_lld_env;
extern uintptr_t r_ble_log_internal_x1(uintptr_t, uintptr_t);

uintptr_t btdm_switch_phy_coded_impl(uintptr_t arg)
{
    p_lld_env[218] = (unsigned char)arg;
    return r_ble_log_internal_x1((uintptr_t)0x400800cdU, arg);
}
