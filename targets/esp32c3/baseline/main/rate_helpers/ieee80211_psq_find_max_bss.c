/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"

typedef uint32_t psq_word_t __attribute__((__may_alias__));
typedef int32_t psq_signed_word_t __attribute__((__may_alias__));

struct net80211_node *ieee80211_psq_find_max_bss(void)
{
    unsigned count = *(const volatile uint8_t *)&g_wifi_nvs->ap_max_conn;
    uintptr_t base = *(const volatile psq_word_t *)((const uint8_t *)&g_ic +
        offsetof(struct ieee80211com, ap_vif));
    uintptr_t slot = base + offsetof(struct net80211_vap, nodes) + 4u;
    struct net80211_node *best = 0;
    int32_t max = 0;

    for (unsigned i = 1; i <= count; ++i, slot += 4) {
        uintptr_t entry = slot + (i > NET80211_AP_NODE_SLOTS - 1
                                  ? offsetof(struct net80211_vap, nodes_ext) -
                                        offsetof(struct net80211_vap, nodes) -
                                        4u * NET80211_AP_NODE_SLOTS
                                  : 0u);
        uintptr_t bss = *(const volatile psq_word_t *)entry;

        if (bss != 0) {
            int32_t length = *(const volatile psq_signed_word_t *)(bss +
                offsetof(struct net80211_node, psq_state) +
                offsetof(struct net80211_psq, depth));
            if (length > max) {
                max = length;
                best = (struct net80211_node *)bss;
            }
        }
    }

    return best;
}
