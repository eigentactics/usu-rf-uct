/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

typedef void *(*msg_alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
typedef void (*msg_send_fn)(void *);

uint32_t lld_test_end_ind_handler(uint32_t unused, uint32_t param)
{
    (void)unused;

    const uint8_t *src = (const uint8_t *)(uintptr_t)param;
    msg_alloc_fn alloc = (msg_alloc_fn)r_modules_funcs_p[50];
    uint8_t *out = alloc(0x1101, 0, 0x201f, 4);

    out[0] = src[0];
    msg_send_fn send = (msg_send_fn)r_ip_funcs_p[35];
    uint8_t lo = src[2];
    uint8_t hi = src[3];
    out[2] = lo;
    out[3] = hi;

    send(out);
    return 0;
}
