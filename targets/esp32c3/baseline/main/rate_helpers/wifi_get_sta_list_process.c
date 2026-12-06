/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/ioctl.h"
#include "net80211/node.h"
#include "net80211/nvs.h"
#include "net80211/vap.h"
#include "net80211/wifi_defs.h"

/*
 * The output is a wifi_sta_list_t: 15 wifi_sta_info_t entries of 12 bytes
 * (mac[6], rssi, then the phy_11b/g/n/lr .. is_mesh_child bits in byte 7)
 * and the entry count at +180. The original reads and writes the count
 * and the request words a byte at a time.
 */
#define STA_INFO_SIZE      12u
#define STA_LIST_NUM       180u
#define STA_LIST_SIZE      184u

#define STA_INFO_PHY_11B   0x01u
#define STA_INFO_PHY_11G   0x02u
#define STA_INFO_PHY_11N   0x04u
#define STA_INFO_PHY_LR    0x08u

static uint32_t load_le32(const uint8_t *p)
{
    return (uint32_t)p[0] |
           ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) |
           ((uint32_t)p[3] << 24);
}

static void store_le32(uint8_t *p, uint32_t value)
{
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
    p[2] = (uint8_t)(value >> 16);
    p[3] = (uint8_t)(value >> 24);
}

static void *load_ptr32(const void *p)
{
    return (void *)(uintptr_t)load_le32(p);
}

/* arg3 is the caller's wifi_sta_list_t. */
int wifi_get_sta_list_process(void *arg)
{
    uint8_t *out = load_ptr32(&((const struct wifi_ioctl_req *)arg)->arg3);
    if (out == NULL)
        return ESP_ERR_INVALID_ARG;

    unsigned int mode = g_wifi_nvs->opmode;
    memset(out, 0, STA_LIST_SIZE);
    if (mode != WIFI_MODE_AP && mode != WIFI_MODE_APSTA)
        return ESP_ERR_WIFI_MODE;

    struct net80211_vap *ap = load_ptr32(&g_ic.ap_vif);
    if (ap == NULL)
        return ESP_ERR_WIFI_CONN;

    uint8_t slot = 1;
    for (;;) {
        if (g_wifi_nvs->ap_max_conn < slot)
            return 0;

        const struct net80211_node *sta =
            load_ptr32((const uint8_t *)ap + NET80211_AP_NODE_SLOT_OFFSET(slot));

        /* associd tested a byte at a time, as the original does */
        if (sta != NULL &&
            (((const uint8_t *)&sta->associd)[0] | ((const uint8_t *)&sta->associd)[1]) != 0) {
            uint32_t count = load_le32(out + STA_LIST_NUM);
            memcpy(out + STA_INFO_SIZE * count, sta->macaddr, 6);

            count = load_le32(out + STA_LIST_NUM);
            uint8_t *entry = out + STA_INFO_SIZE * count;
            entry[6] = (uint8_t)sta->rssi;
            entry[7] = (uint8_t)((entry[7] & 0x7fu) |
                                 ((unsigned int)sta->is_mesh << 7));

            switch (sta->phy_mode) {
            case NET80211_PHY_11B:
                entry[7] |= STA_INFO_PHY_11B;
                break;
            case NET80211_PHY_11BG:
                entry[7] = (uint8_t)((entry[7] & 0xfcu) | STA_INFO_PHY_11B | STA_INFO_PHY_11G);
                break;
            case NET80211_PHY_11BGN:
                entry[7] = (uint8_t)((entry[7] & 0xf8u) |
                                     STA_INFO_PHY_11B | STA_INFO_PHY_11G | STA_INFO_PHY_11N);
                break;
            case NET80211_PHY_LR:
                entry[7] |= STA_INFO_PHY_LR;
                break;
            default:
                break;
            }

            if (sta->phy_mode >= NET80211_PHY_11B &&
                sta->phy_mode <= NET80211_PHY_11BGN && sta->phy_lr != 0)
                entry[7] |= STA_INFO_PHY_LR;

            store_le32(out + STA_LIST_NUM, count + 1u);
        }

        int32_t limit = g_wifi_nvs->ap_max_conn;
        if (limit < (int32_t)load_le32(out + STA_LIST_NUM))
            return 0;

        slot = (uint8_t)(slot + 1u);
    }
}
