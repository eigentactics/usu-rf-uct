/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t cmd_queue[512];

/* Queue words are aligned and stored in the target's native little-endian order. */
typedef uint32_t queue_word __attribute__((__may_alias__));

uint32_t cmd_polling_attach(uint32_t mode, uint32_t value,
                            uint32_t key, uint32_t argument)
{
    volatile uint8_t *queue = cmd_queue;

    if (mode == 0) {
        for (unsigned i = 0; i < 32; ++i) {
            volatile uint8_t *entry = queue + 16u * i;
            if (entry[0] == 1 &&
                *(volatile queue_word *)(entry + 8) == key)
                return 0;
        }
    }

    for (unsigned i = 0; i < 32; ++i) {
        volatile uint8_t *entry = queue + 16u * i;
        if (entry[0] != 0)
            continue;

        entry[0] = 1;
        entry[1] = (uint8_t)mode;
        *(volatile queue_word *)(entry + 8) = key;
        *(volatile queue_word *)(entry + 12) = argument;
        *(volatile queue_word *)(entry + 4) = mode == 1 ? value : 0;
        return 1;
    }

    return 0;
}
