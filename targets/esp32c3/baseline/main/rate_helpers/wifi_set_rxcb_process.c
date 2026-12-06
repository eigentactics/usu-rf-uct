/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/wifi_defs.h"

extern void wifi_sta_reg_rxcb(void *);
extern void wifi_ap_reg_rxcb(void *);

int wifi_set_rxcb_process(void *arg)
{
    const uint8_t *bytes = arg;
    uint8_t mode = bytes[8];
    void *rxcb;

    memcpy(&rxcb, bytes + 12, sizeof rxcb);

    switch (mode) {
    case 0:
        wifi_sta_reg_rxcb(rxcb);
        return 0;
    case 1:
        wifi_ap_reg_rxcb(rxcb);
        return 0;
    default:
        return ESP_ERR_INVALID_ARG;
    }
}
