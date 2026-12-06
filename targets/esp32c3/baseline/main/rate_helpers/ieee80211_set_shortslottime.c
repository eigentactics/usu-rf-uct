/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

void ieee80211_set_shortslottime(uint8_t *ic, int enabled)
{
    uint32_t flags;
    memcpy(&flags, ic + 28, sizeof flags);

    if (enabled != 0)
        flags |= UINT32_C(0x400);
    else
        flags &= ~UINT32_C(0x400);

    memcpy(ic + 28, &flags, sizeof flags);
}
