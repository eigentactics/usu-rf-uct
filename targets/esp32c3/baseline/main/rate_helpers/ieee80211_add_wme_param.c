/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/frame.h"

/* Keep the external memcpy call even when compiler builtins are enabled. */
extern void *wme_memcpy(void *, const void *, size_t) __asm__("memcpy");

uint8_t *ieee80211_add_wme_param(uint8_t *buf)
{
    /* WME Parameter element: vendor ID 221, length 24, OUI 00:50:f2,
       type 2, subtype 1 (parameter), version 1, QoS Info 0 */
    static const uint8_t header[9] = {
        IEEE80211_ELEMID_VENDOR, 0x18, 0x00, 0x50, 0xf2, 0x02, 0x01, 0x01, 0x00
    };
    static const uint8_t ac[4][7] = {
        {0x00, 0x00, 0x03, 0x04, 0x0a, 0x00, 0x00},
        {0x01, 0x00, 0x07, 0x04, 0x0a, 0x00, 0x00},
        {0x02, 0x00, 0x02, 0x03, 0x04, 0x5e, 0x00},
        {0x03, 0x00, 0x02, 0x02, 0x03, 0x2f, 0x00}
    };

    wme_memcpy(buf, header, sizeof header);
    buf[8] = 4;
    buf[9] = 0;

    uint8_t *out = buf + 10;
    for (unsigned i = 0; i < 4; ++i) {
        out[0] = (uint8_t)((i << 5) | ((ac[i][1] & 1u) << 4)
                           | (ac[i][2] & 0x0fu));
        out[1] = (uint8_t)((ac[i][4] << 4) | (ac[i][3] & 0x0fu));
        out[3] = 0;
        out[2] = ac[i][5];
        out += 4;
    }
    return out;
}
