/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t ble_ll_scan_set_perfer_addr(uint32_t);

uint32_t esp_ble_qa_set_scan_perfer_addr(uint32_t addr)
{
    if (addr == 0)
        return 0;

    volatile uint8_t *bytes = (volatile uint8_t *)(uintptr_t)addr;
    for (unsigned i = 0; i < 3; ++i) {
        uint8_t low = bytes[i];
        uint8_t high = bytes[5 - i];
        bytes[5 - i] = low;
        bytes[i] = high;
    }

    return ble_ll_scan_set_perfer_addr(addr);
}
