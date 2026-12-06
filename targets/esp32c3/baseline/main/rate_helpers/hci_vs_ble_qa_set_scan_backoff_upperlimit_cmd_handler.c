/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t ble_ll_scan_upperlimit_setting(uint16_t upper_limit);

typedef void *(*msg_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef void (*msg_send_fn)(void *);

uint32_t hci_vs_ble_qa_set_scan_backoff_upperlimit_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg2;

    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    uint8_t *response = alloc(0x1101, (uint16_t)arg3, 0xfd13, 2);

    const uint8_t *params = (const uint8_t *)(uintptr_t)arg1;
    uint8_t high = params[1];
    uint8_t low = params[0];
    uint16_t upper_limit = (uint16_t)(((uint16_t)high << 8) | low);

    response[0] = ble_ll_scan_upperlimit_setting(upper_limit);
    response[1] = (uint8_t)arg0;

    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[35];
    send(response);
    return 0;
}
