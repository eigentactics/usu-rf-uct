/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t PRBS9[1028];
extern int phy_printf(const char *, ...);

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
    uint32_t, uint32_t, uint32_t, uint32_t,             /* a0-a3 */
    uint32_t, uint32_t, uint32_t, uint32_t,             /* a4-a7 */
    uint32_t, uint32_t, uint32_t, uint32_t,             /* sp+0 */
    uint32_t, uint32_t, uint32_t, uint32_t,             /* sp+16 */
    uint32_t, uint32_t, uint32_t, uint32_t,             /* sp+32 */
    uint32_t, uint32_t, uint32_t, uint32_t,             /* sp+48 */
    uint32_t, uint32_t, uint32_t, uint32_t,             /* sp+64 */
    uint32_t, uint32_t, uint32_t, uint32_t,             /* sp+80 */
    uint32_t, uint32_t, uint32_t, uint32_t,             /* sp+96 */
    uint32_t, uint32_t, uint32_t, uint32_t,             /* sp+112 */
    uint32_t, uint32_t, uint32_t, uint32_t);            /* sp+128 */
extern void rw_bt_v9_init_rx_descryptor(uint32_t, uint32_t, uint32_t,
                                       uint32_t);
extern uint32_t rw_bt_v9_get_clkn(void);
extern void rw_bt_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_bt_v9_kick_start(uint32_t);
extern void rw_bt_v9_wait_4_kick_start(void);
extern void prbs9_gen(uint8_t *);
extern void rw_bt_v9_error_print(void);
extern void rw_bt_v9_frm_refresh_only(uint32_t, uint32_t);
extern void rw_bt_v9_rxstat_unpack(
    uint32_t, uint32_t *, uint32_t *, uint32_t *, uint32_t *,
    uint32_t *, uint32_t *, uint32_t *, uint32_t *, uint32_t *,
    uint32_t *, uint32_t *);
extern void rw_bt_v9_set_rxundone(uint32_t);
extern void rw_bt_v9_rx_prbs9_status(uint32_t, uint32_t *, uint32_t *);
extern uint32_t GetStopCmd(void);

#define MMIO32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t rw_bt_v9_rx_per_ulap(uint32_t mode, uint32_t arg1,
                             uint32_t ulap, uint32_t arg3)
{
    const uint32_t et = 0x3fcd0100u;
    const uint32_t rxdesc = 0x3fcd02c0u;
    uint32_t bch0, bch1;
    uint32_t reg;

    rf_rw_v9_bt_enable();
    rw_bt_v9_em_clean(0x3fcd0000u, 1024u);
    rw_v9_init_em_radio_table();
    rw_bt_v9_prep_et(et, 15u, 0u, 0u, 0u, 0u, 0u, 0u,
                     1u, 0u, 0u, 0x1fe68100u, 0u, 1000u,
                     0u, 0u, 15u, 0u);
    rw_bt_v9_set_etptr(et);
    rw_bt_v9_set_currentrxdescptr(rxdesc);

    reg = MMIO32(0x60031428u);
    if (mode != 0u)
        reg |= 0x8000u;
    else
        reg &= ~0x8000u;
    MMIO32(0x60031428u) = reg;

    rw_bch_gen(ulap, &bch0, &bch1);
    rw_bt_v9_prep_cs(
        0x3fcd0200u, 3u, 0u, 1u,
        1u, 1u, 0u, 0u,
        0u, arg3, mode, 1u,
        0u, 0u, 0u, ulap,
        0u, bch0, bch1, 255u,
        4u, arg1, 0u, 0u,
        0u, 0u, 0u, 0u,
        0u, 0u, 0u, 1u,
        100u, 1u, 0u, UINT32_MAX,
        UINT32_MAX, UINT32_MAX, 1u, 0u,
        0u, 0u, 0u, 0u);

    rw_bt_v9_init_rx_descryptor(rxdesc, rxdesc, 0x3fcd0b00u, 0x3fcd0700u);
    rw_bt_v9_init_rx_descryptor(0x3fcd02e0u, rxdesc, 0x3fcd0f00u,
                               0x3fcd1300u);

    MMIO32(0x3fcd0300u) = 0x00820320u;
    MMIO32(0x3fcd0304u) = 0x03400a9eu;
    MMIO32(0x3fcd0308u) = (MMIO32(0x3fcd0308u) & 0xffff0000u) | 0x700u;
    MMIO32(0x3fcd0320u) = 0x00820300u;
    MMIO32(0x3fcd0324u) = 0x03400a9eu;
    MMIO32(0x3fcd0328u) = (MMIO32(0x3fcd0328u) & 0xffff0000u) | 0x700u;
    MMIO32(0x60031418u) |= 0x60u;

    rw_bt_v9_set_rawstp_et(et, (rw_bt_v9_get_clkn() + 2u) & 0x0fffffffu);
    rw_bt_v9_kick_start(0u);
    rw_bt_v9_wait_4_kick_start();
    prbs9_gen(PRBS9);
    phy_printf("RW V9 RX PER\n");

    uint32_t stat[13] = {0};
    uint32_t count[8] = {0};
    uint32_t payload_count = 0u;
    uint32_t bit_count0 = 0u;
    uint32_t bit_count1 = 0u;

    for (;;) {
        rw_bt_v9_error_print();
        rw_bt_v9_frm_refresh_only(et, 1u);

        if ((MMIO32(rxdesc) & 0x8000u) != 0u) {
            rw_bt_v9_rxstat_unpack(
                rxdesc, &stat[0], &stat[1], &stat[2], &stat[3],
                &stat[4], &stat[5], &stat[6], &stat[7], &stat[8],
                &stat[9], &stat[10]);
            rw_bt_v9_set_rxundone(rxdesc);

            if (stat[9] == 0u) {
                int check_prbs = 0;

                if (stat[8] != 0u) {
                    ++count[2];
                } else if (stat[7] != 0u) {
                    ++count[3];
                    check_prbs = 1;
                } else if (stat[4] == 0u) {
                    if (stat[6] != 0u) {
                        ++count[4];
                    } else if (stat[5] != 0u) {
                        ++count[5];
                    } else if (stat[3] != 0u) {
                        ++count[6];
                    } else if (stat[2] != 0u) {
                        ++count[7];
                    } else {
                        ++count[1];
                        check_prbs = 1;
                    }
                }

                ++count[0];
                if (check_prbs) {
                    rw_bt_v9_rx_prbs9_status(rxdesc, &stat[11], &stat[12]);
                    bit_count0 += stat[11];
                    bit_count1 += stat[12];
                    payload_count += 256u - stat[10];
                }
            }
        }

        uint32_t cmd = GetStopCmd();
        if (cmd == 0u || cmd == 3u)
            break;
    }

    phy_printf("%x %x %x %x %x %x %x %x p %x b %x %x\n",
               (unsigned)count[0], (unsigned)count[1], (unsigned)count[2],
               (unsigned)count[3], (unsigned)count[4], (unsigned)count[5],
               (unsigned)count[6], (unsigned)count[7],
               (unsigned)payload_count, (unsigned)bit_count0,
               (unsigned)bit_count1);
    return rf_rw_v9_bt_disable();
}
