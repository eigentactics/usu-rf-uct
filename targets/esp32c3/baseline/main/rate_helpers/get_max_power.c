/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stddef.h>
#include <stdint.h>
#include "phy/phy_param.h"

#define WIFI_INIT_POWER_FIRST offsetof(struct phy_param, wifi_init_power)
#define WIFI_INIT_POWER_END \
    (WIFI_INIT_POWER_FIRST + sizeof(phy_param.wifi_init_power))

/* Largest signed per-rate init power limit (phy_param.wifi_init_power). */
uint32_t get_max_power(void)
{
    int32_t max_power = (int8_t)phy_param.wifi_init_power[0];

    /* Walked as a byte offset into phy_param, as the retail loop does. */
    for (unsigned int i = WIFI_INIT_POWER_FIRST + 1; i < WIFI_INIT_POWER_END; ++i) {
        int32_t power = (int8_t)PHY_PARAM_BYTES[i];
        if (power > max_power)
            max_power = power;
    }

    return (uint32_t)max_power;
}
