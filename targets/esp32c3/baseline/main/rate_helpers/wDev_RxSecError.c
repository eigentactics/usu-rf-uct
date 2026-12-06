/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

int wDev_RxSecError(uint32_t status)
{
    return (uint8_t)(status + 31u) <= 5u ||
           (uint8_t)(status + 16u) < 13u;
}
