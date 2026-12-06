/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_wifi_improve_contention_ability;
extern void ic_set_ac_param(uint8_t, uint8_t, uint8_t, uint8_t, uint16_t);

void ieee80211_wme_updateparams(void *arg, const uint8_t *params)
{
    (void)arg;

    for (unsigned ac = 0; ac < 4; ++ac) {
        const uint8_t *p = params + 3 + 7 * ac;
        uint8_t aifs = p[0];

        if (aifs != 0) {
            uint8_t cw_min = p[1];
            uint8_t cw_max = p[2];

            if (cw_max >= cw_min)
                ic_set_ac_param((uint8_t)ac, aifs, cw_min, cw_max, p[3]);
        }
    }

    if (g_wifi_improve_contention_ability != 0)
        ic_set_ac_param(2, 2, 2, 3, 1504);
}
