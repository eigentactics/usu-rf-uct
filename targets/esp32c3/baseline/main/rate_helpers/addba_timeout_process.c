/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include "net80211/ht.h"

void addba_timeout_process(struct ieee80211_tx_ampdu *tap)
{
    if (tap == NULL)
        return;

    tap->txa_attempts = (uint8_t)(tap->txa_attempts + 1u);
    tap->txa_flags = (uint16_t)(tap->txa_flags & ~IEEE80211_AGGR_XCHGPEND);
}
