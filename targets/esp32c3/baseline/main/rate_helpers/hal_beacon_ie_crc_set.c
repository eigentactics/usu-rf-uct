/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

void hal_beacon_ie_crc_set(uint32_t crc)
{
    *(volatile uint32_t *)(uintptr_t)0x600332b4u = crc;
}
