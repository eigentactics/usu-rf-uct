/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;

typedef void (*h4tl_read_callback_t)(void *, uint8_t);
typedef uint32_t (*h4tl_read_t)(uint8_t *, uint32_t,
                               h4tl_read_callback_t, void *);

uint32_t r_h4tl_read_next_out_of_sync(void *env)
{
    uint8_t *bytes = env;
    void **modules;
    void *interface;
    h4tl_read_callback_t callback;
    h4tl_read_t read;

    bytes[20] = 3;
    modules = r_modules_funcs_p;
    memcpy(&interface, bytes, sizeof interface);
    memcpy(&callback, (const unsigned char *)modules + 132, sizeof callback);
    memcpy(&read, interface, sizeof read);

    return read(bytes + 19, 1, callback, env);
}
