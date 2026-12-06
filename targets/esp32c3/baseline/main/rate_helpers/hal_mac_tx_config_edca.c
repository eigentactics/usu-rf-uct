/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "pp/hal_mac.h"
#include "pp/lmac.h"

int hal_mac_tx_config_edca(void *config)
{
    const uint8_t *p = config;
    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)
        WIFI_MAC_TXQ_CONF_REG(p[offsetof(struct lmac_ac, ac)]);

    uint32_t field = p[offsetof(struct lmac_ac, aifs)];
    uint32_t value = *reg;
    *reg = (value & UINT32_C(0xf0ffffff)) |
           ((field << 24) & UINT32_C(0x0f000000));

    uint16_t field16;
    memcpy(&field16, p + offsetof(struct lmac_ac, backoff), sizeof field16);
    value = *reg;
    *reg = (value & UINT32_C(0xffc00fff)) |
           (((uint32_t)field16 << 12) & UINT32_C(0x003ff000));

    return 0;
}
