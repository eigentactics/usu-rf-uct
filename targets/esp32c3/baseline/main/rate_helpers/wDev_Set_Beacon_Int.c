/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint32_t BcnInterval;

void wDev_Set_Beacon_Int(uint32_t interval)
{
    BcnInterval = interval;
}
