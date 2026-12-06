/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

typedef uint32_t alias_u32 __attribute__((__may_alias__));

void ieee80211_set_sta_gtk_index(uint32_t offset, uint8_t index)
{
    uintptr_t sta = (uintptr_t)*(uint8_t *const volatile *)&g_ic.sta_vif;
    uintptr_t gtk = *(const volatile alias_u32 *)(
        sta + offsetof(struct net80211_vap, bss));
    *(volatile uint8_t *)(gtk + offsetof(struct net80211_node, gtk_index)) =
        index;
    *(volatile uint8_t *)(gtk + offset +
                          offsetof(struct net80211_node, rx_key_index)) = index;
}
