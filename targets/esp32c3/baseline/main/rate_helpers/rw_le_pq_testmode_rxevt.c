/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

extern void rw_le_pq_ET_init(void);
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
extern void rw_ble_dtm_txptr_init(uint32_t, uint32_t, uint32_t);
extern void rw_ble_rxptr_init(void);
extern uint32_t rw_le_v9_get_clkn(void);
extern void rw_le_v9_set_rawstp_et(uint32_t, uint32_t);
extern void rw_le_v9_kick_start(uint32_t);
extern void rw_le_v9_wait_4_kick_start(void);
extern void rw_le_v9_error_print(void);
extern void rw_le_pq_dtm_rxevt_refresh(uint32_t, uint32_t, uint32_t,
                                     uint32_t *);
extern uint32_t GetStopCmd(void);
extern uint32_t rf_rw_v9_le_disable(void);

#define LE_REG(offset) \
    (*(volatile uint32_t *)(uintptr_t)(UINT32_C(0x60031000) + (offset)))

uint32_t rw_le_pq_testmode_rxevt(uint32_t arg0, uint32_t arg1,
                               uint32_t channel, uint32_t arg3,
                               uint32_t arg4, uint32_t arg5,
                               uint32_t arg6, uint32_t arg7)
{
    const uint32_t event_table = UINT32_C(0x3fcd0100);
    uint32_t rx_count = 0;
    uint32_t start_clock;

    phy_printf("RW pq BLE Test_Mode Rx\n");

    if (channel == 0)
        channel = 37;
    else if (channel == 12)
        channel = 38;
    else if (channel <= 11)
        channel -= 1;
    else if (channel <= 38)
        channel -= 2;
    else if (channel != 39)
        channel = 0;

    rw_le_pq_ET_init();
    LE_REG(0xd0) &= UINT32_C(0xffffefff);

    rw_le_v9_prep_cs(
        UINT32_C(0x3fcd0200), 29, 1, 1, 1, 0, 1, 0,
        /* Stack offsets 0x00 through 0x1c. */
        0, 0, 0, arg3, arg3, 0, 1, 1,
        /* Stack offsets 0x20 through 0x3c. */
        arg0, arg1, UINT32_C(0x71764129), UINT32_C(0x00555555),
        channel, 10, 0, 0,
        /* Stack offsets 0x40 through 0x5c. */
        arg4, 0, 0, 0, 0, 0, 0, 0,
        /* Stack offsets 0x60 through 0x7c. */
        5, 1, UINT32_C(0x3fcd0300), 1000, 0, 7, 0, 255,
        /* Stack offsets 0x80 through 0x88. */
        0, UINT32_C(0xdeadbeef), UINT32_C(0xbeef));

    rw_ble_dtm_txptr_init(arg5, arg6, arg7);
    rw_ble_rxptr_init();

    LE_REG(0x18) |= UINT32_C(0x20);
    LE_REG(0x00) &= UINT32_C(0xfbffffff);
    LE_REG(0xd0) |= UINT32_C(0x00000800);
    LE_REG(0xd0) |= UINT32_C(0x08000000);

    start_clock = (rw_le_v9_get_clkn() + 2u) & UINT32_C(0x0ffffffe);
    rw_le_v9_set_rawstp_et(event_table, start_clock);
    rw_le_v9_kick_start(0);
    rw_le_v9_wait_4_kick_start();
    phy_printf("DTM rx start!\n");

    do {
        rw_le_v9_error_print();
        rw_le_pq_dtm_rxevt_refresh(event_table, 1, 0, &rx_count);
    } while (GetStopCmd() != 0);

    LE_REG(0x00) |= UINT32_C(0x04000000);
    phy_printf("rw done! %d\n", (int32_t)LE_REG(0xd8));
    phy_printf("%d \n", (int32_t)rx_count);

    return rf_rw_v9_le_disable();
}
