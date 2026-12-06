/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ht.h"
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/scan.h"

/* Unsized byte views preserve the retail-like -Os instruction schedule. */
extern uint8_t ieee80211_update_channel_ic_bytes[] __asm__("g_ic");
extern uint8_t ieee80211_update_channel_scan_bytes[] __asm__("gScanStruct");
extern uint8_t *ieee80211_update_channel_nvs_bytes __asm__("g_wifi_nvs");
extern void **ieee80211_update_channel_osi_slots __asm__("g_osi_funcs_p");

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern uint8_t *chm_get_home_channel(void);
extern void chm_set_snd_chan(uint8_t *);
extern void chm_set_home_channel(uint8_t *);
extern void chm_set_current_channel(uint8_t *);
extern int ieee80211_is_40mhz_valid_bw(unsigned);
extern int ieee80211_has_ht40_bss(void);
extern void ieee80211_phy_init(uint8_t *, unsigned, unsigned);
extern void ieee80211_ht_deattach(uint8_t *);
extern void ieee80211_ht_attach(uint8_t *);
extern void ieee80211_set_phy_bw(unsigned, unsigned, unsigned);
extern unsigned ieee80211_phy_type_get(uint8_t *);
extern void ic_update_trc_params(unsigned, unsigned, unsigned, unsigned);

#define IC_ADDR(member) \
    (ieee80211_update_channel_ic_bytes + NET80211_IC_OFFSET(member))
#define VAP_ADDR(vap, member) \
    ((vap) + offsetof(struct net80211_vap, member))
#define NODE_ADDR(node, member) \
    ((node) + offsetof(struct net80211_node, member))
#define NVS_ADDR(member) \
    (ieee80211_update_channel_nvs_bytes + offsetof(struct wifi_nvs, member))

enum {
    VAP_FIRST_PEER = offsetof(struct net80211_vap, nodes) + sizeof(void *),
    VAP_EXT_PEER_ADJUST =
        offsetof(struct net80211_vap, nodes_ext) - VAP_FIRST_PEER -
        sizeof(void *) * (NET80211_AP_NODE_SLOTS - 1)
};

