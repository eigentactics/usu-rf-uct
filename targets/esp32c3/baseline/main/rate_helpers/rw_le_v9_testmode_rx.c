/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t PRBS9[1028];
extern int phy_printf(const char *, ...);
extern void prbs9_gen(uint8_t *);
extern void rw_le_v9_em_clean(uint32_t, uint32_t);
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
extern void rw_le_v9_init_rx_descryptor(uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern void rw_le_v9_wait_4_kick_start(void);
extern void rw_le_v9_error_print(void);
extern void rw_le_v9_evt_refresh(uint32_t, uint32_t);
extern void rw_rx_st_fsm_print(void);
extern uint32_t ble_pll_track_refesh(void);
extern uint32_t GetStopCmd(void);
extern uint32_t rf_rw_v9_le_disable(void);

#define WORD_AT(address) (*(volatile uint32_t *)(uintptr_t)(address))

/* The original loads PRBS9 as aligned 32-bit words. */
typedef uint32_t prbs_word_t __attribute__((__may_alias__));

uint32_t rw_le_v9_testmode_rx(uint32_t first, uint32_t second)
{
    const uint32_t em = 0x3fcd0000u;
    const uint32_t et = em + 0x100u;
    const uint32_t cs = em + 0x200u;
    const uint32_t rx0 = em + 0x2c0u;
    const uint32_t rx1 = em + 0x2e0u;

    phy_printf("RW V9 LE TM RX\n");
    prbs9_gen(PRBS9);
    rw_le_v9_em_clean(em, 1024u);
    rw_v9_init_em_radio_table();

    rw_le_v9_prep_et(
        et, 15u, 0u, 0u, 0u, 0u, 0u, 0u,
        2u, 0u, 0u, 0x1fe68100u, 0u, 1000u, 0u, 0u, 15u, 0u);
    rw_le_v9_set_etptr(et);
    rw_le_v9_set_currentrxdescptr(rx0);
    rf_rw_v9_le_enable();

    rw_le_v9_prep_cs(
        cs, 29u, 1u, 0u, 0u, 0u, 1u, 0u,
        0u, 0u, 0u, second, second, 0u, 1u, 1u,
        0xdeadbeefu, 0xbeefu, 0x71764129u, 0x00555555u,
        first, 10u, 0u, 0u,
        4u, 0u, 0u, 0u, 0u, 0u, 0u, 0u,
        0x7fffu, 1u, em + 0x300u, 0u, 0u, 7u, 0u, 255u,
        0u, 0xdeadbeefu, 0xbeefu);

    rw_le_v9_init_rx_descryptor(rx0, rx1, em + 0xb00u, em + 0x700u);
    rw_le_v9_init_rx_descryptor(rx1, rx0, em + 0xf00u, em + 0x1300u);

    for (uint32_t offset = 0u; offset < 1028u; offset += 4u) {
        uint32_t word =
            *(const volatile prbs_word_t *)(const void *)(PRBS9 + offset);
        WORD_AT(em + 0x340u + offset) = word;
    }

    WORD_AT(em + 0x300u) = 0xfa010320u;
    WORD_AT(em + 0x304u) = 0u;
    WORD_AT(em + 0x304u) = (WORD_AT(em + 0x304u) & 0xffff0000u) | 0x340u;

    WORD_AT(em + 0x320u) = 0xfa010300u;
    WORD_AT(em + 0x324u) = 0u;
    WORD_AT(em + 0x324u) = (WORD_AT(em + 0x324u) & 0xffff0000u) | 0x340u;

    WORD_AT(0x60031018u) |= 0x20u;
    WORD_AT(cs) |= 0x00400000u;

    uint32_t clock = rw_le_v9_get_clkn();
    rw_le_v9_set_rawstp_et(et, (clock + 2u) & 0x0ffffffeu);
    rw_le_v9_kick_start(0u);
    rw_le_v9_wait_4_kick_start();
    phy_printf("start!\n");

    do {
        rw_le_v9_error_print();
        rw_le_v9_evt_refresh(et, 1u);
        rw_rx_st_fsm_print();
    } while (ble_pll_track_refesh() == 0u && GetStopCmd() != 0u);

    phy_printf("rw done!\n");
    uint32_t result = rf_rw_v9_le_disable();
    WORD_AT(0x60031000u) |= 0x80000000u;
    return result;
}
