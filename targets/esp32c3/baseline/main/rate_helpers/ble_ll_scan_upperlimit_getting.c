/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t ble_ll_scan_upperlimit_getting(void)
{
    return *(const volatile uint32_t *)(uintptr_t)0x60031364u & 0x1ffu;
}
