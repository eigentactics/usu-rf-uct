/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int ieee80211_regdomain_min_chan(int);
extern int ieee80211_regdomain_max_chan(int);

int chm_get_snd_chan_mode(uint8_t channel)
{
    int min_channel = ieee80211_regdomain_min_chan(1);
    int max_channel = ieee80211_regdomain_max_chan(1);

    if (channel == 14)
        return 0;

    /* RV32 arithmetic wraps; flipping the sign bit makes unsigned
       comparisons equivalent to signed comparisons of the wrapped values. */
    const uint32_t sign_bit = UINT32_C(0x80000000);
    const uint32_t ordered_channel = (uint32_t)channel ^ sign_bit;
    const uint32_t upper = ((uint32_t)max_channel - UINT32_C(3)) ^ sign_bit;
    const uint32_t lower = ((uint32_t)min_channel + UINT32_C(3)) ^ sign_bit;

    int mode = 0;
    if (channel < 10 && ordered_channel < upper)
        mode |= 1;
    if (ordered_channel > lower)
        mode |= 2;

    return mode;
}
