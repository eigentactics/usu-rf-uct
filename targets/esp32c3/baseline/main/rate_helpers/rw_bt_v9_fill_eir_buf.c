/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t eir_payload[20];

typedef uint32_t alias_u32 __attribute__((__may_alias__));

uint32_t rw_bt_v9_fill_eir_buf(uint32_t address)
{
    for (uint32_t offset = 0; offset < 20; offset += 4) {
        uint32_t word =
            *(const volatile alias_u32 *)(const void *)(eir_payload + offset);
        *(volatile alias_u32 *)(uintptr_t)(address + offset) = word;
    }

    return address;
}
