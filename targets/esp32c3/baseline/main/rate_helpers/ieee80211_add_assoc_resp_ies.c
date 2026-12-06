/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"
#include "net80211/output.h"

static const uint8_t *assoc_resp_ie_blob(const uint8_t *context)
{
    const uint8_t *slot = context + NET80211_IC_APPIE(NET80211_APPIE_ASSOC_RESP);
    uint32_t address = (uint32_t)slot[0]
                     | ((uint32_t)slot[1] << 8)
                     | ((uint32_t)slot[2] << 16)
                     | ((uint32_t)slot[3] << 24);
    return (const uint8_t *)(uintptr_t)address;
}

static uint16_t assoc_resp_ie_length(const uint8_t *blob)
{
    return (uint16_t)((uint32_t)blob[0] | ((uint32_t)blob[1] << 8));
}

uint8_t *ieee80211_add_assoc_resp_ies(uint8_t *out, uint8_t *context)
{
    const uint8_t *blob = assoc_resp_ie_blob(context);

    if (blob == NULL)
        return out;

    memcpy(out, blob + 2, assoc_resp_ie_length(blob));

    /* Reload both the pointer and the length after the copy. */
    return out + assoc_resp_ie_length(assoc_resp_ie_blob(context));
}
