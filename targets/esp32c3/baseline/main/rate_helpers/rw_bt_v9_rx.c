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
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t);
extern void rw_bt_v9_set_etptr(uint32_t);
extern void rw_bt_v9_set_currentrxdescptr(uint32_t);
extern void rw_bch_gen(uint32_t, uint32_t *, uint32_t *);
extern void rw_bt_v9_prep_cs(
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
    uint32_t, uint32_t, uint32_t, uint32_t);
extern void rw_bt_v9_init_rx_descryptor(uint32_t, uint32_t, uint32_t, uint32_t);
extern void rw_init_tx_descriptor(
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t rw_bt_v9_get_clkn(void);
extern void rw_bt_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_bt_v9_kick_start(uint32_t);
extern void rw_bt_v9_wait_4_kick_start(void);
extern void rw_bt_v9_error_print(void);
extern void rw_bt_v9_frm_refresh(uint32_t, uint32_t);
extern uint32_t GetStopCmd(void);

typedef uint32_t alias_word __attribute__((__may_alias__));

static void set_register_bits(uint32_t address, uint32_t mask)
{
    volatile uint32_t *reg = (volatile uint32_t *)(uintptr_t)address;
    uint32_t value = *reg;
    *reg = value | mask;
}

uint32_t rw_bt_v9_rx(uint32_t arg0, uint32_t arg1, uint32_t mode)
{
    const uint32_t em = 0x3fcd0000u;
    const uint32_t et = em + 0x100u;
    const uint32_t rx0 = em + 0x2c0u;
    const uint32_t rx1 = em + 0x2e0u;
    const uint32_t tx0 = em + 0x300u;
    const uint32_t tx1 = em + 0x320u;
    const uint32_t tx_payload = em + 0x340u;
    const uint32_t rx_payload = em + 0x700u;
    const uint32_t access_code = 0x6bc6967eu;
    uint32_t bch0, bch1;
    uint32_t enhanced = 0;
    uint32_t length = 339;
    uint32_t packet_type = 15;

    if (mode == 2) {
        enhanced = 1;
        length = 679;
        packet_type = 14;
    } else if (mode == 3) {
        enhanced = 1;
        length = 1021;
    }

    phy_printf("RW V9 BT RX\n");
    prbs9_gen(PRBS9);
    rf_rw_v9_bt_enable();
    rw_bt_v9_em_clean(em, 1024);
    rw_v9_init_em_radio_table();

    rw_bt_v9_prep_et(
        et, 15, 0, 0, 0, 0, 0, 0,
        1, 0, 0, 0x1fe68100u, 0, 1000, 0, 0, 15, 0);
    rw_bt_v9_set_etptr(et);
    rw_bt_v9_set_currentrxdescptr(rx0);
    set_register_bits(0x60031428u, 0x8000u);

    rw_bch_gen(access_code, &bch0, &bch1);
    rw_bt_v9_prep_cs(
        em + 0x200u, 3, 0, 1, 1, 1, 0, 0,
        0, 2, enhanced, 1,
        0, 0, 0, access_code,
        0, bch0, bch1, 255,
        arg1, arg0, 0, 0,
        0, 0, 0, 0,
        0, 0, 0, 1,
        2, 1, tx0, UINT32_MAX,
        UINT32_MAX, UINT32_MAX, 1, 0,
        0, 0, 0, 0);

    rw_bt_v9_init_rx_descryptor(rx0, rx1, em + 0xb00u, rx_payload);
    rw_bt_v9_init_rx_descryptor(rx1, rx0, em + 0xf00u, em + 0x1300u);

    const alias_word *src = (const alias_word *)(const void *)PRBS9;
    volatile uint32_t *dst = (volatile uint32_t *)(uintptr_t)tx_payload;
    for (uint32_t i = 0; i < sizeof PRBS9 / sizeof *src; ++i)
        dst[i] = src[i];

    rw_init_tx_descriptor(
        tx0, tx1, 0, 0, 1, packet_type, 2, length,
        1, 2, tx_payload, rx_payload);
    rw_init_tx_descriptor(
        tx1, tx0, 0, 0, 1, packet_type, 2, length,
        1, 2, tx_payload, rx_payload);

    set_register_bits(0x60031418u, 0x20u);
    uint32_t clock = rw_bt_v9_get_clkn();
    rw_bt_v9_set_rawstp_et(et, (clock + 2u) & 0x0fffffffu);
    rw_bt_v9_kick_start(0);
    rw_bt_v9_wait_4_kick_start();
    phy_printf("start!\n");

    do {
        rw_bt_v9_error_print();
        rw_bt_v9_frm_refresh(et, 1);
    } while (GetStopCmd() != 0);

    phy_printf("rw done!\n");
    return rf_rw_v9_bt_disable();
}
