/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ht.h"
#include "pp/mac_regs.h"

extern int __ctzsi2(unsigned int);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void ampdu_dispatch_upto(struct net80211_node *,
                                struct ieee80211_rx_ampdu *, uint16_t);

/* Longest reorder hold, in MAC clock microseconds. */
#define AMPDU_AGE_NONE 600000

void ieee80211_ampdu_age_bss(struct net80211_node *ni, int32_t *next_age)
{
    *next_age = AMPDU_AGE_NONE;
    if (ni == NULL)
        return;

    uint32_t pending = ni->rx_ampdu_active;
    while (pending != 0) {
        unsigned tid = (unsigned)__ctzsi2(pending);
        struct ieee80211_rx_ampdu *rap = ni->rx_ampdu[tid];
        int32_t candidate = AMPDU_AGE_NONE;

        if (rap == NULL) {
            wifi_log(1u, 1024u, 1u, "age_reorder: null rap");
        } else {
            int32_t remaining = rap->rxa_qframes;
            if (remaining > 0) {
                uint32_t now = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
                uint32_t bias = 300000u - now;
                unsigned index = (uint8_t)(rap->rxa_wnd - 1u);

                for (; index != 0; --index) {
                    struct net80211_ebuf *eb = rap->rxa_eb[index];
                    if (eb == NULL)
                        continue;

                    int32_t delay = (int32_t)(eb->ctrl[1] + bias);
                    if (delay <= 0) {
                        uint16_t seq = (uint16_t)(
                            (rap->rxa_start + 1u + index) & 0x0fffu);
                        ampdu_dispatch_upto(ni, rap, seq);
                        break;
                    }

                    if (delay < candidate)
                        candidate = delay;
                    if (--remaining == 0)
                        break;
                }
            }
        }

        if (candidate < *next_age)
            *next_age = candidate;
        pending &= ~(1u << tid);
    }
}
