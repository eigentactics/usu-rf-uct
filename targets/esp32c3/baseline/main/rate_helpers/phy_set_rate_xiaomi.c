/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "phy/regs.h"
#include "phy/phy_funcs.h"
#include "phy/phy_param.h"
extern uint32_t rom1_wifi_tx_dig_gain(uint8_t *);

typedef uint32_t (*phy_rom_fn)(uint32_t, uint32_t, uint32_t,
                               uint32_t, uint32_t, uint32_t);
typedef uint16_t phy_halfword __attribute__((__may_alias__));

static inline phy_rom_fn phy_rom_slot(void)
{
    return (phy_rom_fn)g_phyFuns->i2c_write_mask;
}

static uint32_t phy_set_rate_xiaomi_impl(uint32_t rate)
    __attribute__((used, noinline, noclone));

static uint32_t phy_set_rate_xiaomi_impl(uint32_t rate)
{
    uint32_t first_result = phy_rom_slot()(I2C_BIAS, I2C_BIAS_HOSTID, 0, 3, 0, 2);
    int normal = (uint8_t)(rate - 21u) <= 2u || (rate & 0xfbu) == 8u;
    uint8_t setting = normal ? 0u : 0xfcu;
    volatile uint8_t *params = PHY_PARAM_BYTES;
    volatile phy_halfword *field194 =
        (volatile phy_halfword *)(PHY_PARAM_BYTES + 194);

    if (params[0] == setting)
        return first_result;

    phy_rom_slot()(107, 0, 3, 3, 0, 8);
    phy_rom_slot()(107, 0, 3, 7, 4, 0);
    phy_rom_slot()(107, 0, 4, 3, 0, normal ? 4 : 5);
    phy_rom_slot()(107, 0, 4, 7, 4, 10);
    phy_rom_slot()(107, 0, 7, 7, 4, normal ? 5 : 6);
    phy_rom_slot()(107, 0, 6, 6, 6, 1);

    if (normal) {
        params[191] = 8;
        params[192] = 0xa4;
        *field194 = 0x5f48;
    } else {
        params[192] = 0xa5;
        params[191] = 8;
        *field194 = 0x6f48;
    }

    for (unsigned i = 0; i < 14; ++i)
        params[i] = setting;

    return rom1_wifi_tx_dig_gain(phy_param.wifi_diggain);
}

/* The original entry consumes incoming a0 despite the void prototype. */
__attribute__((naked))
uint32_t phy_set_rate_xiaomi(void)
{
    __asm__("tail phy_set_rate_xiaomi_impl");
}
