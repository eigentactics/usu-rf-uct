/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t is_better_route(uint32_t candidate, uint32_t current)
{
    if (current == 0)
        return 1;

    const int8_t candidate_preference =
        *(const int8_t *)(uintptr_t)(candidate + 44u);
    const int8_t current_preference =
        *(const int8_t *)(uintptr_t)(current + 44u);

    if (candidate_preference > current_preference)
        return 1;

    const uint8_t candidate_length =
        *(const uint8_t *)(uintptr_t)(candidate + 20u);
    const uint8_t current_length =
        *(const uint8_t *)(uintptr_t)(current + 20u);

    return (candidate_preference == current_preference) &
           (candidate_length > current_length);
}
