/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "core/wifi_menuconfig.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"

/* Unsized byte aliases preserve the retail -Os instruction schedule. */
extern uint8_t softap_start_ic[] __asm__("g_ic");
extern uint8_t *softap_start_nvs __asm__("g_wifi_nvs");
extern uint8_t beacon_send_start_flag;
extern uint8_t TmpSTAAPCloseAP;
extern uint32_t g_deauth_mac_list[3];
extern uint32_t g_sa_query_mac_list[3];
extern uint32_t g_auth_mac_list[3];
extern uint32_t g_assoc_mac_list[3];

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);
extern void wifi_set_default_ssid(void);
extern void ic_set_beacon_int(uint32_t);
extern void ic_set_vif(uint32_t, uint32_t, uint32_t, uint32_t,
                       uint32_t, uint32_t);
extern uint32_t chm_get_current_band(void);
extern void chm_set_snd_chan(void *);
extern uint8_t *wifi_nvs_get(void);
extern int wifi_nvs_set(uint8_t, uintptr_t, uint8_t);
extern void ieee80211_adjust_2nd_chan(void);
extern int wifi_nvs_commit(void);
extern void ieee80211_phy_init(void *, uint32_t, uint32_t);
extern void ieee80211_ht_deattach(void *);
extern void ieee80211_set_phy_bw(uint32_t, uint32_t, uint32_t);
extern int ieee80211_is_40mhz_valid_bw(uint8_t);
extern void chm_set_home_channel(void *);
extern void chm_set_current_channel(void *);
extern void ieee80211_hostap_attach(void *);
extern void ieee80211_update_channel(void *);
extern void wifi_event_post(uint32_t, void *, uint32_t);

/*
 * The listing gives relocations but not the bytes of these three formats.
 * These defaults preserve the call sites and argument values, not the exact
 * log text. Replace them with the retail literals for exact logging.
 */
#ifndef SOFTAP_LOG_AP_CHANNEL
#define SOFTAP_LOG_AP_CHANNEL "<MESH AP>adjust channel:%d, secondary channel offset:%d(%s)"
#endif
#ifndef SOFTAP_LOG_INVALID_BW
#define SOFTAP_LOG_INVALID_BW "softAP updated bw to 20Mhz"
#endif
#ifndef SOFTAP_LOG_SHARED_CHANNEL
#define SOFTAP_LOG_SHARED_CHANNEL "<MESH STA>adjust channel:%d, secondary channel offset:%d(%s)"
#endif

_Static_assert(sizeof(void *) == 4, "wifi_softap_start requires ILP32");
_Static_assert(sizeof(int) == 4, "wifi_softap_start requires 32-bit int");

/* The retail word and halfword fields are naturally aligned. */
typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

static inline uint32_t load_u32(const uint8_t *p)
{
    return *(const alias_u32 *)p;
}

static inline uint16_t load_u16(const uint8_t *p)
{
    return *(const alias_u16 *)p;
}

static inline void store_u16(uint8_t *p, uint16_t value)
{
    *(alias_u16 *)p = value;
}

static inline uint8_t *load_ptr(const uint8_t *p)
{
    return (uint8_t *)(uintptr_t)load_u32(p);
}

static inline void reset_mac_list(uint32_t list[3])
{
    list[0] = 0;
    list[2] = 0;
    list[1] = (uint32_t)(uintptr_t)&list[0];
}

