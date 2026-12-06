/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int recv_inval(uint8_t *, const uint8_t *, const uint8_t *,
                      const uint8_t *);
extern int ieee80211_recv_action_register(int, int, void *);

int ieee80211_recv_action_unregister(int category, int action)
{
    return ieee80211_recv_action_register(category, action, (void *)recv_inval);
}
