/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t wifi_rifs_mode_en(void);

uint32_t phy_rx_rifs_en(void)
{
    return wifi_rifs_mode_en();
}
