/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint8_t *ieee80211_add_htinfo_body(uint8_t *, uint8_t *);

uint8_t *ieee80211_add_htinfo_vendor(uint8_t *out, uint8_t *context)
{
    if (context == 0) {
        wifi_log(1u, 0x800u, 1u, "%s %d\n", "ieee80211_ht.c", 0xb65);
        for (;;) {
        }
    }

    out[0] = 0xdd;
    out[1] = 26;
    out[3] = 0x90;
    out[4] = 0x4c;
    out[2] = 0;
    out[5] = 0x34;

    return ieee80211_add_htinfo_body(out + 6, context);
}
