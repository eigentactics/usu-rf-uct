/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t evt_refresh_ind_v9;

extern void rw_le_v9_set_status_et(uint32_t, uint32_t);
extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern void rw_le_v9_set_rxundone(uint32_t);
extern int phy_printf(const char *, ...);

#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

_Alignas(4) static const char rx_log[] = { '!', 0, 0, 0, '@', 0 };

uint32_t rw_le_v9_evt_refresh_check_rx(uint32_t event, uint32_t clear_rx)
{
    const uint32_t rx0 = 0x3fcd02c0u;
    const uint32_t rx1 = 0x3fcd02e0u;
    uint32_t status0 = 0xdeadu;

    if (REG32(0x60031014u) & 0x20u) {
        REG32(0x60031018u) |= 0x20u;
        rw_le_v9_set_status_et(event, 0);

        if (clear_rx != 0) {
            REG32(0x3fcd0300u) &= 0xffff7fffu;
            REG32(0x3fcd0320u) &= 0xffff7fffu;
        }

        evt_refresh_ind_v9 = 1;
        uint32_t clock = rw_le_v9_get_clkn();
        rw_le_v9_set_rawstp_et(0x3fcd0100u, (clock + 2u) & 0x0ffffffeu);
        rw_le_v9_kick_start(0);
    }

    if (REG32(rx0) & 0x8000u) {
        status0 = (REG32(rx0) >> 16) & 0x3fu;
        rw_le_v9_set_rxundone(rx0);
    }

    if (REG32(rx1) & 0x8000u) {
        uint32_t status1 = (REG32(rx1) >> 16) & 0x3fu;
        rw_le_v9_set_rxundone(rx1);
        return (uint32_t)phy_printf(rx_log + ((status0 == 0 || status1 == 0) ? 4 : 0));
    }

    if (status0 == 0xdeadu)
        return rx1;

    return (uint32_t)phy_printf(rx_log + (status0 == 0 ? 4 : 0));
}
