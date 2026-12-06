/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*message_alloc_fn)(uint32_t, void *, uint32_t, uint32_t);
typedef uint32_t (*message_send_fn)(void *);

uint32_t r_llc_disconnect_end(void *link, uint32_t status, uint32_t reason)
{
    message_alloc_fn alloc = (message_alloc_fn)r_modules_funcs_p[200 / 4];
    void *message = alloc(0x1103u, link, 5u, 6u);
    volatile uint8_t *bytes = message;

    bytes[0] = (uint8_t)status;
    void **ip_funcs = *(void **volatile *)&r_ip_funcs_p;
    bytes[4] = (uint8_t)reason;
    *(volatile uint16_t *)(bytes + 2) = (uint16_t)(uintptr_t)link;

    message_send_fn send = (message_send_fn)ip_funcs[140 / 4];
    return send(message);
}
