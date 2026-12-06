/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*msg_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef void (*msg_send_fn)(const void *);

uint32_t llm_dh_key_gen_ind_handler(uint32_t unused, uint32_t key_addr)
{
    (void)unused;

    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[200u / 4u];
    uint8_t *event = alloc(0x1104u, 0u, 62u, 34u);

    event[0] = 9u;
    event[1] = 0u;

    /* Keep the copy as an external call rather than an inline expansion. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(event + 2, (const void *)(uintptr_t)key_addr, 32u);

    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[140u / 4u];
    send(event);

    return 0u;
}
