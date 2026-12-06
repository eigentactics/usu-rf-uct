/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef int (*hci_cmd_handler_t)(const void *, uint16_t, uint32_t, uint32_t);

extern int hci_unknown_hci_cmd_handler(const void *, uint16_t, uint32_t, uint32_t);
extern int hci_vendor_ble_update_duplicate_exceptional_list_cmd_handler(
    const void *, uint16_t, uint32_t, uint32_t);
extern uint32_t ble_cmd_handler_register(uint16_t, hci_cmd_handler_t);

uint32_t advFilter_stack_enableDupExcListVsCmd(uint32_t enable)
{
    return ble_cmd_handler_register(
        0xFD08u,
        enable != 0
            ? hci_vendor_ble_update_duplicate_exceptional_list_cmd_handler
            : hci_unknown_hci_cmd_handler);
}
