/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>

#include "net80211/ic.h"
#include "net80211/scan.h"
#include "net80211/vap.h"

extern uint8_t scan_add_owe_channel_ic[] __asm__("g_ic");
extern uint32_t chm_get_channel_index(uint8_t);
extern uint8_t *chm_get_current_channel(void);

static uint8_t *load_pointer(const uint8_t *address)
{
    uint8_t *value;
    memcpy(&value, address, sizeof value);
    return value;
}

static uint32_t load_word(const uint8_t *address)
{
    uint32_t value;
    memcpy(&value, address, sizeof value);
    return value;
}

void scan_add_owe_channel(uint8_t channel)
{
    uint32_t requested_index = chm_get_channel_index(channel);
    uint8_t current_channel =
        *(const volatile uint8_t *)chm_get_current_channel();

    if (channel == 0)
        return;
    if (load_word(load_pointer(scan_add_owe_channel_ic +
                              offsetof(struct ieee80211com, sta_vif)) +
                  offsetof(struct net80211_vap, state)) != 0)
        return;
    if (requested_index == 255)
        return;
    if (chm_get_channel_index(current_channel) >= requested_index)
        return;
    if (channel > 14)
        return;

    uint8_t *scan = (uint8_t *)g_scan;
    uint8_t position = scan[offsetof(struct net80211_scan, chan_index)];
    if (position >= scan[offsetof(struct net80211_scan, nchans)])
        return;

    uint8_t *entry =
        load_pointer(scan + offsetof(struct net80211_scan, chan_list)) + position;
    uint8_t displaced = *entry;
    *entry = channel;

    scan = (uint8_t *)g_scan;
    uint8_t next =
        (uint8_t)(scan[offsetof(struct net80211_scan, chan_index)] + 1);
    uint8_t count = scan[offsetof(struct net80211_scan, nchans)];
    for (; next < count; ++next) {
        entry = load_pointer(scan + offsetof(struct net80211_scan, chan_list)) +
                next;
        if (*entry == channel) {
            *entry = displaced;
            break;
        }
    }

    scan_add_owe_channel_ic[offsetof(struct ieee80211com, scan_flags)] |=
        NET80211_IC_SCAN_F_OWE_CHANNEL_INSERTED;
}
