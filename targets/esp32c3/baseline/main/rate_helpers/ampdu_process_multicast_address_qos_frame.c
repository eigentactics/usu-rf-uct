/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "net80211/ht.h"

extern void hal_ba_session_restore_by_hw_index(uint8_t, uint32_t *,
                                               uint32_t *, uint32_t *);

void ampdu_process_multicast_address_qos_frame(struct ieee80211_rx_ampdu *rap,
                                               uint16_t seq)
{
    const uint32_t start = rap->rxa_start;
    const uint32_t window = rap->rxa_wnd;
    const uint32_t delta = ((uint32_t)seq + 4096u - start) & 4095u;

    if (delta < window || (delta & 2048u) != 0)
        return;

    uint32_t args[3] = {start, 0, 0};

    if (delta >= 2u * window && rap->rxa_qframes != 0) {
        for (uint32_t i = 0; i < window; ++i) {
            if (rap->rxa_eb[i] != NULL)
                args[i < 32u ? 2 : 1] |= UINT32_C(1) << (i & 31u);
        }
    }

    hal_ba_session_restore_by_hw_index((uint8_t)rap->rxa_ba_index, &args[0],
                                       &args[1], &args[2]);
}
