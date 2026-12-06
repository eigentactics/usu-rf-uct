/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"

typedef void (*i2c_write_mask_fn)(uint8_t, uint8_t, uint8_t,
                                  uint8_t, uint8_t, uint8_t);
typedef uint8_t (*i2c_read_fn)(uint8_t, uint8_t, uint8_t);
typedef void (*phy_setup_fn)(uint8_t *, uint32_t);

uint32_t freq_get_i2c_data(uint32_t out0, uint32_t out1, uint32_t out2,
                          uint32_t out3, uint32_t out4, uint32_t out5,
                          uint32_t out6, uint32_t count, uint32_t out8)
{
    static const struct {
        uint8_t block;
        uint8_t reg;
        uint8_t field3;
        uint8_t field5;
    } rows[10] = {
        { 99,  0, 15, 15 },
        { 98,  1, 16, 16 },
        { 98,  2, 17, 17 },
        { 99,  0,  0,  0 },
        { 99,  3, 22, 22 },
        { 99,  5, 20, 20 },
        { 99,  4, 21, 21 },
        { 99,  0,  1,  1 },
        { 98, 11,  2,  2 },
        {103,  3,  3,  4 }
    };

    uint8_t *p0 = (uint8_t *)(uintptr_t)out0;
    uint8_t *p1 = (uint8_t *)(uintptr_t)out1;
    uint8_t *p2 = (uint8_t *)(uintptr_t)out2;
    uint8_t *p3 = (uint8_t *)(uintptr_t)out3;
    uint8_t *p4 = (uint8_t *)(uintptr_t)out4;
    uint8_t *p5 = (uint8_t *)(uintptr_t)out5;
    uint8_t *p6 = (uint8_t *)(uintptr_t)out6;
    uint8_t *p8 = (uint8_t *)(uintptr_t)out8;

    ((i2c_write_mask_fn)g_phyFuns->i2c_write_mask)(98, 1, 11, 6, 6, 1);
    uint8_t reg98_11 = ((i2c_read_fn)g_phyFuns->i2c_read)(98, 1, 11);
    uint8_t reg99_0 = ((i2c_read_fn)g_phyFuns->i2c_read)(99, 1, 0);
    ((phy_setup_fn)g_phyFuns->set_txcap_reg)(phy_param.cct[0], 6);

    for (uint32_t i = 0; (uint8_t)i < count; ++i) {
        uint8_t row = (uint8_t)i;
        p8[i] = 0;
        if (row >= 10)
            continue;

        uint8_t value4 = 0;
        uint8_t value6 = 0;
        switch (row) {
        case 3:
            value4 = value6 = reg99_0 & 0xefu;
            break;
        case 7:
            value4 = value6 = reg99_0 | 0x10u;
            break;
        case 8:
            value4 = value6 = reg98_11;
            break;
        case 9:
            value4 = 0xf0u;
            value6 = 0xf4u;
            break;
        }

        p0[row] = 1;
        p1[row] = rows[row].block;
        p2[row] = rows[row].reg;
        p3[row] = rows[row].field3;
        p5[row] = rows[row].field5;
        p4[row] = value4;
        p6[row] = value6;
        if (row == 0)
            p8[i] = 1;
    }

    return 98;
}
