/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t evt_refresh_ind_v9;

extern void rw_le_v9_set_status_et(uint32_t, uint32_t);
extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern uint32_t rw_le_v9_kick_start(uint32_t);

#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t rw_le_v9_evt_refresh_only(uint32_t event_table, uint32_t clear_flags)
{
    if ((REG32(0x60031014u) & 0x20u) == 0u)
        return event_table;

    REG32(0x60031018u) |= 0x20u;
    rw_le_v9_set_status_et(event_table, 0u);

    if (clear_flags != 0u) {
        REG32(0x3fcd0300u) &= 0xffff7fffu;
        REG32(0x3fcd0320u) &= 0xffff7fffu;
    }

    evt_refresh_ind_v9 = 1u;
    uint32_t clock = rw_le_v9_get_clkn();
    rw_le_v9_set_rawstp_et(0x3fcd0100u, clock + 2u);
    return rw_le_v9_kick_start(0u);
}
