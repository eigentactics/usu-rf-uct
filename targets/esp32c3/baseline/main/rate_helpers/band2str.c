/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

const char *band2str(int band)
{
    switch (band) {
    case 1:
        return "2G";
    case 2:
        return "5G";
    default:
        wifi_log(1u, 4u, 2u, "unknown band:%d", band);
        return "unknown";
    }
}
