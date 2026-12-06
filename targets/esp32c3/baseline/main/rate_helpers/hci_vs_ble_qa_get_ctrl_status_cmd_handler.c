/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint32_t esp_ble_controller_status_check(void);

typedef uint8_t *(*msg_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*msg_send_fn)(void *);

uint32_t hci_vs_ble_qa_get_ctrl_status_cmd_handler(
    uint32_t first, uint32_t second, uint32_t third, uint32_t fourth)
{
    (void)second;
    (void)third;

    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    uint8_t *response = alloc(0x1101u, fourth, 0xfd13u, 6u);
    volatile uint8_t *bytes = response;

    bytes[1] = (uint8_t)first;
    bytes[0] = 0;

    uint32_t status = esp_ble_controller_status_check();
    bytes[3] = (uint8_t)(status >> 8);
    bytes[4] = (uint8_t)(status >> 16);
    bytes[2] = (uint8_t)status;

    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[35];
    bytes[5] = (uint8_t)(status >> 24);
    send(response);

    return 0;
}
