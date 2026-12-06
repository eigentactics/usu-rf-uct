/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern uint8_t esp_handler[];

uint32_t r_esp_vendor_hci_command_handler(uint32_t arg0, uint32_t arg1,
                                         uint32_t arg2, uint32_t arg3)
{
    typedef uint32_t (*handler_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    uint32_t table_addr;
    uint16_t count;

    (void)arg0;
    memcpy(&table_addr, esp_handler, sizeof table_addr);
    if (table_addr == 0)
        return 0;

    memcpy(&count, esp_handler + 4, sizeof count);
    for (uint32_t i = 0; i < count; ++i) {
        const uint8_t *entry =
            (const uint8_t *)(uintptr_t)(table_addr + 8u * i);
        uint16_t opcode;
        uint32_t handler_addr;

        memcpy(&opcode, entry, sizeof opcode);
        if ((uint32_t)opcode != arg3)
            continue;

        memcpy(&handler_addr, entry + 4, sizeof handler_addr);
        if (handler_addr == 0)
            return 0;

        return ((handler_fn)(uintptr_t)handler_addr)(arg3, arg1, arg2, arg3);
    }

    return 0;
}
