/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include "net80211/ebuf.h"
#include "net80211/ht.h"
#include "net80211/ic.h"
#include "net80211/frame.h"
#include "net80211/output.h"

extern void wifi_get_macaddr(uint32_t, uint8_t *);
extern void wifi_log(int, int, int, const char *, ...);
extern struct net80211_ebuf *ic_ebuf_alloc(uint32_t, uint32_t, uint32_t);
extern struct net80211_ebuf *ieee80211_encap_esfbuf(void *, void *, uint32_t);

/* Keep the two address copies as calls to the external memcpy symbol. */
extern void *keep_alive_memcpy(void *, const void *, size_t) __asm__("memcpy");

/*
 * The 50-byte buffer is trimmed to the 14-byte Ethernet header that
 * ieee80211_encap_esfbuf() turns into an 802.11 data frame.
 */
#define KEEP_ALIVE_ALLOC   50u
#define KEEP_ALIVE_HEADROOM 36u

void *ieee80211_encap_keep_alive_data(uint32_t power_save)
{
    struct net80211_vap *vap = net80211_sta_vap();
    struct net80211_node *ni = (struct net80211_node *)vap;
    uint8_t mac[6];

    if (ni != NULL)
        ni = vap->bss;

    wifi_get_macaddr(0, mac);
    if (ni == NULL) {
        wifi_log(1, 64, 2, "tx action vendor, bss is null");
        return NULL;
    }

    struct net80211_ebuf *eb = ic_ebuf_alloc(0, 3, KEEP_ALIVE_ALLOC);
    if (eb == NULL) {
        wifi_log(1, 64, 2, "m f keep alive data for max idle\n");
        return NULL;
    }

    struct net80211_lldesc *desc = eb->desc;
    uint32_t control = desc->ctrl;
    uint8_t *data = desc->buf;

    desc->ctrl = (control & ~LLDESC_SIZE_M) |
                 ((control - KEEP_ALIVE_HEADROOM) & LLDESC_SIZE_M);
    uint16_t length = eb->len;
    desc->buf = data + KEEP_ALIVE_HEADROOM;
    eb->len = (uint16_t)(length - KEEP_ALIVE_HEADROOM);

    /* Ethernet header: destination = BSS, source = our STA MAC, EtherType 0x0800. */
    uint8_t *eth = data + KEEP_ALIVE_HEADROOM;
    eth[offsetof(struct net80211_ether_header, type)] = 8;
    eth[offsetof(struct net80211_ether_header, type) + 1] = 0;
    keep_alive_memcpy(eth + offsetof(struct net80211_ether_header, dst), ni->macaddr, 6);
    keep_alive_memcpy(eth + offsetof(struct net80211_ether_header, src), mac, 6);

    struct net80211_ebuf *result = ieee80211_encap_esfbuf(ni, eb, 7);
    if (result == NULL)
        return NULL;

    struct net80211_lldesc *result_desc = result->desc;
    uint32_t *tx_desc = result->ctrl;
    uint8_t *frame = result_desc->buf;

    /* txdesc cb_mask: the PM sleep- or wake-null done callback */
    uint32_t tx_value = NET80211_TX_CB_BIT(NET80211_TX_CB_PM_WAKE_NULL);
    if (power_save != 0) {
        frame[offsetof(struct net80211_frame, fc1)] |= IEEE80211_FC1_PWR_MGT;
        tx_value = NET80211_TX_CB_BIT(NET80211_TX_CB_PM_SLEEP_NULL);
    }
    tx_desc[offsetof(struct net80211_txdesc, cb_mask) / sizeof(uint32_t)] = tx_value;

    return result;
}
