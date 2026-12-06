/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

int esp_wifi_internal_set_retry_counter(uint8_t short_limit, uint8_t long_limit)
{
    volatile struct lmac_conf_mib *mib = &lmacConfMib;

    mib->short_retry_limit = short_limit;
    mib->long_retry_limit = long_limit;
    return 0;
}
