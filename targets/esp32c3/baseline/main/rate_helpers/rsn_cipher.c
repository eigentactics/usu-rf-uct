/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>
#include "core/wifi_menuconfig.h"

/* Retail reloads the feature word before each test. */
static uint32_t rsn_config_word(void)
{
    return *(const volatile uint32_t *)&g_wifi_menuconfig.feature_caps;
}

uint32_t rsn_cipher(const uint8_t *selector, uint8_t *out)
{
    const uint32_t suite = (uint32_t)selector[0]
                         | ((uint32_t)selector[1] << 8)
                         | ((uint32_t)selector[2] << 16)
                         | ((uint32_t)selector[3] << 24);

    switch (suite) {
    case 0x00ac0f00u:
        return 0;
    case 0x01ac0f00u:
        *out = 5;
        return 6;
    case 0x02ac0f00u:
        return 1;
    case 0x03ac0f00u:
        return 2;
    case 0x04ac0f00u:
        return 3;
    case 0x05ac0f00u:
        *out = 13;
        return 6;
    case 0x06ac0f00u:
        return 9;
    case 0x08ac0f00u:
        if (rsn_config_word() & WIFI_MENUCONFIG_GCMP)
            return 11;
        __attribute__((fallthrough));
    case 0x09ac0f00u:
        return (rsn_config_word() & WIFI_MENUCONFIG_GCMP) ? 12 : 2;
    case 0x0bac0f00u:
        if (rsn_config_word() & WIFI_MENUCONFIG_GMAC)
            return 13;
        __attribute__((fallthrough));
    case 0x0cac0f00u:
        return (rsn_config_word() & WIFI_MENUCONFIG_GMAC) ? 14 : 32;
    default:
        return 32;
    }
}
