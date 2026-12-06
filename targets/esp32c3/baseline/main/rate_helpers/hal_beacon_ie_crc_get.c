/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void hal_beacon_ie_crc_get(uint32_t *out)
{
    *out = *(volatile uint32_t *)(uintptr_t)0x600332b0u;
}
