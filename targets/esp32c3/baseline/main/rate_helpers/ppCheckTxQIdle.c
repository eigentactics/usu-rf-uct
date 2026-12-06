/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t lmacIsIdle(uint8_t queue);

uint32_t ppCheckTxQIdle(void)
{
    uint32_t any_busy = 0;

    for (uint8_t queue = 0; queue < 5; ++queue) {
        if (lmacIsIdle(queue) == 0)
            any_busy = 1;
    }

    return any_busy;
}
