/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t evt_refresh_ind_v9;
extern uint32_t freq_sweep;

extern void rw_le_v9_set_status_et(uint32_t, uint32_t);
extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern uint32_t rw_le_v9_kick_start(uint32_t);
extern void rw_le_v9_rx_status_print(uint32_t, uint32_t);
extern uint32_t rw_le_v9_set_rxundone(uint32_t);

#define WORD_AT(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t rw_le_v9_evt_refresh(uint32_t event, uint32_t clear_flags)
{
    uint32_t result = event;

    if ((WORD_AT(0x60031014u) & 0x20u) != 0u) {
        WORD_AT(0x60031018u) |= 0x20u;
        rw_le_v9_set_status_et(event, 0u);

        if (clear_flags != 0u) {
            WORD_AT(0x3fcd0300u) &= 0xffff7fffu;
            WORD_AT(0x3fcd0320u) &= 0xffff7fffu;
        }

        evt_refresh_ind_v9 = 1u;
        uint32_t clock = rw_le_v9_get_clkn();
        uint32_t start = (clock + 2u) & 0x0ffffffeu;

        if (freq_sweep == 1u) {
            uint32_t field = (WORD_AT(0x3fcd0214u) >> 16) & 63u;
            uint32_t next;

            switch (field) {
            case 29u:
                next = 0u;
                break;
            case 0u:
                next = 13u;
                break;
            case 13u:
                /* Retail branches here with a5 still holding freq_sweep (1):
                 * bt_rw_le_testmode_v9.o rw_le_v9_evt_refresh +0x5a, +0x84. */
                next = 1u;
                break;
            case 11u:
                next = 31u;
                break;
            default:
                next = 29u;
                break;
            }

            WORD_AT(0x3fcd0214u) =
                (WORD_AT(0x3fcd0214u) & 0xffc0ffffu) | (next << 16);
        }

        rw_le_v9_set_rawstp_et(0x3fcd0100u, start);
        result = rw_le_v9_kick_start(0u);
    }

    if ((WORD_AT(0x3fcd02c0u) & 0x8000u) != 0u) {
        rw_le_v9_rx_status_print(0x3fcd02c0u, 0x3fcd0b00u);
        result = rw_le_v9_set_rxundone(0x3fcd02c0u);
    }

    if ((WORD_AT(0x3fcd02e0u) & 0x8000u) != 0u) {
        rw_le_v9_rx_status_print(0x3fcd02e0u, 0x3fcd0f00u);
        return rw_le_v9_set_rxundone(0x3fcd02e0u);
    }

    return result;
}
