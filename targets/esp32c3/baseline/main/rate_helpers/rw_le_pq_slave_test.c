/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t PRBS9[1028];
extern uint32_t ate_event_time;
extern uint32_t ate_slave_time;

extern int phy_printf(const char *, ...);
extern void rw_le_v9_em_clean(uint32_t, uint32_t);
extern void prbs9_gen(uint8_t *);
extern void rw_v9_init_em_radio_table(void);
extern void rw_le_v9_prep_et(
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t);
extern void rw_le_v9_set_etptr(uint32_t);
extern void rw_le_v9_set_currentrxdescptr(uint32_t);
extern void rf_rw_v9_le_enable(void);
extern void read_macaddr_from_otp(uint8_t *);
extern void rw_le_v9_prep_cs(
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t,
    uint32_t, uint32_t, uint32_t);
extern void rw_ble_con_txptr_init(uint32_t, uint8_t *, uint32_t,
                                 uint8_t *, uint32_t);
extern void rw_ble_rxptr_init(void);
extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern void rw_le_v9_wait_4_kick_start(void);
extern void rw_le_v9_error_print(void);
extern void rw_le_pq_cons_refresh(uint32_t, uint32_t *, uint32_t *);
extern uint32_t ble_pll_track_refesh(void);
extern uint32_t GetStopCmd(void);
extern void rw_le_pq_wait_idle(uint32_t);
extern uint32_t rf_rw_v9_le_disable(void);

#define REG16(addr) (*(volatile uint16_t *)(uintptr_t)(addr))
#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))

uint32_t rw_le_pq_slave_test(uint32_t arg0, uint32_t arg1,
                             uint32_t arg2, uint32_t arg3)
{
    const uint32_t em = 0x3fcd0000u;
    const uint32_t et = em + 0x100u;
    const uint32_t cs = em + 0x200u;
    const uint32_t le = 0x60031000u;
    struct {
        uint32_t low;
        uint16_t high;
        uint16_t spare;
    } mac;
    uint32_t count0 = 0;
    uint32_t count1 = 0;
    uint32_t lo, hi, value;

    phy_printf("RW pq BLE Slave\n");
    rw_le_v9_em_clean(em, 1024u);
    prbs9_gen(PRBS9);
    rw_v9_init_em_radio_table();

    rw_le_v9_prep_et(et, 15u, 0u, 0u, 0u, 0u, 0u, 0u,
                     2u, 0u, 0u, 0x1fe68100u, 0u, 1000u, 0u, 0u,
                     15u, 0u);
    rw_le_v9_set_etptr(et);
    rw_le_v9_set_currentrxdescptr(em + 0x2c0u);
    rf_rw_v9_le_enable();
    read_macaddr_from_otp((uint8_t *)&mac);

    REG32(le + 0x120u) = (REG32(le + 0x120u) & 0xffffc000u) | 2000u;
    REG32(le) = REG32(le) & 0xffffbfffu;

    rw_le_v9_prep_cs(
        cs, 3u, 1u, 1u, 1u, 0u, 1u, 0u,
        0u, 0u, 0u, arg0, arg0, 0u, 1u, 1u,
        mac.low, mac.high, 0xae69bed2u, 0x00555555u, arg1, 10u, 0u, 0u,
        arg2, 0u, 0u, 0u, 0u, 0u, 0u, 0u,
        10u, 1u, em + 0x300u, 1000u, 0u, 7u, 0u, 255u,
        0u, 0xdeadbeefu, 0xbeefu);

    lo = REG16(cs + 0x22u);
    hi = REG16(cs + 0x24u);
    (void)REG16(cs + 0x22u);
    value = ((hi << 16) | lo) | 0xffffu;
    REG16(cs + 0x22u) = (uint16_t)value;
    (void)REG16(cs + 0x24u);
    REG16(cs + 0x24u) = (uint16_t)(value >> 16);
    REG32(cs + 0x24u) = REG32(cs + 0x24u) | 0xffffu;

    lo = REG16(cs + 0x26u);
    hi = REG16(cs + 0x28u);
    value = ((hi << 16) | lo) | 31u;
    (void)REG16(cs + 0x26u);
    REG16(cs + 0x26u) = (uint16_t)value;
    (void)REG16(cs + 0x28u);
    REG16(cs + 0x28u) = (uint16_t)(value >> 16);

    rw_ble_con_txptr_init(arg3, PRBS9, 5u, PRBS9, 5u);
    rw_ble_rxptr_init();

    REG32(le + 0x18u) = REG32(le + 0x18u) | 0x20u;
    REG32(le) = REG32(le) & 0xfffbffffu;
    REG32(le) = REG32(le) & 0xfff7ffffu;
    REG32(le) = REG32(le) | 0x00100000u;

    value = rw_le_v9_get_clkn();
    rw_le_v9_set_rawstp_et(et, (value + 2u) & 0x0ffffffeu);
    rw_le_v9_kick_start(0u);
    rw_le_v9_wait_4_kick_start();
    phy_printf("cons start!\n");

    (void)REG32(0x60035000u);
    ate_event_time = REG32(0x60035000u);

    do {
        rw_le_v9_error_print();
        rw_le_pq_cons_refresh(et, &count0, &count1);
        if (ble_pll_track_refesh() != 0u)
            break;
    } while (GetStopCmd() != 0u);

    rw_le_pq_wait_idle(et);
    phy_printf("rw done!t%d r%d,%d\n",
               (int32_t)count0, (int32_t)count1, (int32_t)ate_slave_time);
    return rf_rw_v9_le_disable();
}
