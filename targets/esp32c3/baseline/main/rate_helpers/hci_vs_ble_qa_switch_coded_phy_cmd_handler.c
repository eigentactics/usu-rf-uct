/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void esp_ble_switch_phy_coded(bool enable);

typedef void *(*msg_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*msg_send_fn)(void *);

uint32_t hci_vs_ble_qa_switch_coded_phy_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg2;

    msg_alloc_fn alloc_msg = (msg_alloc_fn)r_modules_funcs_p[50];
    void *msg = alloc_msg(0x1101u, arg3, 0xfd13u, 2u);
    volatile uint8_t *payload = msg;

    esp_ble_switch_phy_coded(*(const uint8_t *)(uintptr_t)arg1 != 0);

    payload[1] = (uint8_t)arg0;
    payload[0] = 0;

    msg_send_fn send_msg = (msg_send_fn)r_ip_funcs_p[35];
    send_msg(msg);
    return 0;
}
