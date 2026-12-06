/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t evt_refresh_ind_v9;
extern uint32_t freq_sweep_scan;

extern uint32_t rw_le_v9_set_status_et(uint32_t, uint32_t);
extern uint32_t rw_le_v9_get_clkn(uint32_t);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern void rw_le_v9_rx_status_print(uint32_t, uint32_t);
extern uint32_t rw_le_v9_set_rxundone(uint32_t);
extern int phy_printf(const char *, ...);

#define WORD_AT(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t rw_le_v9_evt_refresh_scan(uint32_t a0, uint32_t clear_scan_flags)
{
    if ((WORD_AT(0x60031014u) & 0x20u) != 0u) {
        WORD_AT(0x60031018u) |= 0x20u;
        a0 = rw_le_v9_set_status_et(a0, 0u);

        if (clear_scan_flags != 0u) {
            WORD_AT(0x3fcd0300u) &= ~0x8000u;
            WORD_AT(0x3fcd0320u) &= ~0x8000u;
        }

        evt_refresh_ind_v9 = 1u;

        /* The original leaves the status helper's a0 in place for this call. */
        uint32_t clock = rw_le_v9_get_clkn(a0);
        uint32_t start = (clock + 2u) & 0x0ffffffeu;

        if (freq_sweep_scan == 1u) {
            uint32_t channel = (WORD_AT(0x3fcd0214u) >> 16) & 0x3fu;
            uint32_t next = channel == 39u ? 37u : channel + 1u;
            uint32_t word = WORD_AT(0x3fcd0214u);
            WORD_AT(0x3fcd0214u) =
                (word & 0xffc0ffffu) | ((next & 0x3fu) << 16);
        }

        rw_le_v9_set_rawstp_et(0x3fcd0100u, start);
        rw_le_v9_kick_start(0u);
        a0 = (uint32_t)phy_printf("rstrt\n");
    }

    if ((WORD_AT(0x3fcd02c0u) & 0x8000u) != 0u) {
        rw_le_v9_rx_status_print(0x3fcd02c0u, 0x3fcd0b00u);
        a0 = rw_le_v9_set_rxundone(0x3fcd02c0u);
    }

    if ((WORD_AT(0x3fcd02e0u) & 0x8000u) != 0u) {
        rw_le_v9_rx_status_print(0x3fcd02e0u, 0x3fcd0f00u);
        return rw_le_v9_set_rxundone(0x3fcd02e0u);
    }

    return a0;
}
