/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void esp_ble_qa_set_scan_perfer_addr(const void *params);

typedef void *(*message_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef void (*message_send_fn)(void *);

uint32_t hci_vs_ble_qa_set_scan_prefer_addr_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg2;

    message_alloc_fn alloc = (message_alloc_fn)r_modules_funcs_p[50];
    void *event = alloc(0x1101u, (uint16_t)arg3, 0xfd13u, 2u);

    esp_ble_qa_set_scan_perfer_addr((const void *)(uintptr_t)arg1);

    volatile uint8_t *bytes = (volatile uint8_t *)event;
    bytes[1] = (uint8_t)arg0;
    bytes[0] = 0;

    message_send_fn send = (message_send_fn)r_ip_funcs_p[35];
    send(event);
    return 0;
}
