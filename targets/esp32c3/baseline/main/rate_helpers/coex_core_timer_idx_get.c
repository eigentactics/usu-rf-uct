/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include "coexist/coexist.h"

/* Hardware timer for events 1..42 (COEX_TIMER_IDX_NONE when the event has none). */
uint32_t coex_core_timer_idx_get(uint32_t event)
{
    static const uint8_t timer_idx[COEX_EVENT_MAX] = {
        0x00, 0x01, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff,
        0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff,
        0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff,
        0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff,
        0xff, 0xff, 0xff, 0xff, 0xff, 0x02, 0x03, 0x03,
        0xff, 0x05,
    };
    uint32_t index = event - 1;

    return index < COEX_EVENT_MAX ? timer_idx[index] : COEX_TIMER_IDX_NONE;
}
