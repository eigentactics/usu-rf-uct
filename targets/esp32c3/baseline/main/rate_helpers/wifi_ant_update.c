/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/wifi_defs.h"

extern int wifi_ant_config_check(const struct net80211_ant_config *);
extern void ant_dft_cfg(int);
extern void ant_wifitx_cfg(uint32_t, uint32_t);
extern void ant_wifirx_cfg(uint32_t, uint32_t, uint32_t);

/* Apply g_ic.ant_config; wifi_ant_mode_t is ANT0 = 0, ANT1 = 1, AUTO = 2. */
int wifi_ant_update(void)
{
    const struct net80211_ant_config *config = &g_ic.ant_config;
    const uint32_t ant0 = config->enabled_ant0;
    const uint32_t ant1 = config->enabled_ant1;
    if (wifi_ant_config_check(config) != 0)
        return ESP_ERR_INVALID_ARG;
    const uint32_t rx_mode = config->rx_ant_mode;
    const uint32_t rx_auto = rx_mode == 2;
    const uint32_t rx_first = rx_mode == 1 ? ant1 : ant0;
    const uint32_t rx_second = (rx_mode == 1 || rx_mode == 2) ? ant1 : ant0;
    const uint32_t tx_mode = config->tx_ant_mode;
    const uint32_t tx_first = tx_mode == 1 ? ant1 : ant0;
    const uint32_t tx_second = (tx_mode == 1 || tx_mode == 2) ? ant1 : ant0;
    ant_dft_cfg(config->rx_ant_default == 1); /* WIFI_ANT_ANT1 */
    ant_wifitx_cfg(tx_first, tx_second);
    ant_wifirx_cfg(rx_auto, rx_first, rx_second);
    return 0;
}
