/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void (*ble_cmd_handler_ref)(uint32_t, uint32_t, uint32_t, uint32_t);

extern void hci_unknown_hci_cmd_handler(uint32_t, uint32_t, uint32_t, uint32_t);
extern void hci_vendor_ble_clear_adv_cmd_handler(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t ble_cmd_handler_register(uint16_t opcode,
                                         ble_cmd_handler_ref handler);

uint32_t adv_stack_enableClearLegacyAdvVsCmd(uint32_t enable)
{
    return ble_cmd_handler_register(
        0xfd0c,
        enable ? hci_vendor_ble_clear_adv_cmd_handler
               : hci_unknown_hci_cmd_handler);
}
