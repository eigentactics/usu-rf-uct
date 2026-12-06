/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/scan.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

int scan_bitmap_to_channel_list(uint32_t bitmap_2g, uint32_t bitmap_5g)
{
    switch (g_ic.band_mode) {
    case 1:
        if (bitmap_2g == 0) {
            wifi_log(1, 8, 2, "2G channel bitmap is 0 in 2G band,  channel bitmap does not take effect");
            return -1;
        }
        if (bitmap_5g != 0) {
            wifi_log(1, 8, 2, "In 2G band, 5G channel bitmap does not take effect");
            bitmap_5g = 0;
        }
        break;

    case 2:
        if (bitmap_5g == 0) {
            wifi_log(1, 8, 2, "5G channel bitmap is 0 in 5G band,  channel bitmap does not take effect");
            return -1;
        }
        if (bitmap_2g != 0) {
            wifi_log(1, 8, 2, "In 5G band, 2G channel bitmap does not take effect");
            bitmap_2g = 0;
        }
        break;

    default:
        if (bitmap_2g == 0)
            bitmap_2g = UINT32_C(0x00007ffe);
        if (bitmap_5g == 0)
            bitmap_5g = UINT32_C(0x1ffffffe);

        if (bitmap_2g & 1u) {
            wifi_log(1, 8, 2, "skip all 2G channels in bandmode Auto when scanning");
            bitmap_2g = 0;
        }
        if (bitmap_5g & 1u) {
            wifi_log(1, 8, 2, "skip all 5G channels in bandmode Auto when scanning");
            bitmap_5g = 0;
        }
        break;
    }

    if (bitmap_2g & UINT32_C(0xffff8001)) {
        wifi_log(1, 4, 1, "2g bitmap contains only invalid channels= 0x%x",
                 (unsigned)bitmap_2g);
        return -1;
    }
    if (bitmap_5g & UINT32_C(0xe0000001)) {
        wifi_log(1, 4, 1, "5g bitmap contains only invalid channels= 0x%lx",
                 (unsigned)bitmap_5g);
        return -1;
    }

    uint8_t *channels = g_scan->chan_list;
    unsigned count = 0;

    for (unsigned bit = 1; bit <= 14; ++bit) {
        if (bitmap_2g & (UINT32_C(1) << bit))
            channels[count++] = (uint8_t)bit;
    }

    for (unsigned bit = 1; bit <= 28; ++bit) {
        if (bitmap_5g & (UINT32_C(1) << bit)) {
            unsigned channel = 36 + 4 * (bit - 1);
            if (bit >= 21)
                channel += 33;
            else if (bit >= 9)
                channel += 32;
            channels[count++] = (uint8_t)channel;
        }
    }

    g_scan->nchans = (uint8_t)count;
    return 0;
}
