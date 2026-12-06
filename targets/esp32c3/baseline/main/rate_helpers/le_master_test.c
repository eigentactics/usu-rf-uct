/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern int phy_printf(const char *, ...);

extern void rw_le_pq_master_test(uint32_t, uint32_t, uint32_t, uint32_t,
                                uint32_t, int32_t *, int32_t *,
                                int8_t *, int8_t *, int8_t *);

/* Retail never writes a4 before calling rw_le_pq_master_test (bt_rw_le_pq.o
 * le_master_test +0x00..+0x4c), so it forwards its own fifth argument there;
 * run_rftest_case's "le_master_test" command passes W(4) in that register. */
uint32_t le_master_test(uint32_t arg0, uint32_t arg1,
                        uint32_t arg2, uint32_t arg3, uint32_t arg4)
{
    uint32_t divisor;
    struct {
        uint8_t padding;
        int8_t avg;
        int8_t max;
        int8_t min;
        int32_t rx;
        int32_t tx;
    } result;

    switch (arg1) {
    case 0:  divisor = 156; break;
    case 1:  divisor = 206; break;
    case 2:  divisor = 33;  break;
    default: divisor = 64;  break;
    }

    uint32_t count = (arg3 * UINT32_C(100000)) / divisor;

    rw_le_pq_master_test(arg1, arg0, arg2, count, arg4,
                         &result.tx, &result.rx,
                         &result.avg, &result.max, &result.min);

    phy_printf("le_txrx_num: %d, %d,", (int)result.tx, (int)result.rx);
    return (uint32_t)phy_printf("le_rssi: avg=%d, max=%d, min=%d\n",
                                (int)result.avg, (int)result.max,
                                (int)result.min);
}
