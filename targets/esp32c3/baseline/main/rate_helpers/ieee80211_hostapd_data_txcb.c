/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/node.h"
#include "pp/mac_regs.h"

extern struct net80211_node *cnx_node_search(const uint8_t *);

typedef uint32_t alias_u32 __attribute__((__may_alias__));

static inline uint32_t load_u32(const uint8_t *p)
{
    return *(const alias_u32 *)p;
}

/* Mesh SoftAP: refresh the receiver's last_rx_time when a data frame TX completes with status 1. */
void ieee80211_hostapd_data_txcb(uint8_t *eb)
{
    if (g_ic.ap_vif == NULL || g_ic.mesh_enabled == 0 || eb == 0)
        return;

    const uint8_t *desc = (const uint8_t *)(uintptr_t)load_u32(eb + 4);
    const uint8_t *frame = (const uint8_t *)(uintptr_t)load_u32(desc + 4);
    struct net80211_node *ni = cnx_node_search(frame + 4);
    if (ni == 0)
        return;

    if (ni->associd == 0 && (ni->flags & UINT32_C(0x20000)) != 0)
        return;

    const uint8_t *status = (const uint8_t *)(uintptr_t)load_u32(eb + 44);
    if (status[19] != 1)
        return;

    ni->last_rx_time = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
}
