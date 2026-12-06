/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/vnd_ie.h"

extern void *vnd_ie_memcpy(void *, const void *, size_t) __asm__("memcpy");

static uint8_t *append_vendor_ie(uint8_t *dst, struct net80211_vnd_ie *const *slot)
{
    const struct net80211_vnd_ie *entry = *slot;
    if (entry == NULL)
        return dst;

    if (entry->ie == NULL)
        return dst;

    vnd_ie_memcpy(dst, entry->ie, entry->len);

    /* Reload the entry and length after the copy. */
    return dst + (*slot)->len;
}

/* type is a wifi_vendor_ie_type_t; 5 is accepted (see net80211_vnd_ie_slots). */
uint8_t *ieee80211_vnd_ie_set(uint8_t *dst, uint32_t type)
{
    if (dst == NULL || type > 5)
        return dst;

    struct net80211_vnd_ie **slots = net80211_vnd_ie_slots(type);
    dst = append_vendor_ie(dst, &slots[0]);
    return append_vendor_ie(dst, &slots[1]);
}
