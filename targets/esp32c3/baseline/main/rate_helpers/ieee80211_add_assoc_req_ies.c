/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/output.h"

uint8_t *ieee80211_add_assoc_req_ies(uint8_t *out, uint8_t *state)
{
    const uint8_t *ies;
    uint16_t len;

    __builtin_memcpy(&ies, state + NET80211_IC_APPIE(NET80211_APPIE_ASSOC_REQ), sizeof ies);
    if (ies == NULL)
        return out;

    __builtin_memcpy(&len, ies, sizeof len);
    memcpy(out, ies + sizeof len, len);

    /* Reload both fields after the copy, which may have modified them. */
    __builtin_memcpy(&ies, state + NET80211_IC_APPIE(NET80211_APPIE_ASSOC_REQ), sizeof ies);
    __builtin_memcpy(&len, ies, sizeof len);
    return out + len;
}
