/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "core/wifi_menuconfig.h"
#include "net80211/ebuf.h"
#include "net80211/frame.h"
#include "net80211/osi_funcs.h"
#include "net80211/output.h"

/* The OS adapter table as the pointer array this body was built with. */
extern void **amsdu_osi __asm__("g_osi_funcs_p");
#define OSI_SLOT(f) (offsetof(struct wifi_osi_funcs, f) / sizeof(void *))
extern void *g_wifi_global_lock;
extern uint32_t s_tx_cacheq[2];

extern uint32_t roundup2(uint32_t, uint32_t);
extern int ieee80211_amsdu_send_check(void *);
extern int ieee80211_amsdu_length_check(void *, uint16_t);
extern int ieee80211_amsdu_encap_check(void *, void *);
extern void ieee80211_amsdu_adjust_head(void *, void *);
extern void ieee80211_recycle_cache_eb(void *);

typedef uint16_t __attribute__((__may_alias__)) alias_u16;
typedef uint32_t __attribute__((__may_alias__)) alias_u32;
typedef void (*lock_fn)(void *);

enum {
    BUF_DESC = offsetof(struct net80211_ebuf, desc),
    BUF_LEN = offsetof(struct net80211_ebuf, len),
    BUF_NEXT = offsetof(struct net80211_ebuf, next),
    BUF_FLAGS = offsetof(struct net80211_ebuf, txdesc),   /* word 0 of the TX descriptor */
    DESC_DATA = offsetof(struct net80211_lldesc, buf),
    AMSDU_FLAG = NET80211_TXDESC_AMSDU
};

/* An A-MSDU subframe header (DA, SA, length) has the Ethernet layout. */
#define SUBFRAME_HDR_LEN sizeof(struct net80211_ether_header)
#define SUBFRAME_LLC_LEN 22  /* SUBFRAME_HDR_LEN + NET80211_LLC_SNAP_LEN */

static inline alias_u32 *word_at(uint8_t *base, size_t offset)
{
    return (alias_u32 *)(base + offset);
}

static inline uint8_t *ptr_at(uint8_t *base, size_t offset)
{
    return (uint8_t *)(uintptr_t)*word_at(base, offset);
}

static inline alias_u16 *len_at(uint8_t *buf)
{
    return (alias_u16 *)(buf + BUF_LEN);
}

void ieee80211_encap_amsdu(uint8_t **bufp)
{
    if (g_wifi_menuconfig.amsdu_tx_enable == 0)
        return;

    uint8_t *first = *bufp;
    if (!ieee80211_amsdu_send_check(first))
        return;

    alias_u32 selected = 0;
    alias_u32 *selected_tail = &selected;
    uint16_t total = (uint16_t)roundup2((uint32_t)*len_at(first) + NET80211_LLC_SNAP_LEN, 4);
    uint16_t last_len = 0;
    unsigned count = 1;

    ((lock_fn)amsdu_osi[OSI_SLOT(_mutex_lock)])(g_wifi_global_lock);

    uint8_t *candidate = (uint8_t *)(uintptr_t)s_tx_cacheq[0];
    while (candidate != NULL && count != 3) {
        if (!ieee80211_amsdu_length_check(candidate, total))
            break;

        if (!ieee80211_amsdu_encap_check(first, candidate)) {
            candidate = ptr_at(candidate, BUF_NEXT);
            continue;
        }

        last_len = *len_at(candidate);
        ++count;
        total = (uint16_t)(total + roundup2((uint32_t)last_len + NET80211_LLC_SNAP_LEN, 4));

        uint32_t head = s_tx_cacheq[0];
        uint32_t next = *word_at(candidate, BUF_NEXT);

        if ((uint32_t)(uintptr_t)candidate == head) {
            s_tx_cacheq[0] = next;
            if (next == 0)
                s_tx_cacheq[1] = (uint32_t)(uintptr_t)&s_tx_cacheq[0];
        } else {
            uint8_t *prev = (uint8_t *)(uintptr_t)head;
            while (ptr_at(prev, BUF_NEXT) != candidate)
                prev = ptr_at(prev, BUF_NEXT);

            alias_u32 *link = word_at(prev, BUF_NEXT);
            uint32_t successor = *word_at(candidate, BUF_NEXT);
            *link = successor;
            if (successor == 0)
                s_tx_cacheq[1] = (uint32_t)(uintptr_t)link;
        }

        *word_at(candidate, BUF_NEXT) = 0;
        *selected_tail = (uint32_t)(uintptr_t)candidate;
        selected_tail = word_at(candidate, BUF_NEXT);

        if (!(*word_at(ptr_at(first, BUF_FLAGS), 0) & AMSDU_FLAG)) {
            uint8_t *data = ptr_at(ptr_at(first, BUF_DESC), DESC_DATA);
            ieee80211_amsdu_adjust_head(data - NET80211_LLC_SNAP_LEN, first);
            *word_at(ptr_at(first, BUF_FLAGS), 0) |= AMSDU_FLAG;
        }

        candidate = (uint8_t *)(uintptr_t)next;
    }

    ((lock_fn)amsdu_osi[OSI_SLOT(_mutex_unlock)])(g_wifi_global_lock);

    if (!(*word_at(ptr_at(first, BUF_FLAGS), 0) & AMSDU_FLAG))
        return;

    uint8_t *desc = ptr_at(first, BUF_DESC);
    uint8_t *data = ptr_at(desc, DESC_DATA);
    memmove(data + SUBFRAME_HDR_LEN, data, *len_at(first));

    desc = ptr_at(first, BUF_DESC);
    uint16_t offset = *len_at(first);
    *word_at(desc, DESC_DATA) += SUBFRAME_HDR_LEN;

    while (selected != 0) {
        uint8_t *buf = (uint8_t *)(uintptr_t)selected;
        data = ptr_at(ptr_at(first, BUF_DESC), DESC_DATA);
        ieee80211_amsdu_adjust_head(data + offset, buf);

        desc = ptr_at(first, BUF_DESC);
        /* adjust_head wrote the 22-byte subframe + LLC/SNAP header */
        size_t payload_len = (size_t)((int)*len_at(buf) - SUBFRAME_LLC_LEN);
        uint8_t *dst = ptr_at(desc, DESC_DATA) + (offset + (unsigned)SUBFRAME_LLC_LEN);
        const uint8_t *src = ptr_at(ptr_at(buf, BUF_DESC), DESC_DATA) + SUBFRAME_LLC_LEN;
        memcpy(dst, src, payload_len);

        offset = (uint16_t)(offset + *len_at(buf));
        selected = *word_at(buf, BUF_NEXT);
        ieee80211_recycle_cache_eb(buf);
    }

    total = (uint16_t)(total - (roundup2(last_len, 4) - last_len));
    desc = ptr_at(first, BUF_DESC);
    *len_at(first) = total;
    if (desc != NULL) {
        /* lldesc size field: the A-MSDU plus 42 bytes of room for the
           802.11/QoS header, prefix and security header (not separated) */
        alias_u32 *control = word_at(desc, offsetof(struct net80211_lldesc, ctrl));
        *control = (*control & ~LLDESC_SIZE_M) | (((uint32_t)total + 42u) & LLDESC_SIZE_M);
    }
}
