/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/output.h"
#include "net80211/vap.h"
#include "pp/mac_regs.h"
#include "pp/pp.h"

extern void *ic_get_trc(uint32_t, uint32_t);

typedef uint32_t tx_word_t __attribute__((__may_alias__));

static inline uint32_t load_word(const uint8_t *p)
{
    return *(const volatile tx_word_t *)p;
}

static inline void store_word(uint8_t *p, uint32_t value)
{
    *(volatile tx_word_t *)p = value;
}

#define IC_FIELD(member) \
    ((uint8_t *)&g_ic + offsetof(struct ieee80211com, member))
#define NODE_FIELD(node, member) \
    ((uint8_t *)(node) + offsetof(struct net80211_node, member))
#define EBUF_FIELD(eb, member) \
    ((uint8_t *)(eb) + offsetof(struct net80211_ebuf, member))
#define TXDESC_FIELD(desc, member) \
    ((uint8_t *)(desc) + offsetof(struct net80211_txdesc, member))

void ieee80211_set_tx_desc(uint8_t *node, uint8_t *buffer,
                           uint32_t type, uint32_t flags, uint32_t unused)
{
    uint32_t primary = load_word(IC_FIELD(sta_vif));
    uint32_t owner = load_word(NODE_FIELD(node, vap));
    uint32_t secondary = primary != owner;
    uint32_t queue;
    uint32_t trc_index = 0;

    (void)unused;

    if (type == 0 || type == 3)
        queue = 2;
    else if (type <= 2)
        queue = 3;
    else
        queue = type < 6;

    if (secondary)
        trc_index = *(const volatile uint8_t *)NODE_FIELD(node, ap_index);

    uint8_t *desc =
        (uint8_t *)(uintptr_t)load_word(EBUF_FIELD(buffer, txdesc));
    *(volatile uint8_t *)TXDESC_FIELD(desc, classification) =
        (uint8_t)((queue << 4) | (type & 15u));

    uint32_t timestamp = *(volatile uint32_t *)(uintptr_t)WIFI_MAC_CLOCK_REG;
    store_word(TXDESC_FIELD(desc, timestamp), timestamp);

    uint32_t control = load_word(TXDESC_FIELD(desc, control));
    uint32_t old_flags = load_word(TXDESC_FIELD(desc, flags));
    control = (control & ~PP_TXDESC_IFX_MASK) | (secondary << 19);
    store_word(TXDESC_FIELD(desc, control), control);
    store_word(TXDESC_FIELD(desc, flags), old_flags | flags);

    uint32_t nibble =
        *(const volatile uint8_t *)NODE_FIELD(node, ant) & 15u;
    control = (control & ~NET80211_TXDESC_CTRL_ANT_MASK) |
              (nibble << NET80211_TXDESC_CTRL_ANT_SHIFT);
    store_word(TXDESC_FIELD(desc, control), control);

    void *trc = ic_get_trc(secondary, trc_index);
    store_word(EBUF_FIELD(buffer, trc), (uint32_t)(uintptr_t)trc);

    if (!secondary) {
        desc = (uint8_t *)(uintptr_t)load_word(EBUF_FIELD(buffer, txdesc));
        const uint8_t *primary_ptr = (const uint8_t *)(uintptr_t)primary;
        uint8_t mode = *(const volatile uint8_t *)(primary_ptr +
                                                   offsetof(struct net80211_vap, phymode));
        control = load_word(TXDESC_FIELD(desc, control));
        /* STA phymode 4 (LR) sets control bit 16 (not otherwise identified) */
        if (mode == 4)
            control |= 0x00010000u;
        else
            control &= ~0x00010000u;
        store_word(TXDESC_FIELD(desc, control), control);
    }
}
