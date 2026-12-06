/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdbool.h>
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void esp_ble_enable_scan_forever(bool enable);

typedef void *(*alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*send_fn)(void *);

uint32_t hci_vs_ble_qa_scan_forever_cmd_handler(uint32_t first,
                                               uint32_t params,
                                               uint32_t unused,
                                               uint32_t fourth)
{
    (void)unused;

    alloc_fn alloc = (alloc_fn)r_modules_funcs_p[50];
    void *message = alloc(0x1101u, fourth, 0xfd13u, 2u);

    esp_ble_enable_scan_forever(*(const uint8_t *)(uintptr_t)params != 0);

    volatile uint8_t *payload = message;
    payload[1] = (uint8_t)first;
    payload[0] = 0;

    send_fn send = (send_fn)r_ip_funcs_p[35];
    send(message);

    return 0;
}
