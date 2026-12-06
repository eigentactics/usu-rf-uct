/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t evt_refresh_ind_v9;

extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t address, uint32_t time);
extern void rw_le_v9_kick_start(uint32_t arg);
extern uint32_t rw_le_v9_get_rxdone(uint32_t address);
extern uint32_t rw_le_v9_set_rxundone(uint32_t address);

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

uint32_t rw_le_pq_dtm_rxevt_refresh(uint32_t control_address,
                                  uint32_t clear_extra,
                                  uint32_t advance_channel,
                                  uint32_t count_address)
{
    if ((REG32(0x60031014u) & 0x20u) != 0u) {
        REG32(0x60031018u) |= 0x20u;
        REG32(control_address) &= ~0x38u;

        if (clear_extra != 0u) {
            REG32(0x3fcd0300u) &= ~0x8000u;
            REG32(0x3fcd0320u) &= ~0x8000u;
        }

        evt_refresh_ind_v9 = 1u;
        uint32_t time = (rw_le_v9_get_clkn() + 2u) & 0x0ffffffeu;

        if (advance_channel == 1u) {
            uint32_t channel = (REG32(0x3fcd0214u) >> 16) & 0x3fu;
            uint32_t next = (channel == 39u) ? 37u : channel + 1u;
            uint32_t current = REG32(0x3fcd0214u);
            REG32(0x3fcd0214u) =
                (current & 0xffc0ffffu) | ((next & 0x3fu) << 16);
        }

        rw_le_v9_set_rawstp_et(0x3fcd0100u, time);
        rw_le_v9_kick_start(0u);
    }

    if (rw_le_v9_get_rxdone(0x3fcd02c0u) != 0u) {
        REG32(count_address) += 1u;
        (void)rw_le_v9_set_rxundone(0x3fcd02c0u);
    }

    uint32_t done = rw_le_v9_get_rxdone(0x3fcd02e0u);
    if (done != 0u) {
        REG32(count_address) += 1u;
        return rw_le_v9_set_rxundone(0x3fcd02e0u);
    }

    return done;
}
