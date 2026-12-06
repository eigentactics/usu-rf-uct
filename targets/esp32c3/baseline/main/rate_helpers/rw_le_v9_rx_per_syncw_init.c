/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern void rw_le_v9_em_clean(uint32_t, uint32_t);
extern void rw_v9_init_em_radio_table(void);
extern void rw_le_v9_prep_et(
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t);
extern void rw_le_v9_set_etptr(uint32_t);
extern void rw_le_v9_set_currentrxdescptr(uint32_t);
extern void rf_rw_v9_le_enable(void);
extern void rw_le_v9_prep_cs(
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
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
extern uint32_t rw_le_v9_wait_4_kick_start(void);

#define WORD_AT(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t rw_le_v9_rx_per_syncw_init(uint32_t arg0, uint32_t arg1, uint32_t arg2)
{
    const uint32_t em = 0x3fcd0000u;
    const uint32_t et = em + 0x100u;
    const uint32_t cs = em + 0x200u;
    const uint32_t rx0 = em + 0x2c0u;
    const uint32_t rx1 = em + 0x2e0u;

    rw_le_v9_em_clean(em, 1024u);
    rw_v9_init_em_radio_table();

    rw_le_v9_prep_et(
        et, 15u, 0u, 0u, 0u, 0u, 0u, 0u,
        2u, 0u, 0u, 0x1fe68100u,
        0u, 1000u, 0u, 0u,
        10u, 0u);
    rw_le_v9_set_etptr(et);
    rw_le_v9_set_currentrxdescptr(rx0);
    rf_rw_v9_le_enable();

    WORD_AT(0x600310d0u) |= 0x08000000u;

    rw_le_v9_prep_cs(
        cs, 29u, 1u, 0u, 0u, 0u, 1u, 0u,
        /* Stack offsets 0x00–0x0c */ 0u, 0u, 0u, arg2,
        /*               0x10–0x1c */ arg2, 0u, 1u, 1u,
        /*               0x20–0x2c */ 0xdeadbeefu, 0xbeefu, arg1, 0x555555u,
        /*               0x30–0x3c */ arg0, 10u, 0u, 0u,
        /*               0x40–0x4c */ 4u, 0u, 0u, 0u,
        /*               0x50–0x5c */ 0u, 0u, 0u, 0u,
        /*               0x60–0x6c */ 0x7fffu, 1u, 0u, 0u,
        /*               0x70–0x7c */ 0u, 7u, 0u, 255u,
        /*               0x80–0x88 */ 0u, 0xdeadbeefu, 0xbeefu);

    WORD_AT(cs) |= 0x00400000u;

    rw_le_v9_init_rx_descryptor(rx0, rx1, em + 0xb00u, em + 0x700u);
    rw_le_v9_init_rx_descryptor(rx1, rx0, em + 0xf00u, em + 0x1300u);

    WORD_AT(em + 0x300u) = 0xfa010320u;
    WORD_AT(em + 0x304u) = 0u;
    WORD_AT(em + 0x304u) = (WORD_AT(em + 0x304u) & 0xffff0000u) | 0x340u;

    WORD_AT(em + 0x320u) = 0xfa010300u;
    WORD_AT(em + 0x324u) = 0u;
    WORD_AT(em + 0x324u) = (WORD_AT(em + 0x324u) & 0xffff0000u) | 0x340u;

    WORD_AT(0x60031018u) |= 0x20u;

    const uint32_t clkn = rw_le_v9_get_clkn();
    rw_le_v9_set_rawstp_et(et, (clkn + 2u) & 0x0ffffffeu);
    rw_le_v9_kick_start(0u);
    return rw_le_v9_wait_4_kick_start();
}
