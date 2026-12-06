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
extern void rw_le_v9_init_rx_descryptor(uint32_t, uint32_t,
                                      uint32_t, uint32_t);
extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern uint32_t rw_le_v9_wait_4_kick_start(void);

typedef uint32_t prbs_word_t __attribute__((__may_alias__));

#define REG32(address) (*(volatile uint32_t *)(uintptr_t)(address))

uint32_t rw_le_v9_testmode_rx_init(uint32_t p0, uint32_t p1, uint32_t p2)
{
    phy_printf("RW V9 LE TM RX\n");
    prbs9_gen(PRBS9);
    rw_le_v9_em_clean(0x3fcd0000u, 1024u);
    rw_v9_init_em_radio_table();

    rw_le_v9_prep_et(
        0x3fcd0100u, 15u, 0u, 0u, 0u, 0u, 0u, 0u,
        2u, 0u, 0u, 0x1fe68100u,
        0u, 1000u, 0u, 0u,
        15u, 0u);
    rw_le_v9_set_etptr(0x3fcd0100u);
    rw_le_v9_set_currentrxdescptr(0x3fcd02c0u);
    rf_rw_v9_le_enable();

    rw_le_v9_prep_cs(
        0x3fcd0200u, 29u, 1u, 0u, 0u, 0u, 1u, 0u,
        0u, 0u, 0u, p2,                      /* sp + 0x00 */
        p2, 0u, 1u, 1u,                     /* sp + 0x10 */
        0xdeadbeefu, 0xbeefu, p1, 0x555555u, /* sp + 0x20 */
        p0, 10u, 0u, 0u,                    /* sp + 0x30 */
        4u, 0u, 0u, 0u,                     /* sp + 0x40 */
        0u, 0u, 0u, 0u,                     /* sp + 0x50 */
        0x7fffu, 1u, 0x3fcd0300u, 0u,       /* sp + 0x60 */
        0u, 7u, 0u, 255u,                   /* sp + 0x70 */
        0u, 0xdeadbeefu, 0xbeefu);           /* sp + 0x80 */

    rw_le_v9_init_rx_descryptor(0x3fcd02c0u, 0x3fcd02e0u,
                                0x3fcd0b00u, 0x3fcd0700u);
    rw_le_v9_init_rx_descryptor(0x3fcd02e0u, 0x3fcd02c0u,
                                0x3fcd0f00u, 0x3fcd1300u);

    for (uint32_t offset = 0; offset < sizeof PRBS9; offset += 4u) {
        uint32_t word = *(const prbs_word_t *)(const void *)(PRBS9 + offset);
        REG32(0x3fcd0340u + offset) = word;
    }

    REG32(0x3fcd0300u) = 0xfa010320u;
    REG32(0x3fcd0304u) = 0u;
    REG32(0x3fcd0304u) = (REG32(0x3fcd0304u) & 0xffff0000u) | 0x0340u;

    REG32(0x3fcd0320u) = 0xfa010300u;
    REG32(0x3fcd0324u) = 0u;
    REG32(0x3fcd0324u) = (REG32(0x3fcd0324u) & 0xffff0000u) | 0x0340u;

    REG32(0x60031018u) |= 0x20u;

    uint32_t clock = rw_le_v9_get_clkn();
    rw_le_v9_set_rawstp_et(0x3fcd0100u, (clock + 2u) & 0x0ffffffeu);
    rw_le_v9_kick_start(0u);
    return rw_le_v9_wait_4_kick_start();
}
