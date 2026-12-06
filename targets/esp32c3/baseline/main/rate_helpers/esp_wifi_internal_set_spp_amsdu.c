/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"

extern int wifi_init_completed(void);

typedef uint16_t __attribute__((__may_alias__)) alias_uint16_t;

int esp_wifi_internal_set_spp_amsdu(uint32_t iface, uint8_t capable,
                                   uint8_t required)
{
    uint8_t *ic = (uint8_t *)&g_ic;

    if (!wifi_init_completed())
        return 0x3001;

    if (ic[offsetof(struct ieee80211com, init_state)] > 1u)
        return 0x103;

    if (iface > 1u)
        return 0x102;

    uint16_t flags = (uint16_t)(((uint32_t)capable << 10) |
                                ((uint32_t)required << 11));
    *(alias_uint16_t *)(ic + offsetof(struct ieee80211com, spp_attr) +
                       sizeof(g_ic.spp_attr[0]) * iface) = flags;

    return 0;
}
