/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int ieee80211_is_robust_mgmt_frm(uint8_t subtype, uint8_t category)
{
    if (subtype == 0xa0 || subtype == 0xc0)
        return 1;

    if (subtype != 0xd0)
        return 0;

    if (category > 22)
        return category != 127;

    if (category <= 3)
        return 1;

    return ((UINT32_C(0x708890) >> category) & 1u) == 0;
}
