/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct ble_cmd_handler_entry {
    uint16_t opcode;
    uint16_t reserved;
    uint32_t handler;
};

extern struct ble_cmd_handler_entry hci_command_handler_tab_esp_hack[7];

uint32_t ble_cmd_handler_register(uint32_t opcode, uint32_t handler)
{
    for (unsigned int i = 0; i < 7; ++i) {
        if (hci_command_handler_tab_esp_hack[i].opcode == opcode) {
            hci_command_handler_tab_esp_hack[i].handler = handler;
            break;
        }
    }

    return opcode;
}
