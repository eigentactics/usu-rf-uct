/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t esp_ble_qa_get_scan_rxed_cnt(void);

typedef void *(*msg_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*msg_send_fn)(void *);

uint32_t hci_vs_ble_qa_get_scan_rxed_cnt_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg1;
    (void)arg2;

    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[200 / 4];
    void *msg = alloc(0x1101u, arg3, 0xfd13u, 6u);
    volatile uint8_t *payload = msg;

    payload[1] = (uint8_t)arg0;
    payload[0] = 0;

    uint32_t count = esp_ble_qa_get_scan_rxed_cnt();
    payload[3] = (uint8_t)(count >> 8);
    payload[4] = (uint8_t)(count >> 16);

    void **ip_funcs = r_ip_funcs_p;
    payload[2] = (uint8_t)count;
    msg_send_fn send = (msg_send_fn)ip_funcs[140 / 4];
    payload[5] = (uint8_t)(count >> 24);

    send(msg);
    return 0;
}
