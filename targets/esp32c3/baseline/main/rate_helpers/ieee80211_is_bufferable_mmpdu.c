/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/action.h"
#include "net80211/ebuf.h"
#include "net80211/frame.h"

/*
 * May this management frame wait in a power-save queue? Disassociation,
 * Deauthentication and every Action frame except an SA Query Response are
 * bufferable; data and control frames are not management MMPDUs.
 */
int ieee80211_is_bufferable_mmpdu(const struct net80211_ebuf *eb)
{
    uint32_t flags = eb->txdesc->flags;
    const uint8_t *frame = eb->desc->buf;

    if (flags & UINT32_C(0x40000))
        frame += 8;

    unsigned fc = frame[0];
    if (fc & IEEE80211_FC0_TYPE_MASK)
        return 0;

    /* (subtype + 0x60) & 0xd0 is zero exactly for 0xa0 and 0xc0. */
    unsigned subtype = fc & IEEE80211_FC0_SUBTYPE_MASK;
    if (((subtype + 0x60u) & 0xd0u) == 0)
        return 1;                   /* IEEE80211_FC0_SUBTYPE_DISASSOC / _DEAUTH */
    if (subtype != 0xd0u)           /* Action */
        return 0;

    /* txdesc flag bit 0, set by offchan_txop_start() for protected frames,
       adds the 8-byte CCMP header. */
    const uint8_t *action = frame + sizeof(struct net80211_frame) + ((flags & 1u) << 3);
    return action[0] != IEEE80211_ACTION_CAT_SA_QUERY ||
           action[1] != IEEE80211_ACTION_SA_QUERY_RESPONSE;
}
