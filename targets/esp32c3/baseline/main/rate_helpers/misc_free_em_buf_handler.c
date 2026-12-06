/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **r_ip_funcs_p;

uint32_t misc_free_em_buf_handler(uint32_t unused, uint32_t message_addr)
{
    const uint8_t *message = (const uint8_t *)(uintptr_t)message_addr;
    typedef void (*free_buffer_fn)(uint16_t);
    unsigned int slot;

    (void)unused;

    switch (message[0]) {
    case 0:
        slot = 204 / 4;
        break;
    case 1:
        slot = 216 / 4;
        break;
    default:
        return 0;
    }

    free_buffer_fn free_buffer = (free_buffer_fn)r_ip_funcs_p[slot];
    uint16_t buffer = *(const uint16_t *)(message + 2);
    free_buffer(buffer);
    return 0;
}
