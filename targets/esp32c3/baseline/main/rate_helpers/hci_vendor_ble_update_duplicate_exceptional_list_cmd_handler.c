/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

extern uint32_t f_hci_vendor_ble_update_duplicate_exceptional_list_cmd_handler(
    uint32_t, uint32_t, uint32_t, uint32_t);

typedef const uint8_t *(*get_config_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void *(*alloc_msg_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_msg_fn)(void *);

uint32_t hci_vendor_ble_update_duplicate_exceptional_list_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    get_config_fn get_config = (get_config_fn)r_plf_funcs_p[240 / 4];
    const uint8_t *config = get_config(arg0, arg1, arg2, arg3);

    if (config[35] != 0) {
        return f_hci_vendor_ble_update_duplicate_exceptional_list_cmd_handler(
            arg0, arg1, arg2, arg3);
    }

    alloc_msg_fn alloc_msg = (alloc_msg_fn)r_modules_funcs_p[200 / 4];
    volatile uint8_t *msg = alloc_msg(0x1101u, arg3, 0xfd08u, 12u);

    msg[0] = 12;
    uint8_t value = *(const volatile uint8_t *)(uintptr_t)arg1;
    msg[2] = 0;
    msg[1] = value;
    msg[3] = 0;
    msg[4] = 0;
    msg[5] = 0;

    send_msg_fn send_msg = (send_msg_fn)r_ip_funcs_p[140 / 4];
    send_msg((void *)msg);
    return 0;
}
