/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/*
 * Vendor-specific IEs installed by esp_wifi_set_vendor_ie(). Each
 * g_ic.vnd_ie[type][id] slot points at a 12-byte record that
 * wifi_set_vnd_ie_process() allocates with _wifi_malloc(12); the element
 * itself is copied into a second allocation of len bytes.
 * ieee80211_vnd_ie_set() appends the elements of one type to an outgoing
 * frame and ieee80211_vnd_ie_size() sums their lengths.
 */
#ifndef NET80211_VND_IE_H
#define NET80211_VND_IE_H

#include <stddef.h>
#include <stdint.h>
#include "ic.h"

struct net80211_vnd_ie {
    uint8_t type;                    /* +0x0: wifi_vendor_ie_type_t, stored by wifi_set_vnd_ie_process() */
    uint8_t reserved_1[3];
    uint8_t *ie;                     /* +0x4: copy of the element (ID 221, header included) */
    uint16_t len;                    /* +0x8: element length including the 2-byte header */
    uint8_t reserved_a[2];
};

_Static_assert(offsetof(struct net80211_vnd_ie, ie) == 4, "ie");
_Static_assert(offsetof(struct net80211_vnd_ie, len) == 8, "len");
_Static_assert(sizeof(struct net80211_vnd_ie) == 12, "wifi_set_vnd_ie_process allocates 12 bytes");

/*
 * The two slots (wifi_vendor_ie_id_t 0 and 1) for one type. Computed from
 * the byte offset because ieee80211_vnd_ie_set() and ieee80211_vnd_ie_size()
 * accept type 5, one past the array: retail then reads g_ic.vnd_ie_cb and
 * vnd_ie_cb_ctx as slot pointers.
 */
static inline struct net80211_vnd_ie **net80211_vnd_ie_slots(uint32_t type)
{
    return (struct net80211_vnd_ie **)(void *)((uint8_t *)g_ic.vnd_ie + 8u * type);
}

#endif
