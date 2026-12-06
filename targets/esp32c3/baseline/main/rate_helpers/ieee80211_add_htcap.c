/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint8_t *ieee80211_add_htcap_body(uint8_t *, uint8_t *);

uint8_t *ieee80211_add_htcap(uint8_t *out, uint8_t *arg)
{
    if (arg == 0) {
        wifi_log(1u, 2048u, 1u, "%s %d\n", "ieee80211_ht.c", 2809);
        for (;;) {
        }
    }

    out[0] = 45;
    out[1] = 26;
    return ieee80211_add_htcap_body(out + 2, arg);
}
