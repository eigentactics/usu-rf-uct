/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;

typedef void (*h4tl_read_callback_t)(void *, uint8_t);
typedef void (*h4tl_read_fn_t)(uint8_t *, uint32_t,
                              h4tl_read_callback_t, void *);
typedef uint32_t (*h4tl_event_fn_t)(uint32_t);

uint32_t r_h4tl_read_start(void *context)
{
    uint8_t *ctx = context;
    void **modules = r_modules_funcs_p;
    const void *eif;
    h4tl_read_fn_t read;

    memcpy(&eif, ctx, sizeof eif);
    ctx[20] = 0;
    memcpy(&read, eif, sizeof read);

    read(ctx + 19, 1, (h4tl_read_callback_t)modules[132 / 4], context);

    return ((h4tl_event_fn_t)r_modules_funcs_p[688 / 4])(4);
}
