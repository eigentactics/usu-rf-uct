/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

static uint32_t load_le32(const unsigned char *p)
{
    return (uint32_t)p[0]
         | ((uint32_t)p[1] << 8)
         | ((uint32_t)p[2] << 16)
         | ((uint32_t)p[3] << 24);
}

static int32_t signed_word(uint32_t word)
{
    if (word <= (uint32_t)INT32_MAX)
        return (int32_t)word;
    return -1 - (int32_t)(UINT32_MAX - word);
}

uint32_t r_sch_arb_conflict_check(void *first, void *second)
{
    const unsigned char *a = first;
    const unsigned char *b = second;
    uint32_t ticks = (load_le32(b + 4) - load_le32(a + 4))
                   & UINT32_C(0x0fffffff);
    int32_t delta = (int32_t)ticks;
    uint32_t a_offset = load_le32(a + 8);
    uint32_t b_offset = load_le32(b + 8);

    if (ticks > UINT32_C(0x08000000))
        delta -= INT32_C(0x10000000);

    if (delta > 0 || (delta == 0 && a_offset < b_offset)) {
        uint32_t a_end = a_offset + load_le32(a + 16);
        int32_t gap = signed_word(a_end - b_offset);

        if (gap <= 0 || delta - (gap - 1) / 625 > 0)
            return 0;

        uint32_t b_duration = load_le32(b + 16);
        gap = signed_word(a_end - b_offset - b_duration);
        if (gap <= 0)
            return 1;

        return delta - (gap - 1) / 625 <= 0 ? 2 : 1;
    }

    uint32_t b_end = b_offset + load_le32(b + 16);
    int32_t gap = signed_word(b_end - a_offset);

    if (gap <= 0 || delta + (gap - 1) / 625 < 0)
        return 5;

    uint32_t a_end = a_offset + load_le32(a + 16);
    gap = signed_word(a_end - b_end);
    if (gap > 0)
        return 4;

    return delta + gap / -625 < 0 ? 4 : 3;
}
