/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_ip_funcs_p;
extern void **r_modules_funcs_p;

uint32_t r_h4tl_out_of_sync_check(uint32_t arg)
{
    static const uint8_t sync_bytes[10] = {
        0x05, 0x02, 0x0d, 0x0d, 0x00, 0x10, 0x00, 0x01, 0x00, 0x01
    };
    uint8_t *const buf = (uint8_t *)(uintptr_t)arg;
    uint32_t reset_command = UINT32_C(0x000c0301);
    uint8_t pattern[10];

    /* Keep the library calls even when compiling with builtins enabled. */
    int (*volatile compare)(const void *, const void *, size_t) = memcmp;

    if (compare(&reset_command, buf + 16, 4) == 0) {
        ((void (*)(uint32_t, uint32_t, uint32_t))
            r_ip_funcs_p[44 / 4])(0x0c03, 0, 0);
        return 1;
    }

    void *(*volatile copy)(void *, const void *, size_t) = memcpy;
    copy(pattern, sync_bytes, sizeof pattern);

    if (compare(pattern, buf + 10, sizeof pattern) != 0) {
        ((void (*)(uint32_t))r_modules_funcs_p[692 / 4])(4);

        void *(*volatile move)(void *, const void *, size_t) = memmove;
        move(buf + 10, buf + 11, 9);
        return 0;
    }

    uint8_t *msg =
        ((uint8_t *(*)(uint32_t, uint32_t, uint32_t, uint32_t))
            r_modules_funcs_p[200 / 4])(1, 8, 30, 1);
    msg[0] = 1;
    ((void (*)(void *))r_modules_funcs_p[224 / 4])(msg);
    return 1;
}
