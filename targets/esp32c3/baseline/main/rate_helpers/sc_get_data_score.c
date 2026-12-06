/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void *g_config_data;

uint32_t sc_get_data_score(uint32_t first, uint32_t second,
                           uint32_t unused, uint32_t upper,
                           uint32_t lower, uint32_t index)
{
    static const uint16_t score_level[][2] = {
        {    0,   0 },
        {    1,   2 },
        {    4,   8 },
        {    8,  16 },
        {   15,  30 },
        {   40,  40 },
        {65535, 100 }
    };

    (void)unused;

    uint32_t delta = (second - first) & 0xfffu;
    if (delta == 0 || delta > 999u)
        return 0;

    const uint8_t *entry =
        (const uint8_t *)((uintptr_t)g_config_data + index * 20u);
    uint32_t reference = (uint32_t)entry[12] | ((uint32_t)entry[13] << 8);
    uint32_t reference_delta = (second - reference) & 0xfffu;
    if (reference_delta == 0 || reference_delta > 999u || lower >= upper)
        return 0;

    uint16_t adjusted = (uint16_t)(delta + (upper - lower) - 2u);
    unsigned int level = 0;
    while (adjusted > score_level[level][0])
        ++level;

    uint32_t penalty = score_level[level][1];
    uint32_t base = entry[7];
    return penalty >= base ? 1u : base - penalty;
}
