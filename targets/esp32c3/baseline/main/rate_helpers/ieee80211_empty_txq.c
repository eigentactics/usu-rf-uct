/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/osi_funcs.h"
#include "pp/pp.h"

/* The OS adapter table as the pointer array this body was built with. */
extern void **txq_osi __asm__("g_osi_funcs_p");
#define OSI_SLOT(f) (offsetof(struct wifi_osi_funcs, f) / sizeof(void *))
extern void *g_wifi_global_lock;
extern uint32_t s_tx_cacheq[2];
extern void ieee80211_recycle_cache_eb(void *);

typedef void (*lock_fn)(void *);

static uint32_t load_word(const void *address)
{
    return *(const uint32_t __attribute__((__may_alias__)) *)address;
}

static void store_word(void *address, uint32_t value)
{
    *(uint32_t __attribute__((__may_alias__)) *)address = value;
}

static void *word_address(uint32_t value)
{
    return (void *)(uintptr_t)value;
}

static uint32_t address_word(const void *address)
{
    return (uint32_t)(uintptr_t)address;
}

int ieee80211_empty_txq(uint32_t ifx)
{
    uint32_t kept_head = 0;
    void *kept_tail = &kept_head;

    ((lock_fn)txq_osi[OSI_SLOT(_mutex_lock)])(g_wifi_global_lock);

    for (;;) {
        uint32_t head = s_tx_cacheq[0];
        if (head == 0)
            break;

        struct net80211_ebuf *entry = word_address(head);
        struct net80211_ebuf **link = &entry->next;
        uint32_t next = load_word(link);

        s_tx_cacheq[0] = next;
        if (next == 0)
            s_tx_cacheq[1] = address_word(&s_tx_cacheq[0]);

        const struct net80211_txdesc *descriptor =
            word_address(load_word(&entry->txdesc));
        uint32_t entry_ifx = PP_TXDESC_IFX(load_word(&descriptor->control));

        if (entry_ifx == ifx) {
            ieee80211_recycle_cache_eb(entry);
        } else {
            store_word(link, 0);
            store_word(kept_tail, head);
            kept_tail = link;
        }
    }

    while (kept_head != 0) {
        void *queue_tail = word_address(s_tx_cacheq[1]);
        struct net80211_ebuf **link =
            &((struct net80211_ebuf *)word_address(kept_head))->next;
        uint32_t next = load_word(link);

        store_word(link, 0);
        store_word(queue_tail, kept_head);
        s_tx_cacheq[1] = address_word(link);
        kept_head = next;
    }

    ((lock_fn)txq_osi[OSI_SLOT(_mutex_unlock)])(g_wifi_global_lock);
    return 0;
}
