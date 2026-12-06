/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(int, int, int, const char *, ...);

uint8_t rcGet11NHighestRateIdx(uint8_t rate)
{
    switch (rate) {
    case 13:  return 8;
    case 26:  return 7;
    case 39:  return 6;
    case 52:  return 5;
    case 78:  return 4;
    case 104: return 3;
    case 117: return 2;
    case 130: return 1;
    case 144: return 0;
    default:
        wifi_log(6, 512, 1, "rcGet11NHighestRateIdx: invalid max rate=%d", (unsigned int)rate);
        return 0;
    }
}
