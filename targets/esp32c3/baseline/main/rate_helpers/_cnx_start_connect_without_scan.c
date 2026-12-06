/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/cnx.h"
#include "net80211/scan.h"
#include "net80211/vap.h"

extern void wifi_log(int, int, int, const char *, ...);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static uint8_t *load_sta(void)
{
    return (uint8_t *)(uintptr_t)*(volatile alias_u32 *)(
        NET80211_IC_BYTES + NET80211_IC_OFFSET(sta_vif));
}

void _cnx_start_connect_without_scan(void)
{
    uint8_t *sta = load_sta();

    wifi_log(1, 4, 4, "connect status %d -> %d",
             (int)sta[offsetof(struct net80211_vap, connect_status)],
             NET80211_CONNECT_STATUS_CONNECTING);

    sta = load_sta();
    ((volatile uint8_t *)sta)
        [offsetof(struct net80211_vap, connect_status)] =
            NET80211_CONNECT_STATUS_CONNECTING;

    volatile alias_u32 *sta_flags =
        (volatile alias_u32 *)(sta + offsetof(struct net80211_vap, flags));
    *sta_flags = *sta_flags & ~UINT32_C(0x40);

    volatile alias_u32 *mgr_flags = (volatile alias_u32 *)(
        NET80211_CNX_BYTES + NET80211_CNX_OFFSET(flags));
    *mgr_flags = *mgr_flags | NET80211_CNX_F_CONNECTING;

    ((volatile uint8_t *)&gScanStruct)
        [offsetof(struct net80211_scan, priority)] = 2;
}
