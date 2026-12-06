/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t esp_phy_getstopcmd(void) __attribute__((weak));

__attribute__((weak))
uint32_t GetStopCmd(void)
{
    return esp_phy_getstopcmd();
}
