/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* The link must resolve .LANCHOR0 to the original data anchor. If the
 * archive defines it only as a local label, expose it before linking. */
extern const volatile uint8_t ble_log_anchor[16] __asm__("w59_ble_log_async_output_LANCHOR0");

uint8_t *r_ble_log_async_encrypt(uint8_t *buffer, uint32_t length)
{
    uint8_t index = 0;

    /* The RV32 loop truncates the index to eight bits after each increment. */
    while ((uint32_t)index < length) {
        volatile uint8_t *byte = buffer + index;
        uint8_t mask = ble_log_anchor[index & 15u];
        uint8_t value = *byte;

        index = (uint8_t)(index + 1u);
        *byte = (uint8_t)(value ^ mask);
    }

    return buffer;
}
