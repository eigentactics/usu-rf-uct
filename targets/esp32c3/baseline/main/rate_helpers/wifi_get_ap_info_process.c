/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/node.h"
#include "net80211/regdomain.h"
#include "net80211/scan.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(int, int, int, const char *, ...);
extern int cipher_map_net80211_to_public_cipher(uint32_t);
extern int wifi_ant_to_ant_type(int);

typedef uint32_t alias_u32 __attribute__((__may_alias__));
typedef uint16_t alias_u16 __attribute__((__may_alias__));

/* arg3 is the caller's wifi_ap_record_t. */
int wifi_get_ap_info_process(void *arg)
{
    struct net80211_vap *sta = net80211_sta_vap();
    struct wifi_ap_record *out = ((struct wifi_ioctl_req *)arg)->arg3.ptr;

    if (sta == NULL)
        return ESP_ERR_WIFI_CONN;

    const struct net80211_node *node = sta->bss;
    memset(out, 0, sizeof *out);

    if (node == NULL) {
        wifi_log(1, 2, 2, "Haven't to connect to a suitable AP now!");
        return ESP_ERR_WIFI_NOT_CONNECT;
    }

    memcpy(out->ssid, node->ssid, sizeof node->ssid);
    memcpy(out->bssid, node->macaddr, sizeof out->bssid);
    out->primary = node->chan[0];
    uint32_t secondary = node->chan[1];
    out->second = secondary;
    out->rssi = node->report_rssi;
    out->authmode = node->authmode;

    out->pairwise_cipher = (uint32_t)cipher_map_net80211_to_public_cipher(g_ic.sta_security.pairwise_cipher);
    out->group_cipher = (uint32_t)cipher_map_net80211_to_public_cipher(g_ic.sta_security.group_cipher);

    uint8_t antenna = node->ant;
    uint32_t ftm_responder = node->ftm_responder;
    int antenna_type = wifi_ant_to_ant_type(antenna);

    uint32_t flags_in = ((uint32_t)node->wps << 7) | (ftm_responder << 8);
    alias_u16 *flags16 = (alias_u16 *)&out->phy_flags;
    *flags16 = (uint16_t)((*flags16 & ~(WIFI_AP_WPS | WIFI_AP_FTM_RESPONDER)) |
                          (flags_in & (WIFI_AP_WPS | WIFI_AP_FTM_RESPONDER)));
    out->ant = (uint32_t)antenna_type;
    out->bandwidth = secondary != 0 ? 2u : 1u; /* WIFI_BW_HT40 : WIFI_BW_HT20 */

    uint8_t *phy_byte = (uint8_t *)&out->phy_flags;
    switch (node->phy_mode) {
    case NET80211_PHY_11B: {
        uint32_t flags = out->phy_flags;
        out->phy_flags = flags | WIFI_AP_PHY_11B;
        if (node->phy_lr != 0)
            out->phy_flags = flags | WIFI_AP_PHY_11B | WIFI_AP_PHY_LR;
        break;
    }
    case NET80211_PHY_11BG:
        *phy_byte = (uint8_t)((*phy_byte & ~3u) | (WIFI_AP_PHY_11B | WIFI_AP_PHY_11G));
        if (node->phy_lr != 0)
            out->phy_flags |= WIFI_AP_PHY_LR;
        break;
    case NET80211_PHY_11BGN:
        *phy_byte = (uint8_t)((*phy_byte & ~7u) |
                              (WIFI_AP_PHY_11B | WIFI_AP_PHY_11G | WIFI_AP_PHY_11N));
        if (node->phy_lr != 0)
            out->phy_flags |= WIFI_AP_PHY_LR;
        break;
    case NET80211_PHY_LR:
        out->phy_flags |= WIFI_AP_PHY_LR;
        break;
    default:
        break;
    }

    if (node->country.schan != 0)
        memcpy(&out->country, &node->country, sizeof out->country);

    return 0;
}
