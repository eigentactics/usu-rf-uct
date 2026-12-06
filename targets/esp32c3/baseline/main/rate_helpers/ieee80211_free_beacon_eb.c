/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>

extern uint8_t g_beacon_eb_allocated;
extern void *g_beacon_eb[2];
extern void ic_ebuf_recycle_tx(void *);

typedef uint32_t beacon_word_t __attribute__((__may_alias__));

void ieee80211_free_beacon_eb(void)
{
    const uint32_t mask = UINT32_C(0x00800000);

    if (g_beacon_eb_allocated == 0)
        return;

    for (size_t i = 0; i < 2; ++i) {
        void *eb = g_beacon_eb[i];

        if (eb == NULL)
            continue;

        const beacon_word_t *field =
            (const beacon_word_t *)((const unsigned char *)eb + 44);
        beacon_word_t *flags = (beacon_word_t *)(uintptr_t)*field;
        uint32_t value = *flags;

        if ((value & mask) != 0)
            *flags = value & ~mask;
        else
            ic_ebuf_recycle_tx(eb);

        g_beacon_eb[i] = NULL;
    }

    g_beacon_eb_allocated = 0;
}
