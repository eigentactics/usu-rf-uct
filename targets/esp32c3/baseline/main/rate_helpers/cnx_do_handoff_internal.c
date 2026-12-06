/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/cnx.h"

extern void wifi_log(int, int, int, const char *, ...);
extern void *cnx_rc_search(const uint8_t *);
extern int cnx_connect_to_bss(void *);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

int cnx_do_handoff_internal(const uint8_t *bssid)
{
    uint8_t *rc = cnx_rc_search(bssid);
    if (rc == 0) {
        wifi_log(1, 5, 1, "failed to get bss for bssid=%02x:%02x:%02x:%02x:%02x:%02x",
                 (unsigned)bssid[0], (unsigned)bssid[1], (unsigned)bssid[2],
                 (unsigned)bssid[3], (unsigned)bssid[4], (unsigned)bssid[5]);
        return 1;
    }

    wifi_log(1, 5, 4, "going for connection with bssid=%02x:%02x:%02x:%02x:%02x:%02x",
             (unsigned)rc[offsetof(struct net80211_node, macaddr) + 0],
             (unsigned)rc[offsetof(struct net80211_node, macaddr) + 1],
             (unsigned)rc[offsetof(struct net80211_node, macaddr) + 2],
             (unsigned)rc[offsetof(struct net80211_node, macaddr) + 3],
             (unsigned)rc[offsetof(struct net80211_node, macaddr) + 4],
             (unsigned)rc[offsetof(struct net80211_node, macaddr) + 5]);

    int result = cnx_connect_to_bss(rc);
    if (result == 0) {
        volatile alias_u32 *flags = (volatile alias_u32 *)(void *)(
            NET80211_CNX_BYTES + NET80211_CNX_OFFSET(flags));
        *flags &= ~NET80211_CNX_F_CONNECTING;
    } else if (result == 1) {
        volatile alias_u32 *flags =
            (volatile alias_u32 *)(void *)(NET80211_CNX_BYTES +
                                           NET80211_CNX_OFFSET(handoff_flags));
        *flags |= NET80211_CNX_HANDOFF_COMPLETE;
    }

    return result;
}
