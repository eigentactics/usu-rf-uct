/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/*
 * This symbol must be bound to the original rwble.o .LANCHOR0 address.
 * If the anchor is object-local, export it or provide an alias at the
 * same address when linking this replacement. Do not allocate a new array.
 */
extern const volatile uint32_t ble_isr_err_counters[23]
    __asm__("w59_rwble_LANCHOR0");

uint32_t esp_get_ble_isr_err_counter(uint32_t index)
{
    if (index >= 23u)
        return 0u;

    return ble_isr_err_counters[index];
}
