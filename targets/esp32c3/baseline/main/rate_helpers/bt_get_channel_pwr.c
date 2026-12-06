/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t bt_get_channel_pwr(void)
{
    uint32_t low = *(volatile uint32_t *)(uintptr_t)0x600110b0u & 0xffu;
    return (low ^ 0x80u) - 0x80u;
}
