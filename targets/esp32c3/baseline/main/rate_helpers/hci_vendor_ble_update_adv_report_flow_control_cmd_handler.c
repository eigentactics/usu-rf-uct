/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

extern uint32_t f_hci_vendor_ble_update_adv_report_flow_control_cmd_handler(
    uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t hci_vendor_ble_update_adv_report_flow_control_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    typedef const uint8_t *(*get_config_fn)(void);
    typedef uint8_t *(*alloc_msg_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    typedef void (*send_msg_fn)(void *);

    const uint8_t *config = ((get_config_fn)r_plf_funcs_p[60])();

    if (config[35] != 0) {
        return f_hci_vendor_ble_update_adv_report_flow_control_cmd_handler(
            arg0, arg1, arg2, arg3);
    }

    uint8_t *reply =
        ((alloc_msg_fn)r_modules_funcs_p[50])(0x1101u, arg3, 0xfd0au, 1u);
    reply[0] = 0x0cu;
    ((send_msg_fn)r_ip_funcs_p[35])(reply);

    return 0;
}
