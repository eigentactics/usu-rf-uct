/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void wifi_log(int, uint32_t, int, const char *, ...);

const char *phymode2str(uint32_t mode)
{
    static const char warning[] = "unknown phymode:%d";

    switch (mode) {
    case 0:
        return "Auto";
    case 1:
        return "11b";
    case 2:
        return "11bg";
    case 3:
        return "11bgn";
    case 4:
        return "lr";
    case 7:
        return "11ax";
    default: {
        /* Interpret the original 32-bit argument as signed for %d. */
        int signed_mode = mode <= INT32_MAX
                        ? (int)mode
                        : -1 - (int)(UINT32_MAX - mode);

        wifi_log(1, 4, 2, warning, signed_mode);
        return "unknown";
    }
    }
}
