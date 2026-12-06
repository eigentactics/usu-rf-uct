/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"

extern uint32_t roundup2(uint32_t, uint32_t);
extern struct net80211_ebuf *ic_ebuf_alloc(uint32_t, uint32_t, uint32_t);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

struct net80211_ebuf *ieee80211_getmgtframe(uint8_t **out, uint32_t headroom,
                                            uint16_t payload_len)
{
    uint32_t rounded = roundup2(headroom + (uint32_t)payload_len, 4u);
    uint32_t alloc_class = rounded > 256u ? 4u : rounded > 64u ? 2u : 3u;
    struct net80211_ebuf *eb = ic_ebuf_alloc(0u, alloc_class, rounded);

    if (eb != 0) {
        const uint8_t *eb_bytes = (const uint8_t *)eb;
        uintptr_t desc = *(const alias_u32 *)(
            eb_bytes + offsetof(struct net80211_ebuf, desc));
        uintptr_t base = *(const alias_u32 *)(
            desc + offsetof(struct net80211_lldesc, buf));
        *out = (uint8_t *)(base + headroom);
        *(alias_u16 *)((uint8_t *)eb + offsetof(struct net80211_ebuf, len)) =
            payload_len;
    }

    return eb;
}
