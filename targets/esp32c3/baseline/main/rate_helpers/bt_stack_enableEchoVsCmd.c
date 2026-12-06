/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void (*ble_cmd_handler_address_t)(uint32_t, uint32_t, uint32_t, uint32_t);

extern void hci_unknown_hci_cmd_handler(uint32_t, uint32_t, uint32_t, uint32_t);
extern void hci_dbg_common_echo_cmd_handler(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t ble_cmd_handler_register(uint16_t opcode,
                                         ble_cmd_handler_address_t handler);

uint32_t bt_stack_enableEchoVsCmd(uint32_t enable)
{
    return ble_cmd_handler_register(
        0xFC81u,
        enable != 0u ? hci_dbg_common_echo_cmd_handler
                     : hci_unknown_hci_cmd_handler);
}
