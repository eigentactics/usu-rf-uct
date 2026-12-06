/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/chm.h"
#include "net80211/ic.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/output.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

/* Byte views of g_ic (4-aligned like retail .bss.g_ic), *g_wifi_nvs and *g_chm. */
extern uint8_t cfg_ic[] __asm__("g_ic") __attribute__((aligned(4)));
extern uint8_t *cfg_wifi_nvs __asm__("g_wifi_nvs");
extern void *cfg_chm __asm__("g_chm");

#define CFG(f) offsetof(struct net80211_tx_rate_config, f)
#define NVS(f) offsetof(struct wifi_nvs, f)

extern int wifi_init_completed(void);
extern uint32_t chm_get_current_band(void);
extern void wifi_log(int, int, int, const char *, ...);
extern void ic_set_80211_tx_rate_config(uint8_t, const void *);

static inline __attribute__((always_inline)) uint32_t tx_load_u32(const void *p)
{
    uint32_t value;
    __builtin_memcpy(&value, __builtin_assume_aligned(p, sizeof(value)), sizeof(value));
    return value;
}

static int tx_config_error(const char *message)
{
    wifi_log(1, 3, 2, message);
    return -1;
}

int esp_wifi_config_80211_tx(uint32_t iface, const void *config)
{
    const uint8_t *cfg = config;
    const uint8_t *iface_state;
    uint32_t band;
    uint32_t type;
    uint32_t rate;
    uint8_t phy;

    if (!wifi_init_completed())
        return ESP_ERR_WIFI_NOT_INIT;
    if (cfg == 0)
        return -1;
    if (iface > NET80211_IFACE_AP)
        return tx_config_error("invalid interface");
    if (tx_load_u32(cfg + CFG(rate)) > WIFI_PHY_RATE_LORA_500K)
        return tx_config_error("invalid rate");
    if (tx_load_u32(cfg + CFG(phymode)) > WIFI_PHY_MODE_VHT20)
        return tx_config_error("invalid phymode");

    memcpy(&iface_state, cfg_ic + (iface == NET80211_IFACE_AP ? offsetof(struct ieee80211com, ap_vif)
                                                            : offsetof(struct ieee80211com, sta_vif)),
           sizeof iface_state);
    if (iface_state == 0)
        return -1;

    band = chm_get_current_band();
    type = tx_load_u32(cfg + CFG(phymode));
    phy = iface_state[offsetof(struct net80211_vap, phymode)];

    if (band == WIFI_BAND_2G) {
        if (phy == NET80211_PHY_LR && type != WIFI_PHY_MODE_LR)
            return tx_config_error("invalid phymode, need to change phy mode");

        if (type == WIFI_PHY_MODE_LR) {
            rate = tx_load_u32(cfg + CFG(rate));
            if (rate - WIFI_PHY_RATE_LORA_250K <= 1u && cfg_wifi_nvs[NVS(lorate)] == 0)
                return tx_config_error("invalid rate, need change phy mode to LR");
        }

        /* 11b/g interfaces send only LR/11b/11g; 11a and VHT are not 2.4 GHz */
        if (phy <= NET80211_PHY_11BG ? type > WIFI_PHY_MODE_11G
                                     : (type == WIFI_PHY_MODE_11A || type == WIFI_PHY_MODE_VHT20))
            return tx_config_error("invalid phymode, need to change phy mode");

        rate = tx_load_u32(cfg + CFG(rate));
        /* rates 0..15 are the legacy ones, MCS rates start at 16 */
        if ((type <= WIFI_PHY_MODE_11G && rate >= WIFI_PHY_RATE_MCS0_LGI) ||
            (type > WIFI_PHY_MODE_11G && rate < WIFI_PHY_RATE_MCS0_LGI))
            return tx_config_error("invalid rate, need change phy mode or rate");
    } else if (band == WIFI_BAND_5G) {
        if (phy > NET80211_PHY_LR && type <= WIFI_PHY_MODE_11G)
            return tx_config_error("invalid phymode, need to change phy mode");

        if (type == WIFI_PHY_MODE_11A) {
            rate = tx_load_u32(cfg + CFG(rate));
            if (rate - 8u > 7u)  /* the OFDM rates 0x08..0x0f */
                return tx_config_error("invalid rate, need change phy mode or rate");
        } else if (type > WIFI_PHY_MODE_11A && tx_load_u32(cfg + CFG(rate)) < WIFI_PHY_RATE_MCS0_LGI) {
            return tx_config_error("invalid rate, need change phy mode or rate");
        }
    }

    if (phy == NET80211_PHY_11BGN && type > WIFI_PHY_MODE_HT40)
        return tx_config_error("invalid phymode, need to change phy mode");

    if (type == WIFI_PHY_MODE_HT40) {
        unsigned int offset;

        if (band == WIFI_BAND_2G)
            offset = iface == NET80211_IFACE_AP ? NVS(ap_phybw) : NVS(sta_phybw);
        else
            offset = iface == NET80211_IFACE_AP ? NVS(ap_phybw5g) : NVS(sta_phybw5g);

        if (cfg_wifi_nvs[offset] != WIFI_BW40)
            return tx_config_error("invalid phymode, need change bandwidth to 40");
        if (((const uint8_t *)cfg_chm)[offsetof(struct chm_state, home_chan) + 1] == 0)
            return tx_config_error("invalid chanel info, need change second channel");
    } else if (type == WIFI_PHY_MODE_HE20) {
        if (cfg[CFG(ersu)] != 0) {
            rate = tx_load_u32(cfg + CFG(rate));
            if (rate - 19u <= 4u || rate > 26)
                return tx_config_error("invalid rate, ersu only support mcs 0~2");
        }

        if (cfg[CFG(dcm)] != 0) {
            rate = tx_load_u32(cfg + CFG(rate));
            if (rate - 16u > 12u ||
                (rate & ~8u) == 18u ||
                rate - 21u <= 2u) {
                wifi_log(1, 3, 2, "invalid rate, dcm only support mcs 0 1 3 4");
                return 0x3066;  /* ESP_ERR_WIFI_BASE + 102; no ESP-IDF name */
            }
        }
    }

    ic_set_80211_tx_rate_config((uint8_t)iface, config);
    return 0;
}
