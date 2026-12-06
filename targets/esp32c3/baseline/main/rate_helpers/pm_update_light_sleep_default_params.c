/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t g_pm_cfg[76];

typedef uint32_t __attribute__((__may_alias__)) pm_cfg_word;

uint32_t pm_update_light_sleep_default_params(uint32_t value)
{
    *(pm_cfg_word *)(g_pm_cfg + 8) = 220u;
    if (value == 40u)
        *(pm_cfg_word *)(g_pm_cfg + 44) = 124u;

    return value;
}
