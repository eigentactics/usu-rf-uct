/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern volatile uint8_t *volatile ble_log_buffer __asm__("w59_ble_log_LANCHOR2");

uint32_t r_ble_log_set_buf_index_flag(uint32_t index)
{
    volatile uint8_t *buffer = ble_log_buffer;

    if (buffer == 0)
        return index;

    uint32_t mask = UINT32_C(1) << (index & UINT32_C(31));
    uint32_t result = (uint32_t)*buffer | mask;
    *buffer = (uint8_t)result;
    return result;
}
