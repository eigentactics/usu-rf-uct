/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_plf_funcs_p;

uint32_t r_co_util_read_array_size(void *arg)
{
    typedef void (*assert_fn)(const char *, const char *, int);
    typedef unsigned char *cursor_ptr __attribute__((__may_alias__));

    if (arg == 0)
        ((assert_fn)r_plf_funcs_p[2])(0, "co_utils.c", 70);

    cursor_ptr volatile *cursor = arg;
    const volatile unsigned char *p = *cursor;
    *cursor = (cursor_ptr)(p + 1);
    uint16_t size = (uint16_t)((int)*p - 48);

    for (;;) {
        p = *cursor;
        if ((uint8_t)((int)*p - 48) > 9)
            return size;

        *cursor = (cursor_ptr)(p + 1);
        size = (uint16_t)((int)size * 10 + (int)*p - 48);
    }
}
