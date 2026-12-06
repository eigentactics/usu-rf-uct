/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/lmac.h"

int esp_wifi_internal_set_msdu_lifetime(uint32_t rx_frag, uint32_t msdu)
{
    volatile struct lmac_conf_mib *mib = &lmacConfMib;

    mib->rx_frag_lifetime = rx_frag;
    mib->msdu_lifetime[1].lifetime = msdu;
    return 0;
}
