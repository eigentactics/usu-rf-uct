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
extern void rw_le_v9_adv_init(uint32_t);
extern void rw_le_v9_init_rx_descryptor(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern void rw_le_v9_wait_4_kick_start(void);

uint32_t rw_le_v9_adv_test_init(uint32_t arg)
{
    const uint32_t et = 0x3fcd0100u;
    const uint32_t rx_desc0 = 0x3fcd02c0u;
    const uint32_t rx_desc1 = 0x3fcd02e0u;

    phy_printf("LE ADV\n");
    rw_le_v9_em_clean(0x3fcd0000u, 1024u);
    prbs9_gen(PRBS9);
    rw_v9_init_em_radio_table();

    rw_le_v9_prep_et(et, 5u, 0u, 0u, 0u, 0u, 0u, 0u,
                     2u, 0u, 0u, 0x1fe68100u, 0u, 1000u, 0u, 0u,
                     arg, 0u);
    rw_le_v9_set_etptr(et);
    rw_le_v9_set_currentrxdescptr(rx_desc0);
    rf_rw_v9_le_enable();
    rw_le_v9_adv_init(2000u);

    rw_le_v9_init_rx_descryptor(rx_desc0, rx_desc1, 0x3fcd0b00u, 0x3fcd0700u);
    rw_le_v9_init_rx_descryptor(rx_desc1, rx_desc0, 0x3fcd0f00u, 0x3fcd1300u);

    *(volatile uint32_t *)(uintptr_t)0x60031018u |= 0x00000020u;
    *(volatile uint32_t *)(uintptr_t)0x3fcd0200u |= 0x00400000u;

    uint32_t clkn = rw_le_v9_get_clkn();
    rw_le_v9_set_rawstp_et(et, (clkn + 2u) & 0x0ffffffeu);
    rw_le_v9_kick_start(0u);
    rw_le_v9_wait_4_kick_start();

    return (uint32_t)phy_printf("start!\n");
}
