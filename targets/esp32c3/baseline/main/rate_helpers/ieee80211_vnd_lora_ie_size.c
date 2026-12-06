/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/output.h"

extern uint32_t chm_get_current_band(void);

/* See ieee80211_vnd_lora_ie_set: the record starts with its IE length. */
uint16_t ieee80211_vnd_lora_ie_size(uint32_t kind)
{
    if (chm_get_current_band() != 1u)
        return 0;

    const volatile uint16_t *ie = *(void *const volatile *)&g_ic.vnd_lora_ie[0];
    /* kind 1 or 3: NET80211_VND_IE_TYPE_PROBE_REQ or _ASSOC_REQ (STA frames) */
    if (ie != 0 && (kind & ~UINT32_C(2)) == NET80211_VND_IE_TYPE_PROBE_REQ)
        return *ie;

    ie = *(void *const volatile *)&g_ic.vnd_lora_ie[1];
    if (ie != 0 && kind <= NET80211_VND_IE_TYPE_ASSOC_RESP &&
        ((NET80211_VND_IE_AP_FRAMES >> kind) & 1u))
        return *ie;

    return 0;
}
