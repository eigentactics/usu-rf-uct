/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t cmd_queue[512];

typedef uint32_t queue_word_t __attribute__((__may_alias__));

uint32_t cmd_polling_dettach(uint32_t mode, uint32_t key, uint32_t id)
{
    for (unsigned i = 0; i < 32; ++i) {
        volatile uint8_t *entry = cmd_queue + 16u * i;

        if (entry[0] != 1)
            continue;
        if (*(volatile queue_word_t *)(entry + 8) != id)
            continue;
        if (mode == 1) {
            if (entry[1] != 1)
                continue;
            if (*(volatile queue_word_t *)(entry + 4) != key)
                continue;
        }

        entry[0] = 0;
        *(volatile queue_word_t *)(entry + 12) = 0;
        return 1;
    }

    return 0;
}
