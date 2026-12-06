/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;
extern void **r_ip_funcs_p;

uint32_t r_h4tl_out_of_sync(void *context)
{
    typedef uint8_t *(*alloc_fn)(uint16_t, uint16_t, uint16_t, uint16_t);
    typedef void (*send_fn)(const void *);
    typedef void (*read_next_fn)(void *);
    typedef uint32_t (*finish_fn)(uint32_t);

    uint8_t *state = context;
    uint8_t *message =
        ((alloc_fn)r_modules_funcs_p[200 / 4])(0x1103, 0, 16, 1);

    message[0] = 0;
    ((send_fn)r_ip_funcs_p[140 / 4])(message);

    void *(*volatile clear_bytes)(void *, int, size_t) = memset;
    clear_bytes(state + 10, 0, 8);
    state[18] = state[19];

    ((read_next_fn)r_modules_funcs_p[112 / 4])(context);
    return ((finish_fn)r_modules_funcs_p[688 / 4])(4);
}