static uint8_t *load_pointer(const uint8_t *p)
{
    uint8_t *value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint16_t load_u16(const uint8_t *p)
{
    uint16_t value;
    memcpy(&value, p, sizeof value);
    return value;
}

static uint8_t *ap_peer(uint8_t *ap, unsigned index)
{
    size_t offset = VAP_FIRST_PEER + sizeof(void *) * (index - 1u);
    if (index > NET80211_AP_NODE_SLOTS - 1)
        offset += VAP_EXT_PEER_ADJUST;
    return load_pointer(ap + offset);
}

static int primary_fits_secondary(unsigned primary, unsigned secondary)
{
    if (secondary == 1u)
        return (uint8_t)(primary - 1u) <= 8u;
    if (secondary == 2u)
        return (uint8_t)(primary - 5u) <= 8u;
    return 0;
}

static void update_ap_channel(uint8_t *ap, uint8_t *channel)
{
    unsigned primary = channel[0];
    unsigned saved_mode = IC_ADDR(ap_phymode)[0];

    if ((uint8_t)(primary - 1u) > 13u) {
        wifi_log(1, 2048, 1, "%s %d\n",
                 "ieee80211_ht.c", 2225u);
        for (;;)
            ;
    }

    unsigned old_primary = VAP_ADDR(ap, chan)[0];
    unsigned old_secondary = VAP_ADDR(ap, chan)[1];
    int primary_changed = primary != old_primary;

    if (primary_changed)
        VAP_ADDR(ap, chan)[0] = (uint8_t)primary;

    if (old_secondary != 0u) {
        unsigned secondary = channel[1];

        if (secondary == 0u) {
            if (!primary_changed)
                return;
            chm_set_snd_chan(VAP_ADDR(ap, chan));
        } else if (secondary == old_secondary) {
            if (!primary_changed)
                return;
        } else {
            VAP_ADDR(ap, chan)[1] = (uint8_t)secondary;
        }
    } else if (!primary_changed) {
        return;
    }

    wifi_log(1, 16384, 3, "ap channel adjust o:%u,%u n:%u,%u",
             old_primary, old_secondary,
             (unsigned)VAP_ADDR(ap, chan)[0],
             (unsigned)VAP_ADDR(ap, chan)[1]);

    if (VAP_ADDR(ap, chan)[0] == 14u) {
        *VAP_ADDR(ap, phymode) = 1;
        VAP_ADDR(ap, chan)[1] = 0;
        ieee80211_phy_init(ap, 1, 1);
        ieee80211_ht_deattach(ap);
        ieee80211_set_phy_bw(1, 1, 1);
    }

    primary = VAP_ADDR(ap, chan)[0];
    if (old_primary == 14u && saved_mode != 1u) {
        unsigned phy_arg = 1u + (primary > old_primary);
        *VAP_ADDR(ap, phymode) = (uint8_t)saved_mode;
        ieee80211_phy_init(ap, phy_arg, saved_mode);
        if (saved_mode == 3u)
            ieee80211_ht_attach(ap);

        unsigned secondary = channel[1];
        if (secondary != 0u) {
            VAP_ADDR(ap, chan)[1] = (uint8_t)secondary;
            ieee80211_set_phy_bw(1, 2, phy_arg);
        }
    }

    if (!ieee80211_is_40mhz_valid_bw(VAP_ADDR(ap, chan)[0])) {
        wifi_log(1, 4, 3, "40Mhz not supported, updated bw to 20Mhz");
        VAP_ADDR(ap, chan)[1] = 0;
    }

    for (unsigned i = 1; i <= *NVS_ADDR(ap_max_conn); ++i) {
        uint8_t *peer = ap_peer(ap, i);
        if (peer == NULL || load_u16(NODE_ADDR(peer, associd)) == 0)
            continue;

        unsigned ap_primary = VAP_ADDR(ap, chan)[0];
        unsigned peer_secondary = NODE_ADDR(peer, chan)[1];
        NODE_ADDR(peer, chan)[0] = (uint8_t)ap_primary;
        unsigned ap_secondary = VAP_ADDR(ap, chan)[1];

        if (!primary_fits_secondary(ap_primary, peer_secondary))
            continue;

        NODE_ADDR(peer, chan)[1] = (uint8_t)ap_secondary;
        if (ap_secondary == 0u) {
            unsigned phy_type = (uint8_t)ieee80211_phy_type_get(peer);
            unsigned trc_field = *NODE_ADDR(peer, htparam);
            unsigned assoc_id_low = *NODE_ADDR(peer, associd);
            ic_update_trc_params(1, assoc_id_low, phy_type, trc_field);
        }
    }
}

static void reconcile_ap_peers(uint8_t *ap)
{
    unsigned limit = *NVS_ADDR(ap_max_conn);

    for (unsigned i = 1; i <= limit; ++i) {
        uint8_t *peer = ap_peer(ap, i);
        if (peer == NULL || load_u16(NODE_ADDR(peer, associd)) == 0)
            continue;

        unsigned secondary = NODE_ADDR(peer, chan)[1];
        if ((secondary == 1u || secondary == 2u) &&
            primary_fits_secondary(NODE_ADDR(peer, chan)[0], secondary) &&
            VAP_ADDR(ap, chan)[1] == 0u) {
            NODE_ADDR(peer, chan)[1] = 0;
            continue;
        }

        if ((load_u16(NODE_ADDR(peer, htcap)) &
             IEEE80211_HTCAP_CHWIDTH40) != 0u && secondary == 0u) {
            unsigned ap_secondary = VAP_ADDR(ap, chan)[1];
            if ((ap_secondary == 1u || ap_secondary == 2u) &&
                primary_fits_secondary(VAP_ADDR(ap, chan)[0], ap_secondary))
                NODE_ADDR(peer, chan)[1] = (uint8_t)ap_secondary;
        }
    }
}

void ieee80211_update_channel(uint8_t *requested)
{
    uint8_t *home = chm_get_home_channel();
    _Alignas(2) uint8_t next_home[2] = {0, 0};
    uint8_t *saved_ap = load_pointer(IC_ADDR(ap_vif));
    uint8_t *saved_sta = load_pointer(IC_ADDR(sta_vif));

    if (requested != NULL && requested[1] != 0u &&
        !ieee80211_is_40mhz_valid_bw(requested[0])) {
        wifi_log(1, 4, 2, "40Mhz not supported, updated bw to 20Mhz");
        requested[1] = 0;
    }

    uint8_t *ap = load_pointer(IC_ADDR(ap_vif));
    uint8_t *sta = load_pointer(IC_ADDR(sta_vif));
    if (ap != NULL) {
        uint8_t *channel = requested;
        if (channel == NULL && sta != NULL) {
            uint8_t *bss = load_pointer(VAP_ADDR(sta, bss));
            if (bss != NULL && load_pointer(VAP_ADDR(sta, state)) != NULL)
                channel = NODE_ADDR(bss, chan);
        }
        if (channel != NULL)
            update_ap_channel(ap, channel);
    }

    if (saved_ap != NULL)
        reconcile_ap_peers(saved_ap);

    next_home[1] = 0;
    unsigned callback_primary;
    if (saved_ap != NULL) {
        next_home[0] = VAP_ADDR(saved_ap, chan)[0];
        callback_primary = next_home[0];
    } else if (saved_sta != NULL) {
        next_home[0] = VAP_ADDR(saved_sta, chan)[0];
        callback_primary = requested != NULL ? next_home[0] : 0u;
    } else {
        return;
    }

    if (ieee80211_has_ht40_bss()) {
        unsigned ap_secondary = saved_ap != NULL
                                    ? VAP_ADDR(saved_ap, chan)[1]
                                    : 0u;
        if ((ap_secondary == 1u || ap_secondary == 2u) &&
            primary_fits_secondary(VAP_ADDR(saved_ap, chan)[0],
                                   ap_secondary)) {
            next_home[1] = (uint8_t)ap_secondary;
        } else if (saved_sta != NULL) {
            uint8_t *bss = load_pointer(VAP_ADDR(saved_sta, bss));
            if (bss != NULL)
                next_home[1] = NODE_ADDR(bss, chan)[1];
        }
    } else if (requested != NULL) {
        unsigned secondary = requested[1];
        if ((secondary == 1u || secondary == 2u) &&
            primary_fits_secondary(requested[0], secondary))
            next_home[1] = (uint8_t)secondary;
    }

    typedef void (*channel_callback)(unsigned, unsigned);
    channel_callback callback =
        (channel_callback)ieee80211_update_channel_osi_slots[
            offsetof(struct wifi_osi_funcs, _coex_wifi_channel_set) /
            sizeof(void *)];
    callback(callback_primary, callback_primary != 0u ? next_home[1] : 0u);

    unsigned new_primary = next_home[0];
    unsigned old_primary = home[0];
    unsigned new_secondary = next_home[1];
    unsigned old_secondary = home[1];
    if (new_primary == old_primary && new_secondary == old_secondary)
        return;

    unsigned ap_primary = saved_ap != NULL
                              ? VAP_ADDR(saved_ap, chan)[0] : 255u;
    unsigned ap_secondary = saved_ap != NULL
                                ? VAP_ADDR(saved_ap, chan)[1] : 255u;
    unsigned sta_primary = saved_sta != NULL
                               ? VAP_ADDR(saved_sta, chan)[0] : 255u;
    unsigned sta_secondary = saved_sta != NULL
                                 ? VAP_ADDR(saved_sta, chan)[1] : 255u;
    unsigned nvs_field = *NVS_ADDR(ap_chan);

    wifi_log(1, 4, 3,
             "new:<%d,%d>, old:<%d,%d>, ap:<%d,%d>, sta:<%d,%d>, prof:%d, snd_ch_cfg:0x%x",
             new_primary, new_secondary, old_primary, old_secondary,
             ap_primary, ap_secondary, sta_primary, sta_secondary, nvs_field, 0u);

    chm_set_home_channel(next_home);
    if ((*((uint8_t *)ieee80211_update_channel_scan_bytes +
           offsetof(struct net80211_scan, ss_state)) &
         NET80211_SCAN_SS_RUNNING) != 0u)
        wifi_log(1, 8, 3, "scan in process, ignore set current channel");
    else
        chm_set_current_channel(next_home);
}

#undef NVS_ADDR
#undef NODE_ADDR
#undef VAP_ADDR
#undef IC_ADDR
