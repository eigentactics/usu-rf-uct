/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/output.h"

typedef uint8_t *ie_pointer_t __attribute__((__may_alias__));
typedef uint16_t ie_length_t __attribute__((__may_alias__));

uint8_t *ieee80211_add_probe_req_ies(uint8_t *dst, uint8_t *context)
{
    const ie_pointer_t *slot = (const ie_pointer_t *)(context + NET80211_IC_APPIE(NET80211_APPIE_PROBEREQ));
    const uint8_t *ies = *slot;

    if (ies == NULL)
        return dst;

    uint16_t length = *(const ie_length_t *)ies;
    memcpy(dst, ies + 2, length);

    /* Reload both fields: the copy may have changed the metadata. */
    ies = *slot;
    return dst + *(const ie_length_t *)ies;
}
