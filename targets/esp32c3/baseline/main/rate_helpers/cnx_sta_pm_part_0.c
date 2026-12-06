/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/frame.h"
#include "net80211/node.h"
#include "net80211/wifi_defs.h"

extern void pm_start(uint32_t, uint32_t, void *, uint32_t,
                     uint32_t, uint32_t, uint32_t);
extern void pm_set_bss_max_idle(uint16_t);
extern void pm_enable_keep_alive_timer(void);

void cnx_sta_pm_part0(uint8_t *) __asm__("cnx_sta_pm.part.0");

static uint16_t load_u16(const uint8_t *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

void cnx_sta_pm_part0(uint8_t *bss)
{
    uint32_t aid = load_u16(
        bss + offsetof(struct net80211_node, associd)) & IEEE80211_AID_MASK;
    uint32_t bss_tsf_lo = load_u32(
        bss + offsetof(struct net80211_node, bss_tsf[0]));
    uint32_t bss_tsf_hi = load_u32(
        bss + offsetof(struct net80211_node, bss_tsf[1]));
    uint32_t local_tsf = load_u32(
        bss + offsetof(struct net80211_node, local_tsf));
    uint32_t beacon_interval = load_u16(
        bss + offsetof(struct net80211_node, intval));

    pm_start(WIFI_IF_STA, aid,
             bss + offsetof(struct net80211_node, macaddr),
             beacon_interval, local_tsf, bss_tsf_lo, bss_tsf_hi);
    pm_set_bss_max_idle(load_u16(
        bss + offsetof(struct net80211_node, max_idle_period)));
    pm_enable_keep_alive_timer();
}
