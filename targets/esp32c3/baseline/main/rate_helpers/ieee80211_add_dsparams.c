/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/frame.h"

uint8_t *ieee80211_add_dsparams(uint8_t *out, const uint8_t *channel)
{
    if (channel == 0) {
        return out;
    }

    /* Bits 7 and 8 of the little-endian flags word at offset 8. */
    if ((channel[8] & 0x80u) == 0 && (channel[9] & 0x01u) == 0) {
        return out;
    }

    out[0] = IEEE80211_ELEMID_DSPARMS;
    out[1] = 1;  /* Payload length */
    out[2] = channel[0];

    return out + 3;
}
