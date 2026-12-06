/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t phy_param[844];
extern uint8_t init_param_default[128];

extern void register_chipv7_phy_init_param(const uint8_t *);
extern void ram1_wifi_set_tx_gain(uint32_t, uint32_t);
extern int phy_printf(const char *, ...);

typedef uint16_t phy_halfword __attribute__((__may_alias__));

uint32_t set_tx_power(uint32_t power, uint32_t use_defaults)
{
    volatile uint8_t *const params = phy_param;

    if (use_defaults != 0) {
        register_chipv7_phy_init_param(init_param_default);
    } else {
        for (unsigned int i = 0; i < 14; ++i)
            params[244 + i] = (uint8_t)power;
    }

    ram1_wifi_set_tx_gain(params[498], 0);

    int signed_param = *(const volatile signed char *)(params + 442);
    unsigned int halfword = *(const volatile phy_halfword *)(params + 456);
    unsigned int byte = params[484];

    return (uint32_t)phy_printf("0x%x,0x%x,%d,%d\n",
                               byte, halfword, signed_param, (int)power);
}
