/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t rom1_txpwr_cal_track(uint32_t, uint32_t, uint32_t);

uint32_t rom_wifi_track_tx_power(uint32_t arg0, uint32_t arg1)
{
    return rom1_txpwr_cal_track(0, arg0, arg1);
}
