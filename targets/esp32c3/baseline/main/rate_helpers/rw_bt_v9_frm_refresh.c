/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t frm_refresh_ind_v9;

extern void rw_bt_v9_set_status_et(uint32_t, uint32_t);
extern uint32_t rw_bt_v9_get_clkn(void);
extern void rw_bt_v9_set_rawstp_et(uint32_t, uint32_t);
extern uint32_t rw_bt_v9_kick_start(uint32_t);
extern void rw_bt_v9_rx_status_print(uint32_t);
extern uint32_t rw_bt_v9_set_rxundone(uint32_t);

#define WORD_AT(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t rw_bt_v9_frm_refresh(uint32_t entry, uint32_t clear_rx)
{
    uint32_t result = entry;

    if ((WORD_AT(0x60031414u) & 0x20u) != 0u) {
        WORD_AT(0x60031418u) |= 0x20u;
        rw_bt_v9_set_status_et(entry, 0u);

        if (clear_rx != 0u) {
            WORD_AT(0x3fcd0300u) &= ~UINT32_C(0x8000);
            WORD_AT(0x3fcd0320u) &= ~UINT32_C(0x8000);
        }

        frm_refresh_ind_v9 = 1u;
        uint32_t clock = rw_bt_v9_get_clkn();
        rw_bt_v9_set_rawstp_et(0x3fcd0100u,
                              (clock + 2u) & 0x0fffffffu);
        result = rw_bt_v9_kick_start(0u);
    }

    if ((WORD_AT(0x3fcd02c0u) & 0x8000u) != 0u) {
        rw_bt_v9_rx_status_print(0x3fcd02c0u);
        result = rw_bt_v9_set_rxundone(0x3fcd02c0u);
    }

    if ((WORD_AT(0x3fcd02e0u) & 0x8000u) != 0u) {
        rw_bt_v9_rx_status_print(0x3fcd02e0u);
        return rw_bt_v9_set_rxundone(0x3fcd02e0u);
    }

    return result;
}
