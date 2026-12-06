/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint8_t *ieee80211_add_htinfo_body(uint8_t *, uint8_t *);

uint8_t *ieee80211_add_htinfo(uint8_t *dst, uint8_t *arg)
{
    if (!arg) {
        wifi_log(1u, 2048u, 1u, "%s %d\n",
                 "ieee80211_ht.c", 2904);
        for (;;) {
        }
    }

    dst[0] = 61;
    dst[1] = 22;
    return ieee80211_add_htinfo_body(dst + 2, arg);
}
