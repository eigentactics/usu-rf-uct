/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"
extern uint32_t rom1_wifi_tx_dig_gain(uint8_t *);

uint32_t phy_set_rate(void);

typedef uint32_t (*phy_write_fn)(uint32_t, uint32_t, uint32_t,
                                 uint32_t, uint32_t, uint32_t);

static uint32_t phy_write(uint32_t block, uint32_t reg,
                          uint32_t msb, uint32_t lsb, uint32_t value)
{
    phy_write_fn write = (phy_write_fn)g_phyFuns->i2c_write_mask;
    return write(block, 0, reg, msb, lsb, value);
}

/* The original entry reads the incoming a0 despite its void prototype.
   Forward that register unchanged to a C function with an explicit argument. */
static uint32_t phy_set_rate_impl(uint32_t rate)
    __asm__("phy_set_rate_impl") __attribute__((used));

__asm__(
    ".pushsection .text.phy_set_rate,\"ax\",@progbits\n"
    ".balign 2\n"
    ".globl phy_set_rate\n"
    ".type phy_set_rate, @function\n"
    "phy_set_rate:\n"
    "    tail phy_set_rate_impl\n"
    ".size phy_set_rate, .-phy_set_rate\n"
    ".popsection\n"
);

static uint32_t phy_set_rate_impl(uint32_t rate)
{
    uint32_t result = phy_write(I2C_BIAS, I2C_BIAS_HOSTID, 3, 0, 2);
    int normal = (uint8_t)(rate - 21u) <= 2u || (rate & 0xfbu) == 8u;
    uint8_t offset = normal ? 0u : 0xfcu;
    volatile uint8_t *param = PHY_PARAM_BYTES;

    if (param[0] == offset)
        return result;

    phy_write(107, 3, 3, 0, normal ? 8u : 6u);
    phy_write(107, 3, 7, 4, 0);
    phy_write(107, 4, 3, 0, normal ? 4u : 6u);
    phy_write(107, 4, 7, 4, normal ? 10u : 3u);

    param[191] = normal ? 8u : 6u;
    param[192] = normal ? 164u : 54u;
    for (unsigned i = 0; i < 14; ++i)
        param[i] = offset;

    return rom1_wifi_tx_dig_gain(phy_param.wifi_diggain);
}
