/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;
extern uint32_t change_data_rate(void *);

typedef uint32_t (*rate_index_fn)(void *);
typedef uint32_t output_word __attribute__((__may_alias__));

uint32_t get_length_delay(void *output, void *rate)
{
    static const uint16_t lengths[] = {300, 280, 260, 240, 220, 200};

    uint32_t index = ((rate_index_fn)g_phyFuns[72])(rate);
    uint32_t converted_rate = change_data_rate(rate) & 0xffu;

    uintptr_t rate_code = (uintptr_t)rate;
    uint32_t base;
    uint32_t total;

    if (rate_code <= 3u) {
        base = 200u;
        total = 600u;
    } else if (rate_code <= 7u) {
        base = 100u;
        total = 600u;
    } else {
        base = 40u;
        total = 166u;
    }

    int32_t scaled = (((int32_t)lengths[index] - 80) * 1000) / 20 - 1000;
    uint32_t delay = ((uint32_t)scaled * total) / 1000u;

    volatile output_word *words = output;
    words[0] = ((total - base) * converted_rate) / 8u;
    words[1] = delay;

    return 8u;
}
