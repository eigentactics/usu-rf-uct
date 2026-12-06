/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t llm_clear_adv(void);
extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*msg_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*msg_send_fn)(void *);

uint32_t hci_vendor_ble_clear_adv_cmd_handler(uint32_t arg0, uint32_t arg1,
                                             uint32_t arg2, uint32_t arg3)
{
    (void)arg0;
    (void)arg1;
    (void)arg2;

    uint8_t status = llm_clear_adv();
    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    uint8_t *response = alloc(0x1101u, arg3, 0xfd0cu, 1u);
    response[0] = status;

    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[35];
    send(response);
    return 0;
}
