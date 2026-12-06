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
extern uint32_t rw_le_v9_kick_start(uint32_t);
extern uint32_t rw_le_v9_wait_4_kick_start(uint32_t);

#define WORD_AT(address) (*(volatile uint32_t *)(uintptr_t)(address))

uint32_t rw_le_v9_testmode_tx_init(uint32_t arg0, uint32_t arg1,
                                  uint32_t arg2, uint32_t pattern,
                                  uint32_t arg4)
{
    const uint32_t em = UINT32_C(0x3fcd0000);
    const uint32_t et = em + 0x100u;

    phy_printf("RW V9 LE TM TX\n");
    prbs9_gen(PRBS9);
    rw_le_v9_em_clean(em, 1024);
    rw_v9_init_em_radio_table();

    rw_le_v9_prep_et(
        et, 15, 0, 0, 0, 0, 0, 0,
        2, 0, 100, UINT32_C(0x1fe68100),
        0, 1000, 0, 0,
        15, 0);
    rw_le_v9_set_etptr(et);
    rw_le_v9_set_currentrxdescptr(em + 0x2c0u);
    rf_rw_v9_le_enable();

    WORD_AT(0x600310d0u) &= UINT32_C(0xffffefff);

    rw_le_v9_prep_cs(
        em + 0x200u, 28, 0, 1, 1, 0, 1, 0,
        /* Stack argument offsets 0 through 15. */
        0, 0, 0, arg4,
        arg4, 0, 1, 1,
        UINT32_C(0xdeadbeef), 0xbeefu, UINT32_C(0x8e89bed6), 0x555555u,
        arg1, 10, 0, 0,
        arg0, 0, 0, 0,
        0, 0, 0, 0,
        30, 0, em + 0x300u, 1000,
        2000, 7, 0, 255,
        0, UINT32_C(0xdeadbeef), 0xbeefu);

    rw_le_v9_init_rx_descryptor(em + 0x2c0u, em + 0x2e0u,
                               em + 0xb00u, em + 0x700u);
    rw_le_v9_init_rx_descryptor(em + 0x2e0u, em + 0x2c0u,
                               em + 0xf00u, em + 0x1300u);

    if (pattern == 0u) {
        for (uint32_t i = 0; i < sizeof PRBS9; i += 4u) {
            uint32_t word = (uint32_t)PRBS9[i]
                          | ((uint32_t)PRBS9[i + 1u] << 8)
                          | ((uint32_t)PRBS9[i + 2u] << 16)
                          | ((uint32_t)PRBS9[i + 3u] << 24);
            WORD_AT(em + 0x340u + i) = word;
        }
    } else {
        const uint32_t word = pattern == 2u ? UINT32_C(0xaaaaaaaa)
                                            : UINT32_C(0xf0f0f0f0);
        for (uint32_t i = 0; i < sizeof PRBS9; i += 4u)
            WORD_AT(em + 0x340u + i) = word;
    }

    const uint32_t header = ((pattern & 0x0fu) << 16) | (arg2 << 24);
    WORD_AT(em + 0x300u) = header | 0x320u;
    WORD_AT(em + 0x304u) = 0;
    WORD_AT(em + 0x304u) =
        (WORD_AT(em + 0x304u) & UINT32_C(0xffff0000)) | 0x340u;
    WORD_AT(em + 0x320u) = header | 0x300u;
    WORD_AT(em + 0x324u) = 0;
    WORD_AT(em + 0x324u) =
        (WORD_AT(em + 0x324u) & UINT32_C(0xffff0000)) | 0x340u;

    WORD_AT(0x60031018u) |= 0x20u;

    uint32_t clkn = rw_le_v9_get_clkn();
    rw_le_v9_set_rawstp_et(et, (clkn + 2u) & UINT32_C(0x0ffffffe));
    return rw_le_v9_wait_4_kick_start(rw_le_v9_kick_start(0));
}
