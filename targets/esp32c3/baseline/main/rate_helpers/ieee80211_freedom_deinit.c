/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "net80211/ic.h"

extern void pp_unregister_tx_cb(uint32_t);

void ieee80211_freedom_deinit(void)
{
    g_ic.raw_80211_tx_cb = NULL;
    pp_unregister_tx_cb(8);
}
