/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ic.h"

extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

void ampdu_free_rx_ba_index(uint8_t index)
{
    if (index > 7u) {
        wifi_log(1u, 1024u, 2u, "invalid free ba index=%d", (unsigned)index);
        return;
    }

    g_ic.rx_ba_index_used[index] = 0;
}
