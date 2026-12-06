/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef int32_t (*llc_hci_handler_fn)(uint32_t link_id,
                                      const void *param,
                                      uint32_t opcode);

extern llc_hci_handler_fn r_llc_hci_command_handler_search(uint32_t opcode);
extern uint32_t r_llc_hci_command_handler_pre(uint32_t link_id,
                                              const void *param,
                                              uint32_t opcode);

int32_t r_llc_hci_command_handler_hack(uint32_t unused_a0,
                                       const void *param,
                                       uint32_t unused_a2,
                                       uint32_t opcode)
{
    (void)unused_a0;
    (void)unused_a2;

    llc_hci_handler_fn handler = r_llc_hci_command_handler_search(opcode);
    if (handler == 0)
        return 0;

    uint32_t link_id = *(const unsigned char *)param;
    uint32_t status = r_llc_hci_command_handler_pre(link_id, param, opcode);

    if (status == 0)
        return handler(link_id, param, opcode);

    return status == 1 ? 0 : 2;
}
