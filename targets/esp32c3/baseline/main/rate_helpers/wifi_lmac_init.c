/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "core/wifi_menuconfig.h"
#include "net80211/nvs.h"

extern void wifi_log(int, int, int, const char *, ...);
extern void ic_set_beacon_int(uint32_t);
extern int ic_init(uint32_t, uint32_t, uint32_t);
extern void ic_deinit(void);

int wifi_lmac_init(const struct wifi_init_config *config)
{
    uint32_t rx_buf_count = (uint32_t)g_wifi_menuconfig.static_rx_buf_num;
    uint32_t rx_buf_option = 0;
    uint16_t beacon_interval;

    if (rx_buf_count - UINT32_C(2) > UINT32_C(23)) {
        wifi_log(1, 1, 2, "init rx buffer number=%d, change to default %d\n",
                 (unsigned int)rx_buf_count, 10);
        rx_buf_count = 10;
    }

    if (g_wifi_menuconfig.tx_buf_type == 0)
        rx_buf_option = (uint32_t)g_wifi_menuconfig.static_tx_buf_num;

    wifi_log(1, 1, 3, "wifi firmware version: %s", "5bb751d");
    wifi_log(1, 1, 3, "wifi certification version: v%d.%d", 7, 0);
    wifi_log(1, 1, 3, "config NVS flash: %s",
             config->nvs_enable ? "enabled" : "disabled");
    wifi_log(1, 1, 3, "config nano formatting: %s",
             config->nano_enable ? "enabled" : "disabled");

    memcpy(&beacon_interval, &g_wifi_nvs->bcn_interval, sizeof beacon_interval);
    /* bcn.interval is in TU, rounded down to 100 TU = 102400 us steps */
    ic_set_beacon_int(((uint32_t)beacon_interval / UINT32_C(100)) *
                      UINT32_C(102400));

    int result = ic_init(rx_buf_count, rx_buf_option, 1);
    if (result != 0)
        ic_deinit();

    return result;
}
