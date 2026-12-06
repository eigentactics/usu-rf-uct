/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ht.h"

extern const uint8_t *chm_get_home_channel(void);
extern void ieee80211_parse_htcap(uint8_t *, const uint8_t *);
extern void ieee80211_max_bandwidth_negotiation_process(uint8_t *);
extern void ieee80211_update_channel(uint8_t *);
extern void ic_set_sta(uint32_t, uint8_t *);
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

#define NODE_ADDR(node, member) \
    ((node) + offsetof(struct net80211_node, member))
#define VAP_ADDR(vap, member) \
    ((vap) + offsetof(struct net80211_vap, member))

static uint32_t load_u32(const uint8_t *p)
{
    uint32_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint8_t *load_ptr(const uint8_t *p)
{
    uint8_t *value;
    memcpy(&value, p, sizeof value);
    return value;
}

static void store_u32(uint8_t *p, uint32_t value)
{
    memcpy(p, &value, sizeof value);
}

void ieee80211_ht_updateparams(uint8_t *ni, const uint8_t *htcap,
                              const uint8_t *htinfo)
{
    const uint8_t *home = chm_get_home_channel();
    uint8_t *ic = ni != 0 ? load_ptr(NODE_ADDR(ni, vap)) : 0;

    if (ic == 0) {
        wifi_log(1, 0x800, 1, "%s %d\n", "ieee80211_ht.c", 0x9d7);
        for (;;) {
        }
    }

    ieee80211_parse_htcap(ni, htcap);

    if ((load_u32(VAP_ADDR(ic, htcaps)) & IEEE80211_HTCAP_SMPS_OFF) != 0) {
        unsigned smps = *NODE_ADDR(ni, htcap) & IEEE80211_HTCAP_SMPS_OFF;
        uint32_t flags = load_u32(NODE_ADDR(ni, flags));

        if (smps == 0)
            flags = (flags & ~UINT32_C(0x2000)) | UINT32_C(0x1000);
        else if (smps == 4)
            flags |= UINT32_C(0x3000);
        else
            flags &= ~UINT32_C(0x3000);

        store_u32(NODE_ADDR(ni, flags), flags);
    }

    if (htinfo[0] == 221)
        htinfo += 4;

    *NODE_ADDR(ni, ht_primary_chan) = htinfo[2];
    *NODE_ADDR(ni, ht_secondary_offset) = htinfo[3] & 3u;
    *NODE_ADDR(ni, ht_operation_mode) = htinfo[4] & 3u;
    *NODE_ADDR(ni, ht_basic_mcs_head) = htinfo[6] & 0x7fu;
    store_u32(NODE_ADDR(ni, flags),
              load_u32(NODE_ADDR(ni, flags)) |
                  NET80211_NODE_F_HT | IEEE80211_NODE_HTCOMPAT);

    ieee80211_max_bandwidth_negotiation_process(ni);

    unsigned info = htinfo[3];
    uint8_t secondary = 0;
    if ((info & 4u) != 0 &&
        (load_u32(VAP_ADDR(ic, flags_ht)) & IEEE80211_FHT_USEHT40) != 0) {
        uint8_t offset = *NODE_ADDR(ni, ht_secondary_offset);
        secondary = offset == 1 ? 1 : offset == 3 ? 2 : 0;
    }

    uint32_t flags = load_u32(NODE_ADDR(ni, flags));
    if ((info & 8u) != 0 &&
        (load_u32(VAP_ADDR(ic, flags_ht)) & UINT32_C(0x20000000)) != 0)
        flags |= UINT32_C(0x4000);
    else
        flags &= ~UINT32_C(0x4000);
    store_u32(NODE_ADDR(ni, flags), flags);

    if (NODE_ADDR(ni, chan)[1] != secondary) {
        NODE_ADDR(ni, chan)[1] = secondary;
        if (load_ptr(VAP_ADDR(ic, bss)) == ni) {
            wifi_log(1, 8, 5, "update channel");
            VAP_ADDR(ic, chan)[1] = secondary;
            ieee80211_update_channel(NODE_ADDR(ni, chan));
            ic_set_sta(1, ni);
        }
    }

    unsigned home_secondary = home[1];
    if (home_secondary != secondary && secondary != 0)
        wifi_log(1, 8, 5, "home channel=%d, new channel=%d",
                 home_secondary, (unsigned)secondary);
}

#undef VAP_ADDR
#undef NODE_ADDR
