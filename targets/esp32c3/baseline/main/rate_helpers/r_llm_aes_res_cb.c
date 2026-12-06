/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;

typedef uint8_t *(*message_alloc_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*message_send_fn)(void *);

uint32_t r_llm_aes_res_cb(uint32_t status, uint32_t result_addr)
{
    message_alloc_fn alloc = (message_alloc_fn)r_modules_funcs_p[50];
    uint8_t *message = alloc(7, 0, 0, 17);

    message[0] = (uint8_t)status;

    /* Preserve the external memcpy call rather than inlining the copy. */
    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(message + 1, (const void *)(uintptr_t)result_addr, 16);

    message_send_fn send = (message_send_fn)r_modules_funcs_p[56];
    return send(message);
}
