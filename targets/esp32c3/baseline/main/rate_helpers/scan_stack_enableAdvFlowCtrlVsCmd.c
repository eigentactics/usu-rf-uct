/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

typedef void (*ble_callback_t)(void);
typedef void (*ble_cmd_handler_t)(uint32_t, uint32_t, uint32_t, uint32_t);

extern void *r_vs_funcs_p;

extern uint32_t ble_cmd_handler_register(uint16_t opcode, ble_cmd_handler_t handler);
extern void hci_vendor_ble_init_adv_flow_control_cmd_handler(uint32_t, uint32_t, uint32_t, uint32_t);
extern void hci_vendor_ble_update_adv_report_flow_control_cmd_handler(uint32_t, uint32_t, uint32_t, uint32_t);
extern void hci_unknown_hci_cmd_handler(uint32_t, uint32_t, uint32_t, uint32_t);
extern void r_llm_send_adv_lost_event_to_host(void);

uint32_t scan_stack_enableAdvFlowCtrlVsCmd(uint32_t enable)
{
    ble_callback_t *const callback_slot = r_vs_funcs_p;
    ble_callback_t lost_event_callback = 0;
    uint32_t result;

    if (enable != 0) {
        ble_cmd_handler_register(
            0xfd09, hci_vendor_ble_init_adv_flow_control_cmd_handler);
        result = ble_cmd_handler_register(
            0xfd0a, hci_vendor_ble_update_adv_report_flow_control_cmd_handler);
        lost_event_callback = r_llm_send_adv_lost_event_to_host;
    } else {
        ble_cmd_handler_register(0xfd09, hci_unknown_hci_cmd_handler);
        result = ble_cmd_handler_register(0xfd0a, hci_unknown_hci_cmd_handler);
    }

    *callback_slot = lost_event_callback;
    return result;
}
