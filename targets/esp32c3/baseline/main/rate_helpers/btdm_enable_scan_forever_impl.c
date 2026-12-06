/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_scan_forever[];

uint32_t btdm_enable_scan_forever_impl(uint32_t enabled)
{
    g_scan_forever[0] = (uint8_t)enabled;
    return enabled;
}
