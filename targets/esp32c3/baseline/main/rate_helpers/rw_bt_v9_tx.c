/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t PRBS9[1028];
extern int phy_printf(const char *, ...);

extern void prbs9_gen(uint8_t *);
extern void rf_rw_v9_bt_enable(void);
extern uint32_t rf_rw_v9_bt_disable(void);
extern void rw_bt_v9_em_clean(uint32_t, uint32_t);
extern void rw_v9_init_em_radio_table(void);

extern void rw_bt_v9_prep_et(
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t);

extern void rw_bt_v9_prep_cs(
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t);

extern void rw_bt_v9_set_etptr(uint32_t);
extern void rw_bt_v9_set_currentrxdescptr(uint32_t);
extern void rw_bch_gen(uint32_t, uint32_t *, uint32_t *);
extern void rw_bt_v9_init_rx_descryptor(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t rw_bt_v9_get_clkn(void);
extern void rw_bt_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_bt_v9_kick_start(uint32_t);
extern void rw_bt_v9_wait_4_kick_start(void);
extern void rw_bt_v9_error_print(void);
extern void rw_bt_v9_frm_refresh(uint32_t, uint32_t);
extern void rw_frmv9_schdl_fsm_print(void);
extern void rw_frmv9_mgmt_fsm_print(void);
extern void rw_frmv9_pktc_fsm_print(void);
extern uint32_t GetStopCmd(void);

#define WORD_AT(address) (*(volatile uint32_t *)(uintptr_t)(address))

uint32_t rw_bt_v9_tx(uint32_t first, uint32_t second)
{
    const uint32_t et = 0x3fcd0100u;
    const uint32_t sync = 0x6bc6967eu;
    uint32_t bch_low, bch_high;

    phy_printf("RW V9 BT TX\n");
    prbs9_gen(PRBS9);
    rf_rw_v9_bt_enable();
    rw_bt_v9_em_clean(0x3fcd0000u, 1024);
    rw_v9_init_em_radio_table();

    rw_bt_v9_prep_et(
        et, 15, 0, 0, 0, 0, 0, 0,
        1, 0, 0, 0x1fe68100u,
        0, 1000, 0, 0,
        15, 0);
    rw_bt_v9_set_etptr(et);
    rw_bt_v9_set_currentrxdescptr(0x3fcd02c0u);

    rw_bch_gen(sync, &bch_low, &bch_high);
    rw_bt_v9_prep_cs(
        0x3fcd0200u, 2, 0, 1, 1, 1, 0, 0,
        0, 2, 1, 1,
        0, 0, 0, sync,
        0, bch_low, bch_high, 255,
        second, first, 0, 0,
        0, 0, 0, 0,
        0, 0, 0, 1,
        42, 0, 0x3fcd0300u, UINT32_MAX,
        UINT32_MAX, UINT32_MAX, 1, 0,
        0, 0, 0, 0);

    rw_bt_v9_init_rx_descryptor(
        0x3fcd02c0u, 0x3fcd02e0u, 0x3fcd0b00u, 0x3fcd0700u);
    rw_bt_v9_init_rx_descryptor(
        0x3fcd02e0u, 0x3fcd02c0u, 0x3fcd0f00u, 0x3fcd1300u);

    for (uint32_t i = 0; i < sizeof PRBS9; i += 4) {
        uint32_t word = (uint32_t)PRBS9[i]
                      | ((uint32_t)PRBS9[i + 1] << 8)
                      | ((uint32_t)PRBS9[i + 2] << 16)
                      | ((uint32_t)PRBS9[i + 3] << 24);
        WORD_AT(0x3fcd0340u + i) = word;
    }

    WORD_AT(0x3fcd0300u) = 0x00f20320u;
    WORD_AT(0x3fcd0304u) = 0x0340153eu;
    WORD_AT(0x3fcd0308u) = (WORD_AT(0x3fcd0308u) & 0xffff0000u) | 0x0700u;
    WORD_AT(0x3fcd0320u) = 0x00f20300u;
    WORD_AT(0x3fcd0324u) = 0x0340153eu;
    WORD_AT(0x3fcd0328u) = (WORD_AT(0x3fcd0328u) & 0xffff0000u) | 0x0700u;
    WORD_AT(0x60031418u) |= 0x20u;

    uint32_t clkn = rw_bt_v9_get_clkn();
    rw_bt_v9_set_rawstp_et(et, (clkn + 2u) & 0x0ffffffeu);
    rw_bt_v9_kick_start(0);
    rw_bt_v9_wait_4_kick_start();
    phy_printf("start!\n");

    do {
        rw_bt_v9_error_print();
        rw_bt_v9_frm_refresh(et, 1);
        rw_frmv9_schdl_fsm_print();
        rw_frmv9_mgmt_fsm_print();
        rw_frmv9_pktc_fsm_print();
    } while (GetStopCmd() != 0);

    phy_printf("rw done!\n");
    return rf_rw_v9_bt_disable();
}
