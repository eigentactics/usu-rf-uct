/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int tsf_hal_get_counter_value(uint32_t, uint32_t *, uint32_t *);

uint64_t tsf_hal_get_time(uint32_t counter)
{
    uint32_t words[2] = {0, 0};

    (void)tsf_hal_get_counter_value(counter, &words[0], &words[1]);
    return ((uint64_t)words[1] << 32) | (uint64_t)words[0];
}
