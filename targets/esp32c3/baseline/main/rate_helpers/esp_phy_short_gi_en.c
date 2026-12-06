/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t short_gi_enable;
extern int phy_printf(const char *, ...);

uint32_t esp_phy_short_gi_en(uint32_t enable)
{
    short_gi_enable = enable;
    return (uint32_t)phy_printf("short_gi_enable=%d\n", (int32_t)enable);
}
