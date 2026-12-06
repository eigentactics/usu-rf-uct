/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static uint32_t read_adv_byte(uint32_t address)
{
    return *(const volatile uint8_t *)(uintptr_t)address;
}

uint32_t llm_scan_check_mesh_adv_data(uint32_t base, uint32_t limit)
{
    uint32_t length = read_adv_byte(base);
    uint32_t type_address = base + 1u;

    while (length != 0u &&
           (int32_t)(type_address - base) <= (int32_t)limit) {
        uint32_t type = read_adv_byte(type_address);
        uint32_t cursor = type_address + 1u;

        if (type == 0x24u || (uint8_t)(type - 0x29u) <= 2u)
            return 1u;

        if (length == 3u && type == 0x03u) {
            uint32_t high = read_adv_byte(type_address + 2u);
            uint32_t low = read_adv_byte(type_address + 1u);
            uint32_t uuid = (high << 8) | low;

            cursor = type_address + 3u;
            if (uuid == 0x1827u || uuid == 0x1828u || uuid == 0x1859u)
                return 1u;
        }

        type_address = cursor + length;
        length = read_adv_byte(type_address - 1u);
    }

    return 0u;
}
