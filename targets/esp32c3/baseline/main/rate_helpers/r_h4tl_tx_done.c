/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;
extern void **r_modules_funcs_p;

typedef void (*h4tl_assert_fn)(uint32_t, const char *, uint32_t);
typedef uint32_t (*h4tl_event_fn)(uint32_t);
typedef uint32_t h4tl_word __attribute__((__may_alias__));

uint32_t r_h4tl_tx_done(void *context, uint32_t status)
{
    unsigned char *ctx = context;

    if (status != 0) {
        h4tl_assert_fn report = (h4tl_assert_fn)r_plf_funcs_p[2];
        report(0, "h4tl.c", 488);
    }

    uint32_t index = ctx[36];
    void **modules = r_modules_funcs_p;

    *(volatile h4tl_word *)(ctx + 24u + 12u * index) = 0;

    h4tl_event_fn signal = (h4tl_event_fn)modules[66];
    return signal(8);
}
