/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"

typedef void (*phy_write_mask_fn)(uint32_t, uint32_t, uint32_t,
                                  uint32_t, uint32_t, uint32_t);
typedef uint32_t (*phy_read_mask_fn)(uint32_t, uint32_t, uint32_t,
                                     uint32_t, uint32_t);

static void phy_write_mask(uint32_t block, uint32_t reg,
                           uint32_t msb, uint32_t lsb, uint32_t value)
{
    ((phy_write_mask_fn)g_phyFuns->i2c_write_mask)(block, 0, reg, msb, lsb, value);
}

uint32_t get_rc_dout(uint32_t mode)
{
    static const uint8_t settings[] = {0x07, 0x06, 0x0d};

    phy_write_mask(106, 2, 6, 5, 2);
    phy_write_mask(106, 6, 4, 0, 2);

    uint8_t index = (uint8_t)(mode - 1u);
    uint32_t setting = index < sizeof settings ? settings[index] : 11u;
    phy_write_mask(106, 4, 7, 4, setting);

    phy_write_mask(97, 8, 2, 2, 1);
    phy_write_mask(106, 4, 0, 0, 1);
    phy_write_mask(106, 4, 3, 3, 0);
    phy_write_mask(106, 4, 3, 3, 1);
    ets_delay_us(100);

    uint32_t result = ((phy_read_mask_fn)g_phyFuns->i2c_read_mask)(
        I2C_BIAS, I2C_BIAS_HOSTID, 5, 5, 0);

    phy_write_mask(97, 8, 2, 2, 0);
    phy_write_mask(106, 4, 0, 0, 0);
    return result;
}
