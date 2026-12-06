/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t r_rf_rssi_convert(uint32_t rssi)
{
    uint32_t low_byte = rssi & UINT32_C(0xff);
    return (low_byte ^ UINT32_C(0x80)) - UINT32_C(0x80);
}
