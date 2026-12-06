/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/wifi_defs.h"

extern void wifi_log(int, int, int, const char *, ...);

int wifi_ant_config_check(const struct net80211_ant_config *config)
{
    const uint32_t rx_mode = config->rx_ant_mode;
    const uint32_t tx_mode = config->tx_ant_mode;
    const uint32_t default_rx_ant = config->rx_ant_default;
    if (rx_mode > 2u || tx_mode > 2u || default_rx_ant > 1u) {
        wifi_log(1, 2, 1, "invalid wifi antenna: rx=%d, tx=%d default=%d\n", (int)rx_mode, (int)tx_mode, (int)default_rx_ant);
        return ESP_ERR_INVALID_ARG;
    }
    if (rx_mode != 2u && tx_mode == 2u) { /* WIFI_ANT_MODE_AUTO */
        wifi_log(1, 2, 1, "If tx ant is WIFI_ANT_AUTO, also need to set rx ant to WIFI_ANT_AUTO");
        return ESP_ERR_INVALID_ARG;
    }
    return 0;
}
