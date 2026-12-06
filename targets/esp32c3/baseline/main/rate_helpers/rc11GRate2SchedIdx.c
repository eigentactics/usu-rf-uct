/*
 * SPDX-FileCopyrightText: Espressif Systems (Shanghai) CO LTD
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 * Derived from Espressif ESP-IDF v6.1.1 (prebuilt radio libraries or linker scripts); modified. See NOTICE.
 */
#include <stdint.h>

uint8_t rc11GRate2SchedIdx(uint8_t rate)
{
    static const uint8_t sched_idx[43] = {
        10,   9,    8,    0xff, 0xff, 9,    8,    0xff,
        1,    3,    5,    7,    0,    2,    4,    6,
        0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff,
        0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff,
        0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff,
        0xff, 12,   11
    };

    return rate < sizeof sched_idx ? sched_idx[rate] : UINT8_MAX;
}
