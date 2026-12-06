/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

uint8_t rc11NRate2SchedIdx(uint8_t rate)
{
    switch (rate) {
    case 0:
        return 11;
    case 1:
    case 5:
        return 10;
    case 2:
    case 6:
        return 9;
    case 41:
        return 13;
    case 42:
        return 12;
    case 31:
        return 0;
    default:
        return (uint8_t)(24 - rate);
    }
}
