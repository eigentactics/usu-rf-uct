/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef uint32_t (*llm_hci_handler_fn)(uint32_t, uint32_t);

struct llm_hci_command_entry {
    uint16_t opcode;
    uint16_t padding;
    llm_hci_handler_fn handler;
};

extern const struct llm_hci_command_entry *llm_hci_command_handler_tab;

uint32_t r_llm_hci_command_handler(uint32_t unused0, uint32_t parameter,
                                   uint32_t unused2, uint32_t opcode)
{
    (void)unused0;
    (void)unused2;

    const struct llm_hci_command_entry *entry = llm_hci_command_handler_tab;
    const struct llm_hci_command_entry *end = entry + 76;

    for (; entry != end; ++entry) {
        if ((uint32_t)entry->opcode == opcode) {
            llm_hci_handler_fn handler = entry->handler;
            return handler ? handler(parameter, opcode) : 0;
        }
    }

    return 0;
}
