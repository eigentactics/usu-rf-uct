/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t evt_refresh_ind_v9;

extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern uint32_t rw_le_v9_get_rxdone(uint32_t);
extern uint32_t rw_le_v9_set_rxundone(uint32_t);
extern void ble_get_payload(uint32_t, uint32_t, void *);

static inline volatile uint32_t *word_at(uint32_t address)
{
    return (volatile uint32_t *)(uintptr_t)address;
}

uint32_t rw_le_pq_scan_evt_refresh(uint32_t event_addr,
                                   uint32_t clear_rx_flags,
                                   uint32_t advance_channel)
{
    _Alignas(8) uint32_t payload_info[2] = {0, 0};

    if ((*word_at(0x60031014u) & 0x20u) != 0u) {
        *word_at(0x60031018u) |= 0x20u;
        *word_at(event_addr) &= ~0x38u;

        if (clear_rx_flags != 0u) {
            *word_at(0x3fcd0300u) &= ~0x8000u;
            *word_at(0x3fcd0320u) &= ~0x8000u;
        }

        *(volatile uint32_t *)&evt_refresh_ind_v9 = 1u;
        uint32_t start = (rw_le_v9_get_clkn() + 2u) & 0x0ffffffeu;

        if (advance_channel == 1u) {
            volatile uint32_t *reg = word_at(0x3fcd0214u);
            uint32_t channel = (*reg >> 16) & 0x3fu;
            uint32_t next = (channel == 39u) ? 37u : channel + 1u;
            uint32_t current = *reg;
            *reg = (current & 0xffc0ffffu) | ((next & 0x3fu) << 16);
        }

        rw_le_v9_set_rawstp_et(0x3fcd0100u, start);
        rw_le_v9_kick_start(0u);
    }

    if (rw_le_v9_get_rxdone(0x3fcd02c0u) != 0u)
        (void)rw_le_v9_set_rxundone(0x3fcd02c0u);

    if (rw_le_v9_get_rxdone(0x3fcd02e0u) == 0u)
        return 0u;

    ble_get_payload(0x3fcd02e0u, 0x3fcd0f00u, payload_info);
    return rw_le_v9_set_rxundone(0x3fcd02e0u);
}
