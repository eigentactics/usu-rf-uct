/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

void esp_wifi_set_11b_tx_plcp(uint8_t enable, uint8_t mode)
{
    volatile struct lmac_conf_mib *mib = &lmacConfMib;

    mib->plcp_11b_mode = mode;
    mib->plcp_11b_enable = enable;
}
