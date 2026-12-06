/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/nvs.h"
#include "net80211/osi_funcs.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(int, int, int, const char *, ...);
extern void wifi_sta_change_mac_internal(const uint8_t *, int);
extern void wifi_nvs_reset_current_ap_info(void);

int wifi_sta_restore_default_mac(void)
{
    if ((g_wifi_nvs->opmode & 0xfdu) != 1u) { /* not STA or APSTA */
        wifi_log(1, 4, 1, "Reset random mac address is only possible in station mode.");
        return ESP_ERR_WIFI_MODE;
    }
    uint8_t mac[6];
    g_osi_funcs_p->_read_mac(mac, 0); /* ESP_MAC_WIFI_STA */
    wifi_sta_change_mac_internal(mac, 1);
    wifi_nvs_reset_current_ap_info();
    for (unsigned i = 0; i < 5; ++i)
        g_ic.rmac_cache_valid[i] = 0;
    wifi_log(1, 8, 3, "Restored default MAC: %02x:%02x:%02x:%02x:%02x:%02x",
             (unsigned int)mac[0], (unsigned int)mac[1],
             (unsigned int)mac[2], (unsigned int)mac[3],
             (unsigned int)mac[4], (unsigned int)mac[5]);
    return 0;
}
