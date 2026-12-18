/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t wifi_rifs_mode_en(uint32_t mode);

/* Retail tail-calls with a0 unchanged: the argument passes through. */
uint32_t phy_rx_rifs_en(uint32_t mode)
{
    return wifi_rifs_mode_en(mode);
}
