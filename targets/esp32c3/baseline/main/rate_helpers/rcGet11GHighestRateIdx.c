/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(int, int, int, const char *, ...);

uint8_t rcGet11GHighestRateIdx(uint8_t rate)
{
    switch (rate) {
    case 108: return 0;
    case 96:  return 1;
    case 72:  return 2;
    case 48:  return 3;
    case 36:  return 4;
    case 24:  return 5;
    case 18:  return 6;
    case 12:  return 7;
    default:
        wifi_log(6, 512, 1, "rcGet11GHighestRateIdx: invalid max rate=%d", (int)rate);
        return 0;
    }
}
