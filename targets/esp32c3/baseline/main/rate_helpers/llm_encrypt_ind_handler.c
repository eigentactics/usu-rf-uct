/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*msg_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef void (*msg_send_fn)(void *);

uint32_t llm_encrypt_ind_handler(uint32_t arg0, uint32_t arg1)
{
    (void)arg0;

    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[200 / 4];
    uint8_t *msg = alloc(0x1101, 0, 0x2017, 17);

    memcpy(msg + 1, (const void *)(uintptr_t)(arg1 + 1u), 16);
    msg[0] = 0;

    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[140 / 4];
    send(msg);

    return 0;
}
