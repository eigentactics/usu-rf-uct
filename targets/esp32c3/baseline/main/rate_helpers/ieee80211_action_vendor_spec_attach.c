/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

extern void ieee80211_recv_action_register(uint32_t, uint32_t, void *);
extern int ieee80211_recv_action_vendor_spec(void *, uint8_t *, uint8_t *,
                                             uint8_t *);

#define IEEE80211_ACTION_CAT_VENDOR 127

void ieee80211_action_vendor_spec_attach(void)
{
    ieee80211_recv_action_register(IEEE80211_ACTION_CAT_VENDOR, 0u,
                                   (void *)ieee80211_recv_action_vendor_spec);

    *(volatile uint32_t *)&g_ic.mt_key_mask[0] = 0u;
    *(volatile uint32_t *)&g_ic.mt_key_mask[1] = 0u;
    *(volatile uint8_t *)&g_ic.espnow_init_flag = 0u;
}
