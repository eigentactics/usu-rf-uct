/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void ieee80211_set_tx_desc(void *, void *, uint32_t, uint32_t, uint32_t);
extern int ieee80211_mgmt_output(void *, void *, uint32_t);

int ht_action_output(uint8_t *arg0, uint8_t *arg1)
{
    ieee80211_set_tx_desc(arg0, arg1, 7u, 0u, 0u);
    return ieee80211_mgmt_output(arg0, arg1, 208u);
}
