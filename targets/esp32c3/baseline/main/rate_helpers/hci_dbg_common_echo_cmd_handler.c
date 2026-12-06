/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef uint8_t *(*message_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*message_send_fn)(void *);

uint32_t hci_dbg_common_echo_cmd_handler(uint32_t arg0, uint32_t arg1,
                                         uint32_t arg2, uint32_t arg3)
{
    (void)arg0;
    (void)arg2;

    const uint8_t *command = (const uint8_t *)(uintptr_t)arg1;
    message_alloc_fn alloc = (message_alloc_fn)r_modules_funcs_p[50];
    uint8_t *response = alloc(0x1101u, arg3, 0xfc81u, 2u);

    response[0] = 0;
    response[1] = command[0];

    message_send_fn send = (message_send_fn)r_ip_funcs_p[35];
    send(response);

    return 0;
}
