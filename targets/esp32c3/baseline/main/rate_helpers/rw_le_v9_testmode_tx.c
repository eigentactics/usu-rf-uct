/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t PRBS9[1028];
extern uint32_t bt_tx_num;
extern void **g_phyFuns;
extern uint8_t phy_param[844];

extern void prbs9_gen(uint8_t *);
extern void rw_le_v9_em_clean(uint32_t, uint32_t);
extern void rw_v9_init_em_radio_table(void);
extern void rw_le_v9_prep_et(
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t);
extern void rw_le_v9_prep_cs(
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t);
extern void rw_le_v9_set_etptr(uint32_t);
extern void rw_le_v9_set_currentrxdescptr(uint32_t);
extern void rw_le_v9_init_rx_descryptor(uint32_t, uint32_t, uint32_t, uint32_t);
extern void rf_rw_v9_le_enable(void);
extern void rf_rw_v9_le_disable(void);
extern void ble_xtal_freq_cal(uint32_t, uint32_t, uint32_t);
extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern void rw_le_v9_wait_4_kick_start(void);
extern void rw_le_v9_error_print(void);
extern void rw_le_v9_evt_refresh(uint32_t, uint32_t);
extern void rw_evtv9_schdl_fsm_print(void);
extern void rw_evtv9_mgmt_fsm_print(void);
extern void rw_cca_fifo_print(void);
extern uint32_t ble_pll_track_refesh(void);
extern void rw_bb_tx_refesh(void);
extern uint32_t GetStopCmd(void);

#define WORD_AT(addr) (*(volatile uint32_t *)(uintptr_t)(addr))
#define TX_COUNT (*(volatile uint32_t *)&bt_tx_num)

uint32_t rw_le_v9_testmode_tx(uint32_t arg0, uint32_t arg1,
                             uint32_t arg2, uint32_t arg3,
                             uint32_t arg4, uint32_t arg5,
                             uint32_t arg6)
{
    const uint32_t em = 0x3fcd0000u;
    const uint32_t et = em + 0x100u;
    const uint32_t le = 0x60031000u;
    const uint32_t timer = 0x60035000u;
    const uint32_t timeout = 100000u;
    const uint32_t cal_arg = arg1 & 0xffffu;
    typedef void (*phy_slot_fn)(uint8_t *, uint32_t);

    TX_COUNT = 0;
    prbs9_gen(PRBS9);
    rw_le_v9_em_clean(em, 1024);
    rw_v9_init_em_radio_table();
    ((phy_slot_fn)g_phyFuns[69])(phy_param + 344, 6);

    rw_le_v9_prep_et(
        et, 15, 0, 0, 0, 0, 0, 0,
        2, 0, 100, 0x1fe68100u, 0, 1000, 0, 0,
        15, 0);
    rw_le_v9_set_etptr(et);
    rw_le_v9_set_currentrxdescptr(em + 0x2c0u);
    rf_rw_v9_le_enable();

    WORD_AT(le + 0xd0u) &= ~0x1000u;
    ble_xtal_freq_cal(1, cal_arg, 0);

    rw_le_v9_prep_cs(
        em + 0x200u, 28, 1, 1, 1, 0, 1, 0,
        0, 0, 0, arg5, arg5, 0, 1, 1,
        0xdeadbeefu, 0xbeefu, arg4, 0x555555u, arg1, 10, 0, 0,
        arg0, 0, 0, 0, 0, 0, 0, 0,
        30, 0, em + 0x300u, 1000, 0, 7, 0, 255,
        0, 0xdeadbeefu, 0xbeefu);

    rw_le_v9_init_rx_descryptor(em + 0x2c0u, em + 0x2e0u,
                               em + 0xb00u, em + 0x700u);
    rw_le_v9_init_rx_descryptor(em + 0x2e0u, em + 0x2c0u,
                               em + 0xf00u, em + 0x1300u);

    uint32_t packet_type = arg3 == 2u ? 0u : (arg3 == 0u ? 2u : arg3);
    uint32_t header = ((packet_type & 0xfu) << 16) | (arg2 << 24);
    WORD_AT(em + 0x300u) = header | 0x320u;
    WORD_AT(em + 0x304u) = 0;
    WORD_AT(em + 0x304u) = (WORD_AT(em + 0x304u) & 0xffff0000u) | 0x340u;
    WORD_AT(em + 0x320u) = header | 0x300u;
    WORD_AT(em + 0x324u) = 0;
    WORD_AT(em + 0x324u) = (WORD_AT(em + 0x324u) & 0xffff0000u) | 0x340u;

    WORD_AT(le + 0x18u) |= 0x20u;
    WORD_AT(le + 0xd0u) |= 0x800u;
    uint32_t clkn = rw_le_v9_get_clkn();
    rw_le_v9_set_rawstp_et(et, (clkn + 2u) & 0x0ffffffeu);
    rw_le_v9_kick_start(0);
    rw_le_v9_wait_4_kick_start();

    uint32_t start = WORD_AT(timer);
    for (;;) {
        rw_le_v9_error_print();
        rw_le_v9_evt_refresh(et, 1);
        rw_evtv9_schdl_fsm_print();
        rw_evtv9_mgmt_fsm_print();
        rw_cca_fifo_print();
        uint32_t pll_status = ble_pll_track_refesh();
        rw_bb_tx_refesh();

        if (WORD_AT(timer) - start > timeout &&
            TX_COUNT == 0u && arg6 != 0u)
            break;
        if (pll_status != 0u || GetStopCmd() == 0u)
            break;
        if (arg6 != 0u && TX_COUNT >= arg6)
            break;
    }

    WORD_AT(le) |= 0x04000000u;
    start = WORD_AT(timer);
    while ((WORD_AT(le + 0x14u) & 0x20u) == 0u &&
           WORD_AT(timer) - start <= timeout) {
    }

    WORD_AT(le + 0x18u) |= 0x20u;
    uint32_t stop_status = GetStopCmd();
    rf_rw_v9_le_disable();
    ble_xtal_freq_cal(0, cal_arg, 0);
    return stop_status == 0u;
}
