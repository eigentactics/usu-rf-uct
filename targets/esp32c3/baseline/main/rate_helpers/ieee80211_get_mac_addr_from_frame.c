/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ebuf.h"
#include "net80211/frame.h"

/*
 * Address 1 of the frame in an ebuf; txdesc flag 0x40000 puts the 802.11
 * header 8 bytes further in (as in ieee80211_is_bufferable_mmpdu()).
 */
uint8_t *ieee80211_get_mac_addr_from_frame(struct net80211_ebuf *eb)
{
    if (eb == NULL)
        return NULL;

    uint32_t flags = eb->txdesc->flags;
    uint8_t *frame = eb->desc->buf;

    return frame + ((flags & UINT32_C(0x00040000)) ? 8u + offsetof(struct net80211_frame, addr1)
                                                    : offsetof(struct net80211_frame, addr1));
}
