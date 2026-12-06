/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;
extern void esp_ble_internal_test_reset(void);

typedef void *(*msg_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef void (*msg_send_fn)(void *);

uint32_t hci_vs_ble_qa_reset_vs_hci_params_cmd_handler(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3)
{
    (void)arg1;
    (void)arg2;

    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    void *message = alloc(0x1101, (uint16_t)arg3, 0xfd13, 2);

    esp_ble_internal_test_reset();

    volatile uint8_t *bytes = message;
    bytes[1] = (uint8_t)arg0;
    bytes[0] = 0;

    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[35];
    send(message);
    return 0;
}
