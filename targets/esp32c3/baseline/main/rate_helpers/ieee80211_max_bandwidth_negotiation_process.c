/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ht.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"

/* Unsized byte views preserve the retail-like -Os instruction schedule. */
extern uint8_t max_bw_ic_bytes[] __asm__("g_ic");
extern uint8_t *max_bw_nvs_bytes __asm__("g_wifi_nvs");
extern int ieee80211_is_40mhz_valid_bw(uint8_t);

#define IC_ADDR(member) \
    (max_bw_ic_bytes + NET80211_IC_OFFSET(member))
#define NODE_ADDR(node, member) \
    ((node) + offsetof(struct net80211_node, member))
#define NVS_ADDR(member) \
    (max_bw_nvs_bytes + offsetof(struct wifi_nvs, member))
#define VAP_ADDR(vap, member) \
    ((vap) + offsetof(struct net80211_vap, member))

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void store_u32(uint8_t *p, uint32_t value)
{
    memcpy(p, &value, sizeof value);
}

void ieee80211_max_bandwidth_negotiation_process(uint8_t *entry)
{
    const uint32_t ht40_flags = IEEE80211_FHT_USEHT40 |
                                IEEE80211_FHT_SHORTGI40;
    uint32_t owner_addr = load_u32(NODE_ADDR(entry, vap));

    if (owner_addr != load_u32(IC_ADDR(sta_vif)))
        return;

    uint8_t *owner = (uint8_t *)(uintptr_t)owner_addr;
    uint8_t channel = NODE_ADDR(entry, chan)[0];
    unsigned upper_band = channel > 14;
    int enabled = NVS_ADDR(sta_maxbw2g)[upper_band] != 0;
    int capable = enabled &&
                  (load_u32(VAP_ADDR(owner, flags_ht)) & IEEE80211_FHT_HT) != 0;

    if (capable && ieee80211_is_40mhz_valid_bw(channel) != 0) {
        store_u32(VAP_ADDR(owner, flags_ht),
                  load_u32(VAP_ADDR(owner, flags_ht)) | ht40_flags);
        unsigned slot = (owner_addr == load_u32(IC_ADDR(sta_vif))
                             ? NET80211_IC_OFFSET(sta_phybw)
                             : NET80211_IC_OFFSET(ap_phybw)) + upper_band;
        max_bw_ic_bytes[slot] = 2;
        return;
    }

    unsigned config_offset;
    if (upper_band) {
        config_offset = (!enabled || owner_addr == load_u32(IC_ADDR(sta_vif)))
                            ? offsetof(struct wifi_nvs, sta_phybw5g)
                            : offsetof(struct wifi_nvs, ap_phybw5g);
    } else {
        config_offset = ((enabled && !capable) ||
                         owner_addr == load_u32(IC_ADDR(sta_vif)))
                            ? offsetof(struct wifi_nvs, sta_phybw)
                            : offsetof(struct wifi_nvs, ap_phybw);
    }

    if (max_bw_nvs_bytes[config_offset] != 1)
        return;

    uint32_t flags = load_u32(VAP_ADDR(owner, flags_ht));
    if ((flags & ht40_flags) != 0)
        store_u32(VAP_ADDR(owner, flags_ht), flags & ~ht40_flags);

    unsigned slot = (owner_addr == load_u32(IC_ADDR(sta_vif))
                         ? NET80211_IC_OFFSET(sta_phybw)
                         : NET80211_IC_OFFSET(ap_phybw)) + upper_band;
    if (max_bw_ic_bytes[slot] != 1)
        max_bw_ic_bytes[slot] = 1;
}

#undef VAP_ADDR
#undef NVS_ADDR
#undef NODE_ADDR
#undef IC_ADDR
