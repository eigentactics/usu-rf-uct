/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t PRBS9[1028];
extern int phy_printf(const char *, ...);

extern void rw_le_v9_em_clean(uint32_t, uint32_t);
extern void prbs9_gen(uint8_t *);
extern void rw_v9_init_em_radio_table(void);
extern void rw_le_v9_prep_et(
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t);
extern void rw_le_v9_set_etptr(uint32_t);
extern void rw_le_v9_set_currentrxdescptr(uint32_t);
extern void rf_rw_v9_le_enable(void);
extern void rw_le_v9_advscan_init(uint32_t);
extern void rw_le_v9_init_rx_descryptor(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern void rw_le_v9_wait_4_kick_start(void);
extern void rw_le_v9_error_print(void);
extern void rw_le_v9_evt_refresh_scan(uint32_t, uint32_t);
extern uint32_t GetStopCmd(void);
extern uint32_t rf_rw_v9_le_disable(void);

uint32_t rw_le_v9_adv_scan(void)
{
    const uint32_t et = 0x3fcd0100u;
    const uint32_t rx0 = 0x3fcd02c0u;
    const uint32_t rx1 = 0x3fcd02e0u;
    volatile uint32_t *const reg = (volatile uint32_t *)(uintptr_t)0x60031018u;
    volatile uint32_t *const em_word = (volatile uint32_t *)(uintptr_t)0x3fcd0200u;

    phy_printf("RW V9 LE ADV\n");
    rw_le_v9_em_clean(0x3fcd0000u, 1024u);
    prbs9_gen(PRBS9);
    rw_v9_init_em_radio_table();

    rw_le_v9_prep_et(et, 15u, 0u, 0u, 0u, 0u, 0u, 0u,
                     2u, 0u, 0u, 0x1fe68100u, 0u, 1000u, 0u, 0u,
                     15u, 0u);
    rw_le_v9_set_etptr(et);
    rw_le_v9_set_currentrxdescptr(rx0);
    rf_rw_v9_le_enable();
    rw_le_v9_advscan_init(2000u);
    rw_le_v9_init_rx_descryptor(rx0, rx1, 0x3fcd0b00u, 0x3fcd0700u);
    rw_le_v9_init_rx_descryptor(rx1, rx0, 0x3fcd0f00u, 0x3fcd1300u);

    *reg |= 0x00000020u;
    *em_word |= 0x00400000u;

    uint32_t clkn = rw_le_v9_get_clkn();
    rw_le_v9_set_rawstp_et(et, (clkn + 2u) & 0x0ffffffeu);
    rw_le_v9_kick_start(0u);
    rw_le_v9_wait_4_kick_start();
    phy_printf("start!\n");

    do {
        rw_le_v9_error_print();
        rw_le_v9_evt_refresh_scan(et, 1u);
    } while (GetStopCmd() != 0u);

    phy_printf("rw done!\n");
    return rf_rw_v9_le_disable();
}
