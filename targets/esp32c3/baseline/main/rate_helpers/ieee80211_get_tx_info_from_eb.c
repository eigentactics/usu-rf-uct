/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"

/*
 * ESP-IDF v6.1.1 wifi_tx_info_t (esp_wifi_types_generic.h), the argument of
 * the raw 802.11 TX callback (esp_wifi_register_80211_tx_cb()).
 */
struct net80211_tx_info {
    uint8_t *des_addr;               /* +0x00: address 1 of the sent frame */
    uint8_t *src_addr;               /* +0x04: address 2 */
    uint32_t ifidx;                  /* +0x08: wifi_interface_t */
    uint8_t *data;                   /* +0x0c: frame, from the MAC header */
    uint8_t data_len;                /* +0x10 */
    uint32_t rate;                   /* +0x14: wifi_phy_rate_t */
    uint32_t tx_status;              /* +0x18: wifi_tx_status_t */
};

_Static_assert(offsetof(struct net80211_tx_info, ifidx) == 0x08, "ifidx");
_Static_assert(offsetof(struct net80211_tx_info, data) == 0x0c, "data");
_Static_assert(offsetof(struct net80211_tx_info, data_len) == 0x10, "data_len");
_Static_assert(offsetof(struct net80211_tx_info, rate) == 0x14, "rate");
_Static_assert(offsetof(struct net80211_tx_info, tx_status) == 0x18, "tx_status");
_Static_assert(sizeof(struct net80211_tx_info) == 28, "wifi_tx_info_t");

/* txdesc control bit 19: sent on the SoftAP interface. */
#define TXDESC_CONTROL_IFX_S 19
/* High byte of txdesc control: 1 once the frame was sent successfully. */
#define TXDESC_STATUS_OK 1u

void ieee80211_get_tx_info_from_eb(const struct net80211_ebuf *eb,
                                   struct net80211_tx_info *info)
{
    const struct net80211_txdesc *txdesc = eb->txdesc;

    info->ifidx = (txdesc->control >> TXDESC_CONTROL_IFX_S) & 1u;
    info->data_len = (uint8_t)(eb->len - 4u);

    uint32_t failed = ((const uint8_t *)&txdesc->control)[3] != TXDESC_STATUS_OK;
    uint8_t *frame = eb->desc->buf;
    info->tx_status = failed;

    uint32_t rate = txdesc->rate;
    uint32_t flags = txdesc->flags;
    info->data = frame;
    info->rate = rate;

    /* Same 8-byte header offset as ieee80211_is_bufferable_mmpdu(). */
    if ((flags & UINT32_C(0x00040000)) != 0)
        frame += 8u;

    info->des_addr = frame + offsetof(struct net80211_frame, addr1);
    info->src_addr = frame + offsetof(struct net80211_frame, addr2);
}
