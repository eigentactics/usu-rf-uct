/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/output.h"

extern uint32_t chm_get_current_band(void);
extern void *copy_ie_bytes(void *, const void *, size_t) __asm__("memcpy");

/*
 * g_ic.vnd_lora_ie[n] points at a record whose first halfword is the IE
 * length, followed by the IE bytes. Slot 0 (STA) serves frame selectors 1
 * and 3, slot 1 (SoftAP) selectors 0, 2 and 4 (mask 21).
 */
static uint8_t *load_ie(unsigned int slot)
{
    return *(void *volatile *)&g_ic.vnd_lora_ie[slot];
}

static uint16_t load_ie_length(const uint8_t *ie)
{
    uint16_t len;
    __builtin_memcpy(&len, ie, sizeof len);
    return len;
}

uint8_t *ieee80211_vnd_lora_ie_set(uint8_t *dst, uint32_t selector)
{
    if (load_ie(0) == NULL && load_ie(1) == NULL)
        return dst;

    if (dst == NULL || selector > NET80211_VND_IE_TYPE_ASSOC_RESP ||
        chm_get_current_band() != 1)
        return dst;

    unsigned int slot = 0;
    const uint8_t *ie = load_ie(slot);

    if (ie == NULL || (selector != NET80211_VND_IE_TYPE_PROBE_REQ &&
                       selector != NET80211_VND_IE_TYPE_ASSOC_REQ)) {
        slot = 1;
        ie = load_ie(slot);
        if (ie == NULL || ((NET80211_VND_IE_AP_FRAMES >> selector) & 1u) == 0)
            return dst;
    }

    copy_ie_bytes(dst, ie + 2, load_ie_length(ie));
    return dst + load_ie_length(load_ie(slot));
}
