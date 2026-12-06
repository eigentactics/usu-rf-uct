/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include <string.h>
#include "net80211/ic.h"

/* Keep the unsized byte view used by the retail-like -Os schedule. */
extern uint8_t ampdu_alloc_rx_ba_ic_bytes[] __asm__("g_ic");
extern void wifi_log(unsigned, unsigned, unsigned, const char *, ...);

int8_t ampdu_alloc_rx_ba_index(uint8_t *arg)
{
    uint8_t *owner;
    unsigned index;
    unsigned end;

    if (arg == NULL) {
        wifi_log(1u, 2048u, 1u, "%s %d\n",
                 "ieee80211_ht.c", 274);
        for (;;) {
        }
    }

    memcpy(&owner,
           ampdu_alloc_rx_ba_ic_bytes + NET80211_IC_OFFSET(sta_vif),
           sizeof owner);
    if (owner == arg) {
        index = 0;
        end = 2;
    } else {
        memcpy(&owner,
               ampdu_alloc_rx_ba_ic_bytes + NET80211_IC_OFFSET(ap_vif),
               sizeof owner);
        if (owner != arg)
            return -1;
        index = 2;
        end = 8;
    }

    for (; index < end; ++index) {
        if (ampdu_alloc_rx_ba_ic_bytes[
                NET80211_IC_OFFSET(rx_ba_index_used) + index] == 0) {
            ampdu_alloc_rx_ba_ic_bytes[
                NET80211_IC_OFFSET(rx_ba_index_used) + index] = 1;
            return (int8_t)index;
        }
    }

    return -1;
}
