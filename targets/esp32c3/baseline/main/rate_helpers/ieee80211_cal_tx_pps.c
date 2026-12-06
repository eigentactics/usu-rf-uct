/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "pp/mac_regs.h"

typedef uint32_t tx_pps_word __attribute__((__may_alias__));

/* Per-node tx packet-rate windows: 12-byte entries at node +484. */
struct tx_pps {
    tx_pps_word stamp;      /* MAC clock at the window start, 0 = idle */
    tx_pps_word count;      /* packets in the current window */
    tx_pps_word last;       /* packets in the previous 100 ms window */
};

#define TX_PPS_OFFSET  484u
#define TX_PPS_WINDOW_US 100000u

int ieee80211_cal_tx_pps(uint8_t *node, uint8_t index)
{
    uint32_t now = WIFI_MAC_REG32(WIFI_MAC_CLOCK_REG);
    volatile struct tx_pps *pps =
        (volatile struct tx_pps *)(void *)(node + TX_PPS_OFFSET + 12u * index);

    uint32_t next = pps->count + 1u;
    uint32_t previous = pps->stamp;
    pps->count = next;

    if (previous == 0u) {
        pps->stamp = now;
    } else if ((uint32_t)(now - previous) > TX_PPS_WINDOW_US) {
        pps->last = next;
        pps->count = 0u;
        pps->stamp = now;
    }

    return 0;
}
