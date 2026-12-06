/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

extern uint8_t kick_delay[];

uint32_t ble_evt_kick_delay_update(uint32_t delay)
{
    kick_delay[0] = (uint8_t)delay;
    return delay;
}
