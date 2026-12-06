/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint16_t ble_ll_scan_upperlimit_getting(void);

typedef void *(*msg_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*msg_send_fn)(void *);

uint32_t hci_vs_ble_qa_get_scan_backoff_upperlimit_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg1;
    (void)arg2;

    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    void *msg = alloc(0x1101u, arg3, 0xfd13u, 4u);
    volatile uint8_t *payload = msg;

    payload[1] = (uint8_t)arg0;
    payload[0] = 0;

    uint16_t upper_limit = ble_ll_scan_upperlimit_getting();
    void **ip_funcs = r_ip_funcs_p;
    payload[2] = (uint8_t)upper_limit;
    msg_send_fn send = (msg_send_fn)ip_funcs[35];
    payload[3] = (uint8_t)(upper_limit >> 8);

    send(msg);
    return 0;
}
