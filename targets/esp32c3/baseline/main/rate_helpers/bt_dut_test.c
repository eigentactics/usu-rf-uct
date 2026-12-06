/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

/* Capture the value left in a0 by these calls on RV32. */
extern uint32_t ets_delay_us(uint32_t);
extern uint32_t rw_le_v9_testmode_tx(uint32_t, uint32_t, uint32_t,
                                     uint32_t, uint32_t, uint32_t,
                                     uint32_t);
extern void rw_le_pq_master_test(uint32_t, uint32_t, uint32_t,
                                 uint32_t, uint32_t, uint32_t *,
                                 uint32_t *, uint8_t *, uint8_t *,
                                 uint8_t *);

uint32_t bt_dut_test(uint32_t pulse, uint32_t delay_count, uint32_t mode)
{
    volatile uint32_t *const reg =
        (volatile uint32_t *)(uintptr_t)0x60026018u;
    struct {
        uint8_t bytes[4];
        uint32_t count;
        uint32_t tx_num;
    } outputs;
    uint32_t result;
    uint32_t iteration = 0;

    outputs.count = 0;
    outputs.tx_num = 0;

    do {
        if (pulse != 0) {
            *reg |= 0x200u;
            ets_delay_us(1);
            *reg &= ~0x200u;
            ets_delay_us(1);
        }

        if (mode == 0) {
            result = rw_le_v9_testmode_tx(12, 37, 100, 0,
                                          0x71764129u, 0, 1);
        } else {
            rw_le_pq_master_test(0, 10, 12, mode, 100,
                                 &outputs.tx_num, &outputs.count,
                                 &outputs.bytes[1], &outputs.bytes[2],
                                 &outputs.bytes[3]);

            if (outputs.tx_num == 0)
                phy_printf("fail,");

            result = (uint32_t)phy_printf("%d,tx_num: %d, %d\n",
                                           (int)iteration,
                                           (int)outputs.tx_num,
                                           (int)outputs.count);
            if (outputs.tx_num == 0)
                break;
        }

        for (uint32_t i = 0; i != delay_count; ++i)
            result = ets_delay_us(1000);
    } while (++iteration != 10000u);

    return result;
}
