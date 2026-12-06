/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/phy_funcs.h"

#include "phy/phy_param.h"

/* Byte view bound to the same symbol; the struct-typed view reschedules this body. */
extern uint8_t phy_param_raw[sizeof(struct phy_param)] __asm__("phy_param");
#define PARAM_BYTE(member) phy_param_raw[offsetof(struct phy_param, member)]

uint32_t phy_tx_gain_print(void)
{
    phy_printf("wifi_init_power:");
    for (unsigned i = 0; i < 14; ++i)
        phy_printf("%d,", (int)(int8_t)phy_param_raw[offsetof(struct phy_param, wifi_init_power) + i]);

    phy_printf("\nwifi_pagain:");
    for (unsigned i = 0; i < 14; ++i)
        phy_printf("0x%x,", (unsigned)phy_param_raw[offsetof(struct phy_param, wifi_pagain) + i]);

    phy_printf("\nwifi_bbgain:");
    for (unsigned i = 0; i < 14; ++i) {
        const uint8_t *p = &phy_param_raw[offsetof(struct phy_param, wifi_bbgain) + 2 * i];
        unsigned gain = (unsigned)p[0] | ((unsigned)p[1] << 8);
        phy_printf("0x%x,", gain);
    }

    phy_printf("\nwifi_diggain:");
    for (unsigned i = 0; i < 14; ++i)
        phy_printf("%d,", (int)(int8_t)phy_param_raw[offsetof(struct phy_param, wifi_diggain) + i]);

    phy_printf("\nwifi_correct_power:%d\n", (int)(int8_t)PARAM_BYTE(wifi_correct_power));

    phy_printf("bt_pagain:");
    for (unsigned i = 0; i < 16; ++i)
        phy_printf("0x%x,", (unsigned)phy_param_raw[offsetof(struct phy_param, bt_pagain) + i]);

    phy_printf("\nbt_diggain:");
    for (unsigned i = 0; i < 16; ++i)
        phy_printf("%d,", (int)(int8_t)phy_param_raw[offsetof(struct phy_param, bt_diggain) + i]);

    return (uint32_t)phy_printf("\nbt_correct_power:%d\n",
                                (int)(int8_t)PARAM_BYTE(bt_correct_power));
}
