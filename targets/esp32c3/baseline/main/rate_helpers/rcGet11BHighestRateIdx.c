/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(int, int, int, const char *, ...);

uint8_t rcGet11BHighestRateIdx(uint8_t rate)
{
    switch (rate) {
    case 2:
        return 3;
    case 4:
        return 2;
    case 11:
        return 1;
    case 22:
        return 0;
    default:
        wifi_log(6, 512, 1, "rcGet11BHighestRateIdx: invalid max rate=%d", (int)rate);
        return 0;
    }
}
