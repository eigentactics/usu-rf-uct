/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/ht.h"
#include "net80211/input.h"
#include "net80211/node.h"
#include "net80211/vap.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/*
 * Record 20/40 MHz coexistence information from a received beacon or probe
 * response while the STA is associated: a BSS without an HT capabilities
 * element marks its channel as intolerant, and an HT BSS that sets
 * Forty MHz Intolerant requests a 20 MHz BSS width.
 *
 * parsed is the scan parser's per-frame record: +4 channel, +68 HT
 * capabilities element (NULL when absent).
 */
int scan_parse_ht2040_coex(const uint8_t *parsed)
{
    const struct net80211_vap *sta = net80211_sta_vap();
    struct net80211_node *bss = sta->bss;

    if (bss == NULL || sta->state != NET80211_S_RUN)
        return 0;

    const uint8_t *htcap;
    memcpy(&htcap, parsed + NET80211_PROFILE_OFFSET(htcap_ie), sizeof htcap);

    if (htcap == NULL) {
        unsigned channel = parsed[NET80211_PROFILE_OFFSET(channel)];
        /* RV32 register shifts use only the low five bits of the count. */
        bss->obss_intolerant_chans |= UINT32_C(1) << (channel & 31u);
        wifi_log(1u, 32u, 3u, "rx 11g in channel %d", channel);
    } else {
        uint16_t capinfo;
        memcpy(&capinfo, htcap + 2, sizeof capinfo);
        if ((capinfo & IEEE80211_HTCAP_40INTOLERANT) != 0u) {
            wifi_log(1u, 32u, 3u, "rx 40M intolerant in chan %d",
                     (unsigned)parsed[NET80211_PROFILE_OFFSET(channel)]);
            bss->obss_coex_info |= UINT32_C(4);
        }
    }

    return 0;
}
