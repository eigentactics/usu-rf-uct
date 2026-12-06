/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t PRBS9[1028];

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
extern uint32_t rf_rw_v9_le_disable(void);
extern void read_macaddr_from_otp(uint8_t *);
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
extern void rw_ble_con_txptr_init(uint32_t, uint8_t *, uint32_t,
                                  uint8_t *, uint32_t);
extern void rw_ble_rxptr_init(void);
extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_set_rxundone(uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern void rw_le_v9_wait_4_kick_start(void);
extern void t0_start_toggle(uint32_t);
extern uint32_t timer_stop(void);
extern void bt_track_pll_cap(void);
extern void rw_le_v9_error_print(void);
extern void rw_le_pq_master_refresh(uint32_t, uint32_t, uint32_t *,
                                    uint32_t *, int8_t *, int8_t *);
extern uint32_t GetStopCmd(void);
extern int phy_printf(const char *, ...);

#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))
#define REG16(addr) (*(volatile uint16_t *)(uintptr_t)(addr))

/*
 * The binary has two stack arguments beyond the eight register arguments
 * in the supplied prototype. Both are output addresses used on timer expiry.
 */
uint32_t rw_le_pq_master_test(
    uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t timer_arg,
    uint32_t tx_arg, uint32_t event_out, uint32_t count_out,
    uint32_t average_out, uint32_t first_out, uint32_t last_out)
{
    const uint32_t em = 0x3fcd0000u;
    const uint32_t et = 0x3fcd0100u;
    const uint32_t rx0 = 0x3fcd02c0u;
    const uint32_t rx1 = 0x3fcd02e0u;
    const uint32_t tx0 = 0x3fcd0300u;
    const uint32_t tx1 = 0x3fcd0320u;
    uint32_t count = 0;
    uint32_t sum = 0;
    uint32_t events = 0;
    int8_t first, last;
    _Alignas(uint32_t) uint8_t mac[8];
    uint32_t mac_lo, mac_hi, clock, bits, v, lo, hi;

    rw_le_v9_em_clean(em, 1024);
    prbs9_gen(PRBS9);
    rw_v9_init_em_radio_table();
    rw_le_v9_prep_et(et, 15, 0, 0, 0, 0, 0, 0,
                     2, 0, 0, 0x1fe68100u, 0, 1000, 0, 0, 15, 0);
    rw_le_v9_set_etptr(et);
    rw_le_v9_set_currentrxdescptr(rx0);
    rf_rw_v9_le_enable();
    read_macaddr_from_otp(mac);

    v = REG32(0x60031120u);
    mac_hi = (uint32_t)mac[4] | ((uint32_t)mac[5] << 8);
    mac_lo = (uint32_t)mac[0] | ((uint32_t)mac[1] << 8) |
             ((uint32_t)mac[2] << 16) | ((uint32_t)mac[3] << 24);
    REG32(0x60031120u) = (v & 0xffffc000u) | 2000u;
    REG32(0x60031000u) &= 0xffffbfffu;

    rw_le_v9_prep_cs(
        em + 0x200u, 2, 1, 1, 1, 0, 1, 0,
        0, 0, 0, arg0,
        arg0, 0, 1, 1,
        mac_lo, mac_hi, 0xae69bed2u, 0x00555555u,
        arg1, 10, 0, 0,
        arg2, 0, 0, 0,
        0, 0, 0, 0,
        10, 1, tx0, 1000,
        0, 7, 0, 255,
        0, 0xdeadbeefu, 0xbeefu);

    lo = REG16(em + 0x222u);
    hi = REG16(em + 0x224u);
    (void)REG16(em + 0x222u);
    bits = (hi << 16) | lo | 0xffffu;
    REG16(em + 0x222u) = (uint16_t)bits;
    (void)REG16(em + 0x224u);
    REG16(em + 0x224u) = (uint16_t)(bits >> 16);
    REG32(em + 0x224u) |= 0xffffu;

    lo = REG16(em + 0x226u);
    hi = REG16(em + 0x228u);
    bits = (hi << 16) | lo | 31u;
    (void)REG16(em + 0x226u);
    REG16(em + 0x226u) = (uint16_t)bits;
    (void)REG16(em + 0x228u);
    REG16(em + 0x228u) = (uint16_t)(bits >> 16);
    rw_ble_con_txptr_init(tx_arg, PRBS9, 6, PRBS9, 5);
    rw_ble_rxptr_init();

    REG32(0x60031018u) |= 0x20u;
    REG32(0x60031000u) &= 0xfffbffffu;
    REG32(0x60031000u) &= 0xfff7ffffu;
    REG32(0x60031000u) |= 0x00100000u;
    REG32(0x60011090u) |= 0x2000u;

    clock = rw_le_v9_get_clkn();
    rw_le_v9_set_rawstp_et(et, (clock + 2u) & 0x0ffffffeu);
    REG32(0x60011090u) |= 0x8000u;
    rw_le_v9_set_rxundone(rx0);
    rw_le_v9_set_rxundone(rx1);
    rw_le_v9_kick_start(0);
    rw_le_v9_wait_4_kick_start();
    t0_start_toggle(timer_arg);

    for (;;) {
        if (REG32(0x6001f074u) & 1u) {
            uint32_t result, n, numerator;
            int32_t first_sample, last_sample;
            uint8_t average = 0;

            rf_rw_v9_le_disable();
            result = timer_stop();
            n = count;
            first_sample = first;
            *(volatile uint32_t *)(uintptr_t)count_out = n;
            *(volatile uint32_t *)(uintptr_t)event_out = events;
            *(volatile uint8_t *)(uintptr_t)first_out = (uint8_t)first_sample;
            last_sample = last;
            *(volatile uint8_t *)(uintptr_t)last_out = (uint8_t)last_sample;

            if (n != 0) {
                numerator = sum;
                if (n > 2u) {
                    numerator -= (uint32_t)first_sample;
                    numerator -= (uint32_t)last_sample;
                    n -= 2u;
                }
                average = (uint8_t)((int32_t)numerator / (int32_t)n);
            }
            *(volatile uint8_t *)(uintptr_t)average_out = average;
            return result;
        }

        if (REG32(tx0) & 0x8000u)
            REG32(tx0) &= 0xffff7fffu;
        if (REG32(tx1) & 0x8000u)
            REG32(tx1) &= 0xffff7fffu;
        if (REG32(0x60011088u) & 0x8000u) {
            bt_track_pll_cap();
            v = REG32(0x60011090u);
            ++events;
            REG32(0x60011090u) = v | 0x8000u;
        }

        rw_le_v9_error_print();
        rw_le_pq_master_refresh(et, events, &count, &sum, &first, &last);
        if (GetStopCmd() == 0) {
            phy_printf("rw done!\n");
            return rf_rw_v9_le_disable();
        }
    }
}
