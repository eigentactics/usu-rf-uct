/*
 * Reconstructed EFR32xG21 RAIL radio state transition timing.
 * SPDX-FileCopyrightText: Silicon Laboratories Inc.
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Zlib
 */
#include <stdint.h>

extern uint32_t sli_rail_ba62dd308ed15b1ffe7bd5b874af6d40(uint32_t delay);
extern uint32_t sli_rail_232a85da35fb8aa0cd28c39542df9730(void *handle, volatile uint32_t *timing);

static uint32_t cap_timeout(uint32_t delay)
{
    return delay != UINT32_MAX && delay > 1000000 ? 1000000 : delay;
}

uint32_t sl_rail_set_state_timing(void *handle, volatile uint32_t *timing)
{
    for (unsigned i = 0; i < 3; ++i) {
        timing[i] = sli_rail_ba62dd308ed15b1ffe7bd5b874af6d40(timing[i]);
    }
    const uint32_t rx_to_rx = sli_rail_ba62dd308ed15b1ffe7bd5b874af6d40(timing[3]);
    const uint32_t rx_timeout = timing[4];
    timing[3] = rx_to_rx;
    timing[4] = cap_timeout(rx_timeout);

    const uint32_t tx_timeout = timing[5];
    const uint32_t tx_to_tx = timing[6];
    timing[5] = cap_timeout(tx_timeout);
    timing[6] = sli_rail_ba62dd308ed15b1ffe7bd5b874af6d40(tx_to_tx);
    return sli_rail_232a85da35fb8aa0cd28c39542df9730(handle, timing);
}

extern __typeof__(sl_rail_set_state_timing) RAIL_SetStateTiming __attribute__((alias("sl_rail_set_state_timing")));
