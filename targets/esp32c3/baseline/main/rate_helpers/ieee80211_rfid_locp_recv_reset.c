/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include "net80211/ic.h"

void ieee80211_rfid_locp_recv_reset(void)
{
    g_ic.locp_recv_cb = NULL;
}
