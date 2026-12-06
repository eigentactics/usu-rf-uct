/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llm_csa_set(uint8_t);
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*message_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*message_send_fn)(void *);

uint32_t hci_vendor_ble_csa_select_cmd_handler(uint32_t arg0, uint32_t arg1,
                                              uint32_t arg2, uint32_t arg3)
{
    (void)arg0;
    (void)arg2;

    uint8_t status = llm_csa_set(*(const uint8_t *)(uintptr_t)arg1);
    message_alloc_fn alloc = (message_alloc_fn)r_modules_funcs_p[50];
    uint8_t *response = alloc(0x1101u, arg3, 0xfd12u, 1u);
    response[0] = status;

    message_send_fn send = (message_send_fn)r_ip_funcs_p[35];
    send(response);
    return 0;
}
