/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

typedef volatile unsigned char *ble_log_dump_buffer_ptr;

struct ble_log_async_env_layout {
    unsigned char reserved[12];
    ble_log_dump_buffer_ptr volatile * volatile dump_buffers;
};

extern struct ble_log_async_env_layout * volatile ble_log_async_env;

_Static_assert(sizeof(void *) == 4, "requires 32-bit pointers");
_Static_assert(offsetof(struct ble_log_async_env_layout, dump_buffers) == 12,
               "unexpected dump buffer table offset");

uint32_t r_ble_log_async_select_dump_buffers(uint32_t mask)
{
    ble_log_dump_buffer_ptr volatile *buffers =
        ble_log_async_env->dump_buffers;

    for (unsigned i = 0; i < 3; ++i) {
        ble_log_dump_buffer_ptr buffer = buffers[i];
        unsigned char flags = buffer[24];
        buffer[24] = (unsigned char)(flags & 0xfeu);
    }

    for (unsigned i = 0; i < 3 && mask != 0; ++i) {
        ble_log_dump_buffer_ptr buffer = buffers[i];
        unsigned selected = 0;

        if ((mask & 1u) != 0)
            selected = (buffer[24] >> 1) & 1u;

        unsigned char flags = buffer[24];
        mask >>= 1;
        buffer[24] = (unsigned char)((flags & 0xfeu) | selected);
    }

    return mask;
}
