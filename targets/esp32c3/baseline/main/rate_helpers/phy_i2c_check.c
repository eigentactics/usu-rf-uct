/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"

/* Model the full a0 result forwarded by the RV32 call site. */
typedef uint32_t (*phy_i2c_read_fn)(uint8_t, uint8_t, uint8_t);

uint32_t phy_i2c_check(void)
{
    static const struct {
        uint8_t block;
        uint8_t host;
        uint8_t count;
        const char *format;
    } ranges[] = {
        {106, 0,  8, "i2c_bias %02d: 0x%x\n"},
        {102, 0, 11, "i2c_bbpll %02d: 0x%x\n"},
        {100, 1, 11, "i2c_rfrx %02d: 0x%x\n"},
        {107, 0, 12, "i2c_txrf %02d: 0x%x\n"},
        {103, 1, 57, "i2c_bbtop %02d: 0x%x\n"},
        {101, 0,  9, "i2c_ckgen %02d: 0x%x\n"},
        { 98, 1, 13, "i2c_rfpll %02d: 0x%x\n"},
        { 99, 1,  6, "i2c_rfpll_sdm %02d: 0x%x\n"},
        {109, 0, 15, "i2c_dig_reg %02d: 0x%x\n"},
        { 97, 0,  9, "i2c_ulp %02d: 0x%x\n"},
        {105, 0,  8, "i2c_sar %02d: 0x%x\n"},
    };
    uint32_t result = 0;

    for (unsigned i = 0; i < sizeof ranges / sizeof ranges[0]; ++i) {
        for (int reg = 0; reg < ranges[i].count; ++reg) {
            phy_i2c_read_fn read_reg =
                (phy_i2c_read_fn)g_phyFuns->i2c_read;
            uint32_t value =
                read_reg(ranges[i].block, ranges[i].host, (uint8_t)reg);
            result = (uint32_t)phy_printf(ranges[i].format, reg, value);
        }
    }

    return result;
}
