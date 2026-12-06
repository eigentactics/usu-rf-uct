/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void **g_phyFuns;

typedef int32_t (*txdc_callback_t)(int32_t);

uint32_t txdc_delta_max(void *src, void *dst)
{
    const volatile int16_t *s = src;
    volatile int16_t *d = dst;
    void **volatile *dispatch = &g_phyFuns;
    void *volatile *table;
    txdc_callback_t callback;
    int32_t arg;

    table = *dispatch;
    callback = (txdc_callback_t)table[64];
    arg = s[0];
    int32_t first = callback(arg);

    table = *dispatch;
    arg = s[1];
    callback = (txdc_callback_t)table[64];
    int32_t second = callback(arg);

    table = *dispatch;
    callback = (txdc_callback_t)table[64];
    unsigned index = second >= first ? 1u : 0u;
    arg = d[index];
    int32_t previous = callback(arg);

    table = *dispatch;
    arg = s[index];
    callback = (txdc_callback_t)table[64];
    int32_t result = callback(arg);

    if (result > previous) {
        d[0] = s[0];
        d[1] = s[1];
    }

    return (uint32_t)result;
}
