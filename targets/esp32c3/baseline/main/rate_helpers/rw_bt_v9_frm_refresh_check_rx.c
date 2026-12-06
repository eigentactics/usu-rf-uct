/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t frm_refresh_ind_v9;
extern void rw_bt_v9_set_status_et(uint32_t, uint32_t);
extern void rw_bt_v9_kick_start(uint32_t);
extern void rw_bt_v9_set_rxundone(uint32_t);
extern int phy_printf(const char *, ...);

#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t rw_bt_v9_frm_refresh_check_rx(uint32_t et, uint32_t clear_other)
{
    const uint32_t rx0 = 0x3fcd02c0u;
    const uint32_t rx1 = 0x3fcd02e0u;
    const uint32_t done = 0x8000u;
    uint32_t status0 = 0xdeadu;
    uint32_t status1;

    if (REG32(0x60031414u) & 0x20u) {
        REG32(0x60031418u) |= 0x20u;
        rw_bt_v9_set_status_et(et, 0);
        if (clear_other != 0) {
            REG32(0x3fcd0300u) &= ~done;
            REG32(0x3fcd0320u) &= ~done;
        }
        *(volatile uint32_t *)&frm_refresh_ind_v9 = 1;
        rw_bt_v9_kick_start(0);
    }

    if (REG32(rx0) & done) {
        status0 = (REG32(rx0) >> 16) & 0xbfu;
        rw_bt_v9_set_rxundone(rx0);
    }

    if (REG32(rx1) & done) {
        status1 = (REG32(rx1) >> 16) & 0xbfu;
        rw_bt_v9_set_rxundone(rx1);
        if (status0 == 0 || status1 == 0)
            return (uint32_t)phy_printf("@");
    } else {
        if (status0 == 0xdeadu)
            return rx1;
        if (status0 == 0)
            return (uint32_t)phy_printf("@");
    }

    return (uint32_t)phy_printf("!");
}
