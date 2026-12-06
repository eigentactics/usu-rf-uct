/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "espnow/espnow.h"
#include "net80211/chm.h"
#include "net80211/vap.h"

extern uint8_t *chm_get_current_channel(void);
extern unsigned chm_get_band_from_chan(unsigned channel);

/* Keep these as external calls even when building with builtins enabled. */
extern void *mt_copy(void *, const void *, size_t) __asm__("memcpy");
extern int mt_compare(const void *, const void *, size_t) __asm__("memcmp");

/* wifi_phy_mode_t */
enum {
    WIFI_PHY_MODE_11G = 2,
    WIFI_PHY_MODE_11A = 3,
    WIFI_PHY_MODE_HT40 = 5,
    WIFI_PHY_MODE_HE20 = 6,
};

/* wifi_phy_rate_t: 0..15 are the 11b/11g rates, MCS rates start at 16. */
#define MT_RATE_LEGACY_MAX 15

/* NVS bandwidth value for HT40 (wifi_bandwidth_t WIFI_BW_HT40). */
#define MT_NVS_PHYBW_HT40 2

static int mt_rate_error(struct wifi_osi_funcs *osi, int result, const char *format)
{
    static const char tag[] = ESPNOW_TAG;

    if (osi != NULL) {
        void (*log_write)(unsigned int, const char *, const char *, ...) = osi->_log_write;
        if (log_write != NULL) {
            unsigned timestamp = osi->_log_timestamp();
            log_write(1, tag, format, timestamp, tag);
        }
    }
    return result;
}

/*
 * Check the requested rate against the peer's interface and channel and
 * attach a copy of it to the peer (mt_peer.rate_config). A phymode of
 * WIFI_PHY_MODE_LR (0) skips the checks; esp_now_set_peer_rate_config()
 * validated it already.
 */
int mt_set_peer_rate_config(const struct esp_now_peer_info *peer,
                            const struct esp_now_rate_config *config)
{
    if (config == NULL || peer == NULL)
        return ESP_ERR_ESPNOW_ARG;

    if (config->phymode != 0) {
        const struct net80211_vap *iface = (const struct net80211_vap *)(
            peer->ifidx == WIFI_IF_AP ? g_ic.ap_vif : g_ic.sta_vif);
        if (iface == NULL)
            return ESP_ERR_ESPNOW_INTERNAL;

        unsigned channel = peer->channel;
        if (channel == 0)
            channel = chm_get_current_channel()[0];

        /* net80211_vap.phymode, compared numerically as the retail body does. */
        unsigned capability = iface->phymode;
        uint32_t mode = config->phymode;

        if (channel <= CHM_CHANNEL_MAX) {
            /* 2.4 GHz: 11A and VHT20 (mode & ~4 == 3) are rejected. */
            if ((capability <= 2 && mode > WIFI_PHY_MODE_11G) ||
                (mode & ~4u) == WIFI_PHY_MODE_11A)
                goto invalid_mode;

            uint32_t rate = config->rate;
            if ((mode <= WIFI_PHY_MODE_11G && rate > MT_RATE_LEGACY_MAX) ||
                (mode > WIFI_PHY_MODE_11G && rate <= MT_RATE_LEGACY_MAX))
                goto invalid_rate;
        } else {
            if (capability > 4 && mode <= WIFI_PHY_MODE_11G)
                goto invalid_mode;

            if (mode == WIFI_PHY_MODE_11A) {
                if (config->rate - 8u > 7u)
                    goto invalid_rate;
            } else if (mode > WIFI_PHY_MODE_11A && config->rate <= MT_RATE_LEGACY_MAX) {
                goto invalid_rate;
            }
        }

        unsigned band = chm_get_band_from_chan(channel);
        capability = iface->phymode;
        mode = config->phymode;

        if (capability == 3 && mode > WIFI_PHY_MODE_HT40)
            goto invalid_mode;

        if (mode == WIFI_PHY_MODE_HT40) {
            uint32_t ifindex = peer->ifidx;
            uint8_t phybw;

            if (band == 1)
                phybw = ifindex == WIFI_IF_AP ? g_wifi_nvs->ap_phybw
                                              : g_wifi_nvs->sta_phybw;
            else
                phybw = ifindex == WIFI_IF_AP ? g_wifi_nvs->ap_phybw5g
                                              : g_wifi_nvs->sta_phybw5g;

            if (phybw != MT_NVS_PHYBW_HT40)
                return mt_rate_error(
                    g_osi_funcs_p, ESP_ERR_ESPNOW_ARG,
                    "E (%d) %s: invalid phymode, need change bandwidth to 40\n");

            const struct chm_state *chm = g_chm;
            struct wifi_osi_funcs *osi = g_osi_funcs_p;
            if (chm->home_chan[1] == 0)
                return mt_rate_error(
                    osi, ESP_ERR_ESPNOW_ARG,
                    "E (%d) %s: invalid chanel info, need change second channel to 40\n");
        } else if (mode == WIFI_PHY_MODE_HE20) {
            if (config->ersu) {
                uint32_t rate = config->rate;
                if (rate - 19u <= 4u || rate > 26)
                    return mt_rate_error(
                        g_osi_funcs_p, ESP_ERR_ESPNOW_ARG,
                        "E (%d) %s: invalid rate, ersu only support mcs 0~2\n");
            }

            if (config->dcm) {
                uint32_t rate = config->rate;
                if (rate - 16u > 12u || (rate & ~8u) == 18 ||
                    rate - 21u <= 2u)
                    return mt_rate_error(
                        g_osi_funcs_p, ESP_ERR_ESPNOW_ARG,
                        "E (%d) %s: invalid rate, dcm only support mcs 0 1 3 4\n");
            }
        }
    }

    {
        struct esp_now_rate_config *replacement =
            g_osi_funcs_p->_wifi_malloc(sizeof *replacement);
        if (replacement == NULL)
            return mt_rate_error(g_osi_funcs_p, ESP_ERR_ESPNOW_NO_MEM,
                                 "E (%d) %s: malloc peer fail\n");

        mt_copy(replacement, config, sizeof *replacement);

        for (struct mt_peer *entry = g_mt.head; entry != NULL; entry = entry->next) {
            if (mt_compare(entry->peer_addr, peer->peer_addr, ESP_NOW_ETH_ALEN) == 0) {
                struct esp_now_rate_config *old = entry->rate_config;
                if (old != NULL)
                    g_osi_funcs_p->_free(old);
                entry->rate_config = replacement;
                return ESP_OK;
            }
        }

        g_osi_funcs_p->_free(replacement);
        return ESP_ERR_ESPNOW_ARG;
    }

invalid_mode:
    return mt_rate_error(g_osi_funcs_p, ESP_ERR_ESPNOW_ARG,
                         "E (%d) %s: invalid phymode, need to change phy mode\n");

invalid_rate:
    return mt_rate_error(g_osi_funcs_p, ESP_ERR_ESPNOW_ARG,
                         "E (%d) %s: invalid rate, need change phy mode or rate\n");
}
