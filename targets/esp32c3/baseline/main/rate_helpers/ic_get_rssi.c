/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdint.h>

#include "pp/wdev.h"

extern uint8_t *rc_get_trc(uint32_t);

int8_t ic_get_rssi(uint32_t arg)
{
    const volatile uint8_t *trc = rc_get_trc(arg);
    if (trc == 0)
        return 31;

    uint8_t raw = trc[3];
    uint8_t offset = *(const volatile uint8_t *)&wDevCtrl.rssi_offset;

    int diff = (uint8_t)(raw - offset);
    return (int8_t)(diff < 128 ? diff : diff - 256);
}
