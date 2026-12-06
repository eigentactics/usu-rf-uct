/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void esp_ble_txpower_lvl_range_get(uint8_t *, uint8_t *);

typedef void *(*msg_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*msg_send_fn)(void *);

uint32_t hci_vs_ble_qa_get_max_txpwr_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg1;
    (void)arg2;

    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    uint8_t *response = alloc(0x1101u, arg3, 0xfd13u, 3u);

    volatile uint8_t *bytes = response;
    bytes[1] = (uint8_t)arg0;
    bytes[0] = 0;

    esp_ble_txpower_lvl_range_get(response + 2, 0);

    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[35];
    send(response);
    return 0;
}
