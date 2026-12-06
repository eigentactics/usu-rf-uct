/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/frame.h"
#include "net80211/node.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

void ieee80211_set_bss_max_idle_period(struct net80211_node *ni, const uint8_t *ie)
{
    if (ie == 0)
        return;

    const struct net80211_bss_max_idle_ie *idle =
        (const struct net80211_bss_max_idle_ie *)ie;
    uint16_t period = (uint16_t)((idle->period[1] << 8) | idle->period[0]);
    uint8_t options = idle->options;

    ni->max_idle_period = period;
    ni->max_idle_protected_keepalive = (uint8_t)(options & 1u);

    wifi_log(1u, 1u, 3u, "BSS max idle period:%d(1000TU), protected keep alive:%s",
             (int)period, (idle->options & 1u) ? "TRUE" : "FALSE");
}
