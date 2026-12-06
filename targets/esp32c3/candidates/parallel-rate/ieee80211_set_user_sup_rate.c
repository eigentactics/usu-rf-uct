/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

extern void wifi_log(int, uint32_t, int, const char *, ...);
extern int chm_get_current_band(void);
extern void ieee80211_setup_ratetable(uint8_t *, uint8_t, uint8_t);

int ieee80211_set_user_sup_rate(uint8_t *state, uint32_t bitmap)
{
    const uint32_t rate_mask = UINT32_C(0x0fff);

    if ((bitmap & rate_mask) == 0) {
        wifi_log(1, UINT32_C(0x4000), 2,
                 "wrong rate bitmap=0%x, bitmap:0x%x\n",
                 (unsigned int)bitmap, (unsigned int)rate_mask);
        return 0;
    }

    /* The target's native uint32_t representation is little-endian. */
    memcpy(state + 416, &bitmap, sizeof bitmap);

    uint8_t band = (uint8_t)chm_get_current_band();
    ieee80211_setup_ratetable(state, band, state[340]);
    return 1;
}
