/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

extern uint8_t ieee80211_get_spp(uint32_t, const uint8_t *);
extern int ic_set_key(uint32_t, uint32_t, uint32_t, uint8_t *,
                      uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

int esp_wifi_set_key_internal(uint32_t arg0, uint32_t arg1, uint32_t arg2,
                              uint8_t *arg3, uint32_t arg4, uint32_t arg5,
                              uint32_t arg6)
{
    uint32_t no_pmf = *(const volatile uint16_t *)&g_ic.sta_security.pmf_config == 0;
    uint32_t spp = ieee80211_get_spp(arg0, arg3) != 0;
    return ic_set_key(arg0, arg1, arg2, arg3, arg4, arg5, arg6, no_pmf, spp);
}
