/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

struct llc_hci_command_entry {
    uint16_t opcode;
    uint16_t reserved;
    uint32_t handler;
};

/* The original table must be link-visible as .LANCHOR2. */
extern const volatile struct llc_hci_command_entry llc_hci_command_table[19]
    __asm__("w59_llc_hci_LANCHOR2");

uint32_t r_llc_hci_command_handler_search(uint32_t opcode)
{
    for (unsigned int i = 0; i < 19; ++i) {
        if (llc_hci_command_table[i].opcode == opcode)
            return llc_hci_command_table[i].handler;
    }

    return 0;
}
