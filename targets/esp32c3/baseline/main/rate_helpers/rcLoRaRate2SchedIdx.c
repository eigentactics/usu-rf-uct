/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint8_t rcLoRaRate2SchedIdx(uint8_t rate)
{
    switch (rate) {
    case 41:
        return 1;
    case 42:
        return 0;
    default:
        return UINT8_MAX;
    }
}
