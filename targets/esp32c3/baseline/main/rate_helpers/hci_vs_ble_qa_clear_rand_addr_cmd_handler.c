/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern uint8_t esp_ble_clear_rand_addr(void);

typedef uint8_t *(*message_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*message_send_fn)(void *);

uint32_t hci_vs_ble_qa_clear_rand_addr_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg1;
    (void)arg2;

    message_alloc_fn alloc = (message_alloc_fn)r_modules_funcs_p[50];
    uint8_t *response = alloc(0x1101u, arg3, 0xfd13u, 2u);

    response[0] = esp_ble_clear_rand_addr();
    response[1] = (uint8_t)arg0;

    message_send_fn send = (message_send_fn)r_ip_funcs_p[35];
    send(response);

    return 0u;
}
