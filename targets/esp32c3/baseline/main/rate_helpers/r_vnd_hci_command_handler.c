/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void **r_modules_funcs_p;

uint32_t r_vnd_hci_command_handler(uint32_t a0, uint32_t a1,
                                   uint32_t a2, uint32_t a3)
{
    typedef uint32_t (*handler_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
    handler_fn handler;

    if ((a3 >> 10) != 63u || a3 <= 0xfc80u)
        return 0;

    memcpy(&handler, (const unsigned char *)r_modules_funcs_p + 620,
           sizeof handler);
    return handler(a0, a1, a2, a3);
}
