/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"
#include "net80211/vnd_ie.h"

uint16_t ieee80211_vnd_ie_size_part0(uint32_t)
    __asm__("ieee80211_vnd_ie_size.part.0");

static uint16_t vendor_ie_entry_size(struct net80211_vnd_ie *const *slot)
{
    const struct net80211_vnd_ie *entry = *slot;

    if (entry == NULL)
        return 0;
    if (entry->ie == NULL)
        return 0;
    return entry->len;
}

/* Sum of both slots' element lengths for one wifi_vendor_ie_type_t. */
uint16_t ieee80211_vnd_ie_size_part0(uint32_t index)
{
    struct net80211_vnd_ie **slots = net80211_vnd_ie_slots(index);
    uint16_t first = vendor_ie_entry_size(&slots[0]);
    uint16_t second = vendor_ie_entry_size(&slots[1]);

    return (uint16_t)(first + second);
}
