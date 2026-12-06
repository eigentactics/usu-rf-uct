/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/vap.h"

typedef uint16_t alias_u16 __attribute__((__may_alias__));
typedef uint32_t alias_u32 __attribute__((__may_alias__));

/*
 * Set or clear the node's bit in the SoftAP TIM. The SoftAP's own BSS node
 * (nodes[0]) also drives bit 0 of the Bitmap Control (group-addressed
 * traffic buffered). Returns 1 when the bit changed.
 */
int ieee80211_set_tim(struct net80211_node *node, int set)
{
    uint16_t aid = *(const volatile alias_u16 *)&node->associd;
    uintptr_t ap = *(const volatile alias_u32 *)&g_ic.ap_vif;
    uintptr_t bss = *(const volatile alias_u32 *)&((struct net80211_vap *)ap)->nodes[0];

    volatile uint8_t *slot = (volatile uint8_t *)&g_ic +
        offsetof(struct ieee80211com, tim_bitmap) + ((aid >> 3) & 0x7ffu);
    uint8_t bits = *slot;
    unsigned shift = aid & 7u;
    int current = (bits >> shift) & 1;

    if (set == current)
        return 0;

    unsigned mask = 1u << shift;
    *slot = (uint8_t)(set ? (bits | mask) : (bits & ~mask));

    if (bss == (uintptr_t)node) {
        volatile uint8_t *flag = &g_ic.tim_bitctl;
        uint8_t value = *flag;
        *flag = (uint8_t)(set ? (value | 1u) : (value & ~1u));
    }

    return 1;
}
