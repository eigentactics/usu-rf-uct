/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t hci_le_con_upd_cmd_pre_handler(uint32_t, uint32_t);
extern uint32_t hci_le_set_data_len_cmd_pre_handler(uint32_t, uint32_t, uint32_t);

uint32_t r_llc_hci_command_handler_pre(uint32_t arg0, uint32_t arg1,
                                      uint32_t opcode)
{
    switch (opcode) {
    case 0x2013u:
        return hci_le_con_upd_cmd_pre_handler(arg1, opcode);
    case 0x2022u:
        return hci_le_set_data_len_cmd_pre_handler(arg0, arg1, opcode);
    default:
        return 0;
    }
}
