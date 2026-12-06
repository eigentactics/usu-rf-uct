/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint32_t rom1_get_rate_fcc_index(uint32_t rate, uint32_t output_addr,
                                 uint32_t table_addr, uint32_t extra_addr)
{
    const uint32_t base = table_addr + rate;
    const uint8_t first = *(const uint8_t *)(uintptr_t)(base - 1u);
    const uint8_t second = *(const uint8_t *)(uintptr_t)(base + 13u);
    const uint8_t third = *(const uint8_t *)(uintptr_t)(base + 27u);
    uint32_t fourth_addr;

    if ((uint8_t)(rate - 3u) <= 8u)
        fourth_addr = extra_addr + rate - 3u;
    else
        fourth_addr = extra_addr + (rate <= 2u ? 0u : 8u);

    const uint8_t fourth = *(const uint8_t *)(uintptr_t)fourth_addr;
    uint8_t *const output = (uint8_t *)(uintptr_t)output_addr;

    output[0] = first > 82u ? 82u : first;
    output[1] = second > 82u ? 82u : second;
    output[2] = third > 82u ? 82u : third;
    output[3] = fourth > 82u ? 82u : fourth;

    return rate;
}
