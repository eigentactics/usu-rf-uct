/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

/* Handler symbols are passed by address, not called here. */
typedef void (*ble_cmd_handler_addr_t)(uint32_t, uint32_t, uint32_t, uint32_t);

extern void hci_vendor_ble_qa_test_cmd_handler(uint32_t, uint32_t, uint32_t, uint32_t);
extern void hci_unknown_hci_cmd_handler(uint32_t, uint32_t, uint32_t, uint32_t);
extern void ble_cmd_handler_register(uint16_t opcode,
                                     ble_cmd_handler_addr_t handler);
extern uint32_t btdm_linkbl_filter_init(uint32_t enable);

uint32_t esp_ble_internalTestFeaturesEnable(uint32_t enable)
{
    ble_cmd_handler_register(0xfd13u, enable != 0
        ? hci_vendor_ble_qa_test_cmd_handler
        : hci_unknown_hci_cmd_handler);

    return btdm_linkbl_filter_init(enable);
}