int wifi_softap_start(void)
{
    uint8_t *ap = load_ptr(
        softap_start_ic + offsetof(struct ieee80211com, ap_vif));
    if (ap == 0)
        return 0x3007;
    if (ap[offsetof(struct net80211_vap, started)] &
        NET80211_VAP_AP_STARTED)
        return 0;

    uint8_t *sta = load_ptr(
        softap_start_ic + offsetof(struct ieee80211com, sta_vif));
    uint8_t vif_flags =
        softap_start_ic[offsetof(struct ieee80211com, no_11b_rate)];
    uint8_t beacon_flags = beacon_send_start_flag;
    if (beacon_flags & 1u) {
        beacon_send_start_flag = beacon_flags | 2u;
        return 0;
    }

    if (load_u32(softap_start_nvs +
                 offsetof(struct wifi_nvs, ap_ssid)) +
            1u <=
        1u)
        wifi_set_default_ssid();

    ic_set_beacon_int(
        (load_u16(softap_start_nvs +
                  offsetof(struct wifi_nvs, bcn_interval)) /
         100u) *
        0x19000u);
    ic_set_vif(
        1, 0,
        (uint32_t)(uintptr_t)(softap_start_ic +
                              offsetof(struct ieee80211com, ap_mac)),
        1, (vif_flags >> 5) & 1u,
        softap_start_ic[offsetof(struct ieee80211com, espnow_init_flag)]);

    uint32_t config =
        load_u32(softap_start_nvs +
                 offsetof(struct wifi_nvs, ap_sndchan));
    uint8_t *bss =
        load_ptr(ap + offsetof(struct net80211_vap, nodes));
    bss[offsetof(struct net80211_node, pmf_enabled)] =
        (config & 0x00ffff00u) != 0;

    int use_sta_channel =
        sta != 0 &&
        load_u32(sta + offsetof(struct net80211_vap, state)) >=
            NET80211_S_AUTH;
    uint32_t band = chm_get_current_band();
    unsigned band_index = band == 1u ? 0u : 1u;
    unsigned secondary_offset =
        band == 1u ? offsetof(struct wifi_nvs, ap_sndchan)
                   : offsetof(struct wifi_nvs, ap_sndchan5g);
    uint8_t *channel = ap + offsetof(struct net80211_vap, chan);
    uint8_t primary;
    uint8_t secondary;
    const uint8_t *nvs;

    if (!use_sta_channel) {
        nvs = softap_start_nvs;
        primary = nvs[band == 1u ? offsetof(struct wifi_nvs, ap_chan)
                                 : offsetof(struct wifi_nvs, ap_chan5g)];
        channel[0] = primary;

        if (softap_start_ic[offsetof(struct ieee80211com, ap_phymode) +
                            band_index] != 3 ||
            softap_start_ic[offsetof(struct ieee80211com, ap_phybw) +
                            band_index] != 2) {
            channel[1] = 0;
            goto configure_ap_channel;
        }

        if (load_u32(softap_start_ic +
                     offsetof(struct ieee80211com, mesh_enabled)) == 0) {
            channel[1] = nvs[secondary_offset] == 1 ? 1 : 2;
            goto configure_ap_channel;
        }
    } else {
        primary = sta[offsetof(struct net80211_vap, chan)];
        channel[1] = 0;
        channel[0] = primary;

        if (softap_start_ic[offsetof(struct ieee80211com, ap_phymode) +
                            band_index] != 3 ||
            softap_start_ic[offsetof(struct ieee80211com, ap_phybw) +
                            band_index] != 2)
            goto attach;

        secondary = sta[offsetof(struct net80211_vap, chan) + 1];
        if (secondary != 0) {
            channel[1] = secondary;
            goto attach;
        }

        if (load_u32(softap_start_ic +
                     offsetof(struct ieee80211com, mesh_enabled)) == 0) {
            chm_set_snd_chan(channel);
            goto attach;
        }

        nvs = softap_start_nvs;
    }

    secondary = nvs[secondary_offset];
    channel[1] = secondary;
    if (secondary == 1) {
        if ((uint8_t)(primary - 1) > 8)
            chm_set_snd_chan(channel);
    } else if (secondary == 2) {
        if ((uint8_t)(primary - 5) > 8)
            chm_set_snd_chan(channel);
    } else {
        chm_set_snd_chan(channel);
    }

    if (use_sta_channel)
        ieee80211_update_channel(channel);

    {
        uint8_t *saved_nvs = wifi_nvs_get();
        uint8_t saved_primary = channel[0];
        uint8_t persist =
            softap_start_ic[offsetof(struct ieee80211com, storage)] == 0;
        saved_nvs[offsetof(struct wifi_nvs, ap_chan)] = saved_primary;

        int rc = wifi_nvs_set(26, saved_primary, persist);
        if (rc != 0)
            return rc;

        ieee80211_adjust_2nd_chan();
        softap_start_ic[offsetof(struct ieee80211com,
                                 beacon_update_pending)] = 1;
        rc = wifi_nvs_commit();
        if (rc != 0)
            return rc;
    }

    primary = channel[0];
    secondary = channel[1];
    {
        const char *direction =
            softap_start_nvs[secondary_offset] == 1 ? "40U" : "40D";
        wifi_log(1, 0x4001, 2,
                 use_sta_channel ? SOFTAP_LOG_SHARED_CHANNEL
                                 : SOFTAP_LOG_AP_CHANNEL,
                 (unsigned)primary, (unsigned)secondary, direction);
    }
    if (use_sta_channel)
        goto attach;

configure_ap_channel:
    if (channel[0] == 14) {
        ap[offsetof(struct net80211_vap, phymode)] = 1;
        channel[1] = 0;
        ieee80211_phy_init(ap, 1, 1);
        ieee80211_ht_deattach(ap);
        ieee80211_set_phy_bw(1, 1, 1);
    }

    if (channel[1] != 0 && !ieee80211_is_40mhz_valid_bw(channel[0])) {
        channel[1] = 0;
        wifi_log(1, 0x4001, 2, SOFTAP_LOG_INVALID_BW);
    }

    chm_set_home_channel(channel);
    chm_set_current_channel(channel);

attach:
    if (g_wifi_menuconfig.feature_caps & WIFI_MENUCONFIG_BSS_MAX_IDLE) {
        const uint8_t *ftm_nvs = softap_start_nvs;
        uint16_t ftm_value =
            load_u16(ftm_nvs + offsetof(struct wifi_nvs, ap_bssmaxidle));
        ap[offsetof(struct net80211_vap, max_idle_enable)] = ftm_value != 0;
        store_u16(ap + offsetof(struct net80211_vap, max_idle_period),
                  ftm_value);
        ap[offsetof(struct net80211_vap, max_idle_protected_keepalive)] =
            ftm_nvs[offsetof(struct wifi_nvs, ap_pro_keep_a)] != 0 &&
            ftm_value != 0 &&
            ftm_nvs[offsetof(struct wifi_nvs, ap_authmode)] != 0;
    }

    ieee80211_hostap_attach(softap_start_ic);
    TmpSTAAPCloseAP = 0;
    ap[offsetof(struct net80211_vap, started)] |=
        NET80211_VAP_AP_STARTED;
    reset_mac_list(g_deauth_mac_list);
    reset_mac_list(g_sa_query_mac_list);
    reset_mac_list(g_auth_mac_list);
    reset_mac_list(g_assoc_mac_list);
    wifi_event_post(12, 0, 0);
    return 0;
}
