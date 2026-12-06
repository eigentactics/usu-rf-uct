/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/frame.h"
#include "net80211/ht.h"
#include "net80211/ic.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

/* Keep the external memcpy call even when compiler builtins are enabled. */
extern void *htcap_memcpy(void *, const void *, size_t) __asm__("memcpy");

/* .LANCHOR38 in the pinned ce1d11b7... libnet80211.a ieee80211_ht.o. */
static const uint8_t htcap_rates[16] = {
    7, 130, 6, 117, 5, 104, 4, 78,
    3,  52, 2,  39, 1,  26, 0, 13
};

/* Keep the unaligned bytewise accesses used by the accepted -Og body. */
static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static void store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

void ieee80211_parse_htcap(struct net80211_node *node, const uint8_t *ie)
{
    if (node == NULL || ie == NULL) {
        wifi_log(1, 0x800, 1, "%s %d\n",
                 "ieee80211_ht.c", 0x82f);
        for (;;) {
        }
    }

    uint8_t element_id = ie[0];
    uint32_t flags = load_le32((const uint8_t *)&node->flags);

    if (element_id == IEEE80211_ELEMID_VENDOR) {
        store_le32((uint8_t *)&node->flags,
                   flags | IEEE80211_NODE_HTCOMPAT);
        ie += 4;
    } else if (g_ic.sta_security.pairwise_cipher != NET80211_CIPHER_TKIP) {
        store_le32((uint8_t *)&node->flags, flags | NET80211_NODE_F_HT);
    }

    uint16_t cap = (uint16_t)((uint16_t)ie[3] << 8);
    cap |= ie[2];
    uint8_t *htcap = (uint8_t *)&node->htcap;
    htcap[0] = (uint8_t)cap;
    htcap[1] = (uint8_t)(cap >> 8);

    uint8_t ampdu = ie[4];
    struct net80211_vap *owner = (struct net80211_vap *)(uintptr_t)
        load_le32((const uint8_t *)&node->vap);
    node->htparam = ampdu;

    flags = load_le32((const uint8_t *)&node->flags) &
        ~(IEEE80211_NODE_SGI20 | IEEE80211_NODE_SGI40);
    store_le32((uint8_t *)&node->flags, flags);

    if ((cap & IEEE80211_HTCAP_SHORTGI20) != 0 &&
        (load_le32((const uint8_t *)&owner->flags_ht) &
         IEEE80211_FHT_SHORTGI20) != 0) {
        store_le32((uint8_t *)&node->flags,
                   flags | IEEE80211_NODE_SGI20);
    }

    if ((cap & IEEE80211_HTCAP_SHORTGI40) != 0 &&
        (load_le32((const uint8_t *)&owner->flags_ht) &
         IEEE80211_FHT_SHORTGI40) != 0) {
        flags = load_le32((const uint8_t *)&node->flags);
        store_le32((uint8_t *)&node->flags,
                   flags | IEEE80211_NODE_SGI40);
    }

    uint8_t mcs = ie[5];
    uint8_t rates[sizeof htcap_rates];
    htcap_memcpy(rates, htcap_rates, sizeof rates);

    if (mcs <= 128)
        node->sig_n = 1;

    for (unsigned i = 0; i < sizeof rates / 2; ++i) {
        if (((mcs >> (7 - i)) & 1u) == 0)
            continue;

        if (i == 0) {
            flags = load_le32((const uint8_t *)&node->flags);
            uint32_t sgi = IEEE80211_NODE_SGI20;
            if (owner != NULL &&
                (load_le32((const uint8_t *)&owner->flags_ht) &
                 IEEE80211_FHT_USEHT40) != 0 &&
                (cap & IEEE80211_HTCAP_CHWIDTH40) != 0) {
                sgi = IEEE80211_NODE_SGI40;
            }
            if ((flags & sgi) != 0) {
                node->max_n = 144;
                return;
            }
        }

        node->max_n = rates[2 * i + 1];
        return;
    }

    node->max_n = 0;
}
