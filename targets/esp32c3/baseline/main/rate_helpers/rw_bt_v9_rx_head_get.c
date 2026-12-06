/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rw_bt_v9_rx_head_get(uint32_t rx_head, uint32_t type_out,
                              uint32_t length_out, uint32_t flags_out,
                              uint32_t byte_out)
{
    const volatile uint32_t *header =
        (const volatile uint32_t *)(uintptr_t)rx_head;

    *(volatile uint8_t *)(uintptr_t)byte_out = (uint8_t)header[2];
    *(volatile uint32_t *)(uintptr_t)flags_out = (header[1] >> 16) & 3u;
    *(volatile uint32_t *)(uintptr_t)length_out = (header[1] >> 19) & 1023u;
    *(volatile uint32_t *)(uintptr_t)type_out = (header[1] >> 3) & 15u;

    return rx_head;
}
